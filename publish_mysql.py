"""Copy validated local tables into a dedicated MySQL 8 schema."""

import os, getpass, duckdb, pymysql, sys
from engine import ROOT, build


def publish(p, pw):
    build(p, 0, 0, True)
    db = "codex_" + p.name.split("-")[0] + "_v3"
    with pymysql.connect(
        host="127.0.0.1",
        user=os.getenv("GAME_DB_USER", "root"),
        password=pw,
        port=int(os.getenv("GAME_DB_PORT", 3306)),
        charset="utf8mb4",
        autocommit=True,
    ) as conn, conn.cursor() as cur, duckdb.connect(
        str(p / "local/warehouse.duckdb"), read_only=True
    ) as c:
        cur.execute(f"create database if not exists {db} character set utf8mb4")
        cur.execute("use " + db)
        cur.execute("show tables")
        old = {row[0] for row in cur}
        if old and "run_info" not in old:
            raise ValueError(db + " exists without run_info")
        swaps = []
        size = 0
        for (t,) in c.execute("show tables").fetchall():
            if "--ads-only" in sys.argv and not t.startswith("ads_"):
                continue
            fields = c.execute(f"describe {t}").fetchall()
            types = {
                "VARCHAR": "varchar(120)",
                "TIMESTAMP": "datetime",
                "HUGEINT": "decimal(38,0)",
                "BOOLEAN": "tinyint",
            }
            cols = ",".join(f"`{k}` {types.get(v,v)}" for k, v, *_ in fields)
            keys = [
                f"key (`{k}`)"
                for k, *_ in fields
                if k in ("dt", "uid", "role_id", "match_id", "raid_id")
            ]
            cur.execute("drop table if exists stage_" + t)
            cur.execute(f"create table stage_{t} (" + ",".join([cols] + keys) + ")")
            c.execute("select * from " + t)
            n = 0
            while rows := c.fetchmany(8000):
                cur.executemany(
                    "insert into stage_"
                    + t
                    + " values ("
                    + ",".join(["%s"] * len(fields))
                    + ")",
                    rows,
                )
                n += len(rows)
            cur.execute("select count(*) from stage_" + t)
            if cur.fetchone()[0] != n:
                raise RuntimeError(t)
            size += n
            if t in old:
                swaps.append(f"{t} to prev_{t}")
            swaps.append(f"stage_{t} to {t}")
        cur.execute("rename table " + ",".join(swaps))
        for item in swaps:
            if " to prev_" in item:
                cur.execute("drop table " + item.split()[-1])
        print(db, size, "verified", flush=True)


if __name__ == "__main__":
    pw = os.getenv("GAME_DB_PASSWORD") or getpass.getpass()
    for p in sorted(ROOT.glob("*-analytics")):
        if (
            not [s for s in sys.argv[1:] if not s.startswith("--")]
            or p.name.split("-")[0] in sys.argv[1:]
        ):
            publish(p, pw)
