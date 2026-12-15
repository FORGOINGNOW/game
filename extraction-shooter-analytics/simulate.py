from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    cash = {u: 1600000 for u in U}
    fails, expiry, paid = Counter(), Counter(), Counter()
    first = {}
    for k in range(3):
        a(
            "map_config",
            "ZONE" + str(k),
            "区域" + str(k + 1),
            k + 1,
            [0, 50000, 500000][k],
            [0, 12000, 40000][k],
            10,
        )
    a("item_config", 4001, "纪念章", "loot_collectible", "blue", 500, 1)
    for d in range(60):
        dt = date(d)
        groups = defaultdict(list)
        outcome = {}
        for u in U:
            risk = fails[u] >= 4 or cash[u] < 50000
            if r.random() > 0.58 * (0.6 if risk else 1):
                continue
            a("login_log", u, time(d), time(d, 2400), 2400, 40, 90, dt)
            if expiry[u] <= d and r.random() < 0.009:
                first.setdefault(u, time(d, 10))
                paid[u] += 30
                expiry[u] = d + 30
                a("commerce_order", u, time(d, 10), "safebox_30d", 30, "SUCCESS", dt)
            scav = cash[u] < 20000 or r.random() < (0.7 if risk else 0.15)
            k = (
                0
                if scav or cash[u] < 150000
                else r.choices([0, 1, 2], [15, 65, 20 if cash[u] > 700000 else 0])[0]
            )
            groups[k].append((u, scav))
        for k, players in groups.items():
            r.shuffle(players)
            for j in range(0, len(players), 10):
                group = players[j : j + 10]
                mid = f"R{d}_{k}_{j}"
                pmcs = sum(not sc for u, sc in group)
                a(
                    "raid_summary",
                    mid,
                    "ZONE" + str(k),
                    time(d, 100),
                    time(d, 1900),
                    1800,
                    pmcs,
                    30000000,
                    dt,
                )
                kills = Counter()
                for u, sc in group:
                    ok = r.random() < [0.29, 0.51, 0.43][k]
                    outcome[u] = int(ok)
                    if not sc and not ok and len(group) > 1:
                        kills[r.choice([v for v, _ in group if v != u])] += 1
                for u, sc in group:
                    ok = outcome[u]
                    box = 0 if sc else 6 if expiry[u] > d else 2
                    cost = 0 if sc else [12000, 100000, 550000][k]
                    fee = [0, 12000, 40000][k]
                    spend = cost // 10
                    loot = (
                        int(r.lognormvariate([10.9, 12.4, 14][k], 0.46))
                        if ok
                        else (
                            r.randint(80000, 210000)
                            if box == 6
                            else r.randint(0, 9000) if box else 0
                        )
                    )
                    profit = loot - cost - spend - fee
                    cash[u] += profit
                    fails[u] = 0 if ok else fails[u] + 1
                    a(
                        "raid_player_detail",
                        mid,
                        u,
                        None,
                        "SCAV" if sc else "PMC",
                        box,
                        cost,
                        spend,
                        r.randint(1, 18),
                        kills[u],
                        r.randint(0, 4),
                        r.randint(180, 1800),
                        "EXTRACTED" if ok else "KIA",
                        "EXIT" if ok else None,
                        loot,
                        profit,
                        0,
                        dt,
                    )
                if len(group) > 1:
                    seller, buyer = group[0][0], group[1][0]
                    price = 10000 if r.random() < 0.02 else r.randint(450, 550)
                    if cash[buyer] >= price:
                        a(
                            "market_trade_log",
                            seller,
                            buyer,
                            4001,
                            1,
                            price,
                            price // 20,
                            time(d, 2000),
                            dt,
                        )
                        cash[seller] += price - price // 20
                        cash[buyer] -= price
        for u in U:
            a(
                "user_daily_snapshot",
                u,
                cash[u],
                cash[u],
                6 if expiry[u] > d else 2,
                int(u in outcome),
                outcome.get(u, 0),
                fails[u],
                int(cash[u] < 50000),
                dt,
            )
    for u in U:
        a(
            "user_info",
            u,
            time(0, -60),
            date(0),
            "organic",
            "PC",
            first.get(u),
            "safebox_sub" if paid[u] else "non_payer",
        )
