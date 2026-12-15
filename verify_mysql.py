"""Compare all published tables to local materializations."""

import os, getpass, duckdb, pymysql
from engine import ROOT


def verify():
    pw = os.getenv("GAME_DB_PASSWORD") or getpass.getpass()
    with pymysql.connect(
        host="127.0.0.1",
        user=os.getenv("GAME_DB_USER", "root"),
        password=pw,
        port=int(os.getenv("GAME_DB_PORT", 3306)),
        charset="utf8mb4",
    ) as conn, conn.cursor() as cur:
        for p in sorted(ROOT.glob("*-analytics")):
            db = "codex_" + p.name.split("-")[0] + "_v3"
            cur.execute("use " + db)
            cur.execute("show tables")
            tables = set(cur.fetchall())
            with duckdb.connect(str(p / "local/warehouse.duckdb"), read_only=True) as c:
                if tables != set(c.execute("show tables").fetchall()):
                    raise ValueError(db + " table list")
                for (t,) in sorted(tables):
                    sql = "select count(*) from " + t
                    cur.execute(sql)
                    if cur.fetchone() != c.execute(sql).fetchone():
                        raise ValueError(db + "." + t)
                    if t.startswith("ads_") or t == "run_info":
                        sql = "select * from " + t
                        cur.execute(sql)
                        if sorted(cur.fetchall()) != sorted(c.execute(sql).fetchall()):
                            raise ValueError(db + "." + t + " values")
            print(db, len(tables), "OK")


if __name__ == "__main__":
    verify()
