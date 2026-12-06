"""Fixed-seed content RPG warehouse and analysis entry point."""
import argparse
from datetime import date, datetime, time, timedelta
import getpass
import os
from pathlib import Path

import numpy as np
import pymysql

from analysis import run_analysis
from scenarios import run_scenarios

ROOT = Path(__file__).resolve().parent
START = date(2026, 1, 1)
DAYS = 84
DB = "codex_content_rpg_lab"
TABLES = ("ads_cohort", "ads_daily", "dws_player_day", "dwd_rejects",
          "dwd_events", "ods_events", "ods_players")


def simulate(seed=42, per_day=120):
    rng = np.random.default_rng(seed)
    players, events = [], []

    def emit(pid, day, kind, payload=None, order=None, minute=None):
        if minute is None:
            minute = int(rng.integers(1440))
        utc = datetime.combine(day, time()) + timedelta(minutes=minute, hours=-8)
        lag = int(rng.integers(1, 25)) if rng.random() > .035 else int(rng.integers(180, 2160))
        event_id = len(events) + 1
        events.append((event_id, pid, utc, utc + timedelta(minutes=lag), kind, payload, order))
        return event_id

    for n in range(DAYS):
        day = START + timedelta(days=n)
        for _ in range(per_day):
            pid = len(players) + 1
            platform = "Android" if rng.random() < .65 else "iOS"
            channel = str(rng.choice(["organic", "creator", "paid"], p=[.45, .20, .35]))
            engagement = rng.beta(2.8, 2.5)
            affected = platform == "Android" and n >= 42
            players.append((pid, day, platform, channel))
            tutorial = rng.random() < (.34 + .55 * engagement - .22 * affected)
            emit(pid, day, "session", int(4 + 52 * engagement), minute=3 if pid % 29 == 0 else None)
            if tutorial:
                emit(pid, day, "tutorial")
            if rng.random() < .10 + .68 * engagement + .10 * tutorial:
                emit(pid, day, "story")
            if rng.random() < (.05 + .32 * affected):
                emit(pid, day, "crash")
            for age in range(DAYS - n):
                today = day + timedelta(days=age)
                if age:
                    probability = (.09 + .76 * engagement + .09 * tutorial) * np.exp(-age / 16)
                    if n + age >= 42 and platform == "Android":
                        probability *= .70
                    if rng.random() > probability:
                        continue
                    emit(pid, today, "session", int(3 + 55 * engagement * rng.uniform(.5, 1.5)))
                buy = (.019 + .11 * engagement) * (.60 if n + age >= 42 and platform == "Android" else 1)
                if rng.random() < buy:
                    amount = int(rng.choice([600, 3000, 6800, 12800, 32800], p=[.25, .30, .25, .15, .05]))
                    order = len(events) + 1
                    emit(pid, today, "purchase", amount, order)
                    if n + age + 2 < DAYS and rng.random() < (.05 + .12 * (n + age >= 42 and platform == "Android")):
                        emit(pid, today + timedelta(days=2), "refund", amount, order)
    # Preserve authentic events and inject independent, auditable ODS defects.
    original = list(events)
    for row in original[::73]:
        events.append((*row[:3], row[3] + timedelta(days=1), *row[4:]))
    for pid, day, _, _ in players[::71]:
        emit(None, day, "story")
        emit(pid, day, "session", 999)
        emit(pid, day, "purchase", -600, -pid)
        emit(pid, day, "refund", 600, -pid)
    for pid, day, _, _ in players[::133]:
        emit(pid, day - timedelta(days=1), "story")
    rng.shuffle(events)
    return players, events


def sql(cur, name):
    for command in (ROOT / "sql" / name).read_text(encoding="utf-8").split(";"):
        if command.strip():
            cur.execute(command)


def warehouse(conn, players, events):
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION(), @@datadir, CURRENT_USER()")
        meta = cur.fetchone()
        cur.execute("SELECT GET_LOCK(%s, 0)", (DB,))
        if cur.fetchone()[0] != 1:
            raise RuntimeError("Another project run holds the warehouse lock.")
        try:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB} CHARACTER SET utf8mb4")
            conn.select_db(DB)
            sql(cur, "schema.sql")
            for table in TABLES:
                cur.execute(f"DELETE FROM {table}")
            cur.executemany("INSERT INTO ods_players VALUES (%s,%s,%s,%s)", players)
            for i in range(0, len(events), 4000):
                cur.executemany(
                    "INSERT INTO ods_events (event_id,player_id,event_utc,received_utc,kind,payload,order_id)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s)", events[i:i + 4000])
            sql(cur, "transform.sql")
            counts = {}
            for table in TABLES:
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                counts[table] = cur.fetchone()[0]
            cur.execute("SELECT reason,COUNT(*) FROM dwd_rejects GROUP BY reason")
            reasons = dict(cur.fetchall())
            cur.execute("SELECT COUNT(*) FROM ods_events WHERE DATE(event_utc)<>DATE(TIMESTAMPADD(HOUR,8,event_utc))")
            cross_day = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM dwd_events WHERE TIMESTAMPDIFF(HOUR,event_utc,received_utc)>=3")
            delayed = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM (SELECT event_utc,LAG(event_utc) OVER(ORDER BY ingest_id) AS previous_utc FROM ods_events) z WHERE event_utc<previous_utc")
            inversions = cur.fetchone()[0]
            assert counts["ods_events"] == len(events) == counts["dwd_events"] + counts["dwd_rejects"]
            assert sum(reasons.values()) == counts["dwd_rejects"] and all(reasons.values())
            assert counts["ods_players"] == len(players) and counts["ads_daily"] == DAYS
            cur.execute("SELECT SUM(net_cents),SUM(dau) FROM ads_daily")
            totals = cur.fetchone()
            cur.execute("SELECT SUM(CASE kind WHEN 'purchase' THEN payload WHEN 'refund' THEN -payload ELSE 0 END),COUNT(DISTINCT CASE WHEN kind='session' THEN player_id END,biz_date) FROM dwd_events")
            assert totals == cur.fetchone()
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            cur.execute("SELECT RELEASE_LOCK(%s)", (DB,))
    return {"server": meta[0], "datadir": meta[1], "account": meta[2], "counts": counts,
            "rejects": reasons, "cross_day": cross_day, "delayed_clean": delayed,
            "adjacent_inversions": inversions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Connect and print server metadata only")
    args = parser.parse_args()
    user = os.environ.get("RPG_DB_USER") or input("MySQL user: ").strip()
    password = os.environ.get("RPG_DB_PASSWORD")
    if password is None:
        password = getpass.getpass("MySQL password: ")
    with pymysql.connect(host=os.getenv("RPG_DB_HOST", "127.0.0.1"),
                         port=int(os.getenv("RPG_DB_PORT", "3306")), user=user,
                         password=password, connect_timeout=5) as conn:
        if args.check:
            with conn.cursor() as cur:
                cur.execute("SELECT VERSION(), @@datadir, CURRENT_USER()")
                print(cur.fetchone())
            return
        print("Connected. Generating warehouse inputs.", flush=True)
        meta = warehouse(conn, *simulate())
        print(meta, flush=True)
        run_analysis(conn, meta, ROOT / "summary")
        run_scenarios(conn, ROOT / "summary")


if __name__ == "__main__":
    import sys
    if "--legacy" in sys.argv:
        sys.argv.remove("--legacy")
        main()
    else:
        from rpg_pipeline import main as rebuild
        rebuild()
