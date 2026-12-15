"""Run after engine.py. All fault injections roll back."""

import unittest
from engine import ROOT, Warehouse, schema, queries
import duckdb, json

faults = {
    "competitive": (
        "delete from dwd_match_player_detail where uid=100000001",
        "阵营人数",
    ),
    "extraction": (
        "update dwd_raid_player_detail set net_profit=net_profit+1 where uid=100000001",
        "结算",
    ),
    "mmorpg": (
        "update dwd_currency_flow set after_balance=-1 where role_id=200000001",
        "流水连续",
    ),
    "content": (
        "update dwd_gacha_detail set pity_count=91 where uid=100000001",
        "保底状态",
    ),
    "slg": ("update dwd_recharge_order set days_since_reg=-1", "日龄"),
    "casual": (
        "update dws_user_daily_snapshot set daily_total_rev_rmb=daily_total_rev_rmb+0.0001 where uid=100000001",
        "收入对账",
    ),
    "sim": (
        "update dwd_gacha_collect_log set is_new_collection=0 where uid=100000001",
        "首次唯一",
    ),
    "b2p": (
        "update dwd_boss_encounter_log set attempt_seq=99 where uid=100000001",
        "挑战顺序",
    ),
}


class TestWarehouse(unittest.TestCase):
    def test_projects(self):
        for key, (fault, expected) in faults.items():
            with self.subTest(project=key):
                p = next(ROOT.glob(key + "*-analytics"))
                with duckdb.connect(str(p / "local/warehouse.duckdb")) as c:
                    w = Warehouse.__new__(Warehouse)
                    w.c, w.p, w.spec = c, p, schema(p)
                    results = json.loads(
                        (p / "summary/results.json").read_text(encoding="utf8")
                    )
                    self.assertEqual(w.validate(), results["checks"])
                    for i, (title, sql) in enumerate(queries(p, "analysis"), 1):
                        self.assertEqual(
                            json.loads(
                                json.dumps(c.execute(sql).fetchall(), default=float)
                            ),
                            results["metrics"][title][1],
                        )
                        self.assertEqual(
                            c.execute(f"select * from ads_{i:02}").fetchall(),
                            c.execute(sql).fetchall(),
                        )
                    c.execute("begin")
                    try:
                        c.execute(fault)
                        with self.assertRaisesRegex(ValueError, expected):
                            w.validate()
                    finally:
                        c.execute("rollback")
                    print(key, "rollback OK")


if __name__ == "__main__":
    unittest.main()
