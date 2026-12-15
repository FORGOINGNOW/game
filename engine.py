"""Run from any directory. Only aggregated query results leave local/."""

import argparse, re, json, random, runpy, os, sys
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict
import duckdb, pyarrow as pa

ROOT = Path(__file__).resolve().parent
BASE = 100000001


def time(day, sec=0):
    return datetime(2026, 1, 1, 10) + timedelta(days=day, seconds=sec)


def date(day):
    return time(day).date().isoformat()


def schema(p):
    out = {}
    for section in (p / "schema.md").read_text(encoding="utf8").split("#### ")[1:]:
        name = section.split(chr(96))[1]
        cols = {}
        for line in section.splitlines():
            if line.startswith("| " + chr(96)):
                k, t, rule = [x.strip(" " + chr(96)) for x in line.split("|")[1:4]]
                cols[k] = (
                    t.replace("STRING", "VARCHAR"),
                    "PK" in rule or (name.startswith("dws") and k == "dt"),
                    "NULLABLE" in rule or k in ("guild_id", "alliance_id"),
                )
        out[name] = cols
    return out


class Warehouse:
    def __init__(self, p, c, n, seed):
        self.p, self.c, self.n, self.r = p, c, n, random.Random(seed)
        self.spec = schema(p)
        self.users = list(range(BASE, BASE + n))
        self.rows = defaultdict(list)
        self.ids = defaultdict(int)
        self.names = {t.split("_", 1)[1]: t for t in self.spec}
        for t, cols in self.spec.items():
            fields = ",".join(f'"{k}" {v[0]}' for k, v in cols.items())
            c.execute(f"create table ods_{t} ({fields}, ingest_seq bigint)")

    def add(self, key, *args):
        t = self.names[key]
        self.ids[t] += 1
        if len(args) == len(self.spec[t]) - 1:
            args = (str(self.ids[t]), *args)
        if len(args) != len(self.spec[t]):
            raise ValueError((t, args))
        self.rows[t].append((*args, self.ids[t]))
        if len(self.rows[t]) >= 30000:
            self.flush(t)

    def flush(self, t):
        if not self.rows[t]:
            return
        batch = pa.Table.from_arrays(
            [pa.array(col) for col in zip(*self.rows[t])],
            names=[*self.spec[t], "ingest_seq"],
        )
        self.c.execute(f"insert into ods_{t} select * from batch")
        self.rows[t].clear()

    def clean(self):
        for t, cols in self.spec.items():
            self.flush(t)
            pk = ",".join(k for k, v in cols.items() if v[1])
            if t.startswith("dwd"):
                self.c.execute(
                    f"insert into ods_{t} select * replace (ingest_seq+100000000 as ingest_seq) from ods_{t} where ingest_seq=1"
                )
            self.c.execute(
                f"create table {t} as select * exclude (ingest_seq) from ods_{t} qualify row_number() over(partition by {pk} order by ingest_seq)=1"
            )
        self.c.execute((self.p / "sql/clean.sql").read_text(encoding="utf8"))

    def validate(self):
        c = self.c
        refs = {}
        checks = {}
        for t, cols in self.spec.items():
            pk = ",".join(k for k, v in cols.items() if v[1])
            if t.startswith("dim") or t.endswith("_summary"):
                refs[pk.split(",")[0]] = t
            required = " or ".join(
                k + " is null" for k, v in cols.items() if v[1] or not v[2]
            )
            checks[t] = (
                f"select 1 from {t} where {required} union all select 1 from {t} group by {pk} having count(*)>1 union all select 1 where not exists(select 1 from {t})"
            )
        aliases = dict(
            hero_or_weapon_id="entity_id",
            equipped_skin_id="entity_id",
            output_item_id="item_id",
            up_item_id="item_id",
            cost_item_id="item_id",
            obtained_item_id="item_id",
            character_id="item_id" if "dim_gacha_pool" in self.spec else "character_id",
        )
        fk = []
        for t, cols in self.spec.items():
            for k in cols:
                target = aliases.get(
                    k,
                    re.sub(
                        "^(seller|buyer|attacker|defender|sender|inviter|creator)_",
                        "",
                        k,
                    ),
                )
                if target in refs and (refs[target] != t or k != target):
                    fk.append(
                        f"select 1 from {t} a where a.{k} is not null and not exists(select 1 from {refs[target]} b where b.{target}=a.{k})"
                    )
        checks["外键完整性"] = " union all ".join(fk)
        checks.update(queries(self.p, "qa"))
        results = {}
        for name, sql in checks.items():
            bad = c.execute(f"select count(*) from ({sql}) violations").fetchone()[0]
            if bad:
                raise ValueError(f"{name} 违规 {bad} 行")
            results[name] = bad
        return results


def queries(p, kind):
    for block in (p / f"sql/{kind}.sql").read_text(encoding="utf8").split("-- @")[1:]:
        title, sql = block.strip().split("\n", 1)
        yield title.strip(), sql.strip().rstrip(";")


def build(p, n, seed, verify=False):
    local = p / "local"
    local.mkdir(exist_ok=True)
    path = local / "warehouse.duckdb"
    tmp = local / "building.duckdb"
    if not verify and tmp.exists():
        tmp.unlink()
    with duckdb.connect(str(path if verify else tmp), read_only=verify) as c:
        c.execute("set threads=4")
        w = Warehouse.__new__(Warehouse)
        w.p, w.c, w.spec = p, c, schema(p)
        if not verify:
            w.__init__(p, c, n, seed)
            runpy.run_path(str(p / "simulate.py"))["simulate"](w)
            w.clean()
            c.execute(
                "create table run_info as select ? as sample_size, ? as seed", [n, seed]
            )
        n, seed = c.execute("select * from run_info").fetchone()
        checks = w.validate()
        counts = {
            t: c.execute("select count(*) from " + t).fetchone()[0] for t in w.spec
        }
        metrics = {}
        for i, (title, sql) in enumerate(queries(p, "analysis")):
            if not verify:
                c.execute(f"create table ads_{i+1:02} as " + sql)
            result = c.execute(sql)
            rows = result.fetchall()
            if not rows:
                raise ValueError(title)
            metrics[title] = [list(x[0] for x in result.description), rows]
        data = dict(n=n, seed=seed, checks=checks, counts=counts, metrics=metrics)
    if not verify:
        tmp.replace(path)
    print(p.name, sum(counts.values()), len(checks), list(metrics), flush=True)
    if not verify:
        (p / "summary/results.json").write_text(
            json.dumps(data, ensure_ascii=False, default=float, indent=1),
            encoding="utf8",
        )
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project", nargs="?", default="all")
    parser.add_argument("--n", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=20261215)
    parser.add_argument("--verify", action="store_true")
    a = parser.parse_args()
    projects = [
        p
        for p in sorted(ROOT.glob("*-analytics"))
        if a.project == "all" or p.name.startswith(a.project)
    ]
    if not projects:
        parser.error("项目不存在")
    sys.modules["engine"] = sys.modules[__name__]
    for p in projects:
        build(p, a.n, a.seed, a.verify)
