from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    gold, level, paid = Counter(), Counter(), Counter()
    guild, server, role, kind = {}, {}, {}, {}
    for s in [1001, 1002]:
        a("server_config", s, "区" + str(s), date(0), None, "ACTIVE")
        for i in range(8):
            a("guild_info", s * 10 + i, s, "行会" + str(i), 8, date(0), int(i < 2))
    for i, u in enumerate(U):
        server[u] = 1001 + i % 2
        role[u] = u + 100000000
        guild[u] = server[u] * 10 + r.randrange(8) if r.random() < 0.65 else None
        kind[u] = ["TANK", "HEALER"] + ["DPS"] * 4
        kind[u] = kind[u][i // 2 % 6]
    bots = set(U[: round(w.n * 0.03)])
    for d in range(42):
        dt = date(d)
        active = defaultdict(list)
        social = Counter()

        def flow(u, x, t, reason):
            a(
                "currency_flow",
                role[u],
                server[u],
                time(d, t),
                "UNBOUND_GOLD",
                "IN" if x > 0 else "OUT",
                abs(x),
                gold[u],
                gold[u] + x,
                reason,
                dt,
            )
            gold[u] += x

        for u in U:
            if not d or u in bots or r.random() < (0.73 if guild[u] else 0.29):
                length = 61000 if u in bots else 5700
                a(
                    "login_log",
                    role[u],
                    server[u],
                    time(d, -28800 if u in bots else 0),
                    time(d, 32200 if u in bots else length),
                    length,
                    "cluster" if u in bots else str(u),
                    dt,
                )
                flow(u, 5000 if not d else r.randint(400, 1000), 10, "DAILY")
                if u in bots:
                    continue
                level[u] += 1
                social[u] = r.randint(3, 8) if guild[u] else r.randrange(3)
                active[server[u]].append(u)
                if r.random() < 0.008:
                    paid[u] += 30
                    a(
                        "commerce_order",
                        u,
                        role[u],
                        server[u],
                        time(d, 100),
                        "monthly_pass",
                        30,
                        "SUCCESS",
                        dt,
                    )
                if gold[u] > 500:
                    flow(u, -350, 150, "UPGRADE")
        for s, g in active.items():
            r.shuffle(g)
            for seller, buyer in zip(g[::2], g[1::2]):
                price = (
                    10000
                    if r.random() < 0.02
                    else r.randint(420, 560) + d * (s - 1000) * 4
                )
                tax = price // 20
                if gold[buyer] >= price:
                    a(
                        "auction_trade_log",
                        s,
                        role[seller],
                        role[buyer],
                        "GEAR_MAT",
                        1,
                        price,
                        tax,
                        time(d, 220),
                        dt,
                    )
                    flow(seller, price - tax, 220, "AUCTION_SELL")
                    flow(buyer, -price, 220, "AUCTION_BUY")
            pools = [[u for u in g if kind[u] == k] for k in ["TANK", "HEALER", "DPS"]]
            for j in range(min(len(g) // n for g, n in zip(pools, [2, 2, 8]))):
                ok = int(r.random() < 0.38 + d * 0.01)
                wipes = r.randrange(4) if ok else 5
                for pool, n in zip(pools, [2, 2, 8]):
                    for u in pool[j * n : j * n + n]:
                        a(
                            "dungeon_raid_log",
                            f"I{s}_{d}_{j}",
                            role[u],
                            s,
                            "RAID_12P_HEROIC",
                            "HEROIC",
                            time(d, 300),
                            time(d, 3900),
                            ok,
                            wipes,
                            r.randint(1800, 5200),
                            ok * 100,
                            dt,
                        )
                        if ok:
                            flow(u, 100, 3900, "RAID")
        for u in U:
            a(
                "role_daily_snapshot",
                role[u],
                server[u],
                guild[u],
                1 + level[u],
                1000 + level[u] * 230,
                gold[u],
                0,
                social[u],
                int(u in bots),
                dt,
            )
    for u in U:
        a(
            "role_info",
            role[u],
            u,
            server[u],
            ["TANK", "HEALER", "DPS"].index(kind[u]) + 1,
            kind[u],
            time(0, -30000),
            date(0),
            "organic",
            "monthly_card" if paid[u] else "non_payer",
        )
