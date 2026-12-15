from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    import numpy as np

    rng = np.random.default_rng(r.randint(1, 100000))
    mmr = {u: max(650, min(3300, round(r.gauss(1500, 400)))) for u in U}
    streak, paid, levels = Counter(), Counter(), Counter()
    first, passes = {}, set()
    for s in (1, 2):
        a(
            "season_config",
            s,
            "联赛" + str(s),
            time((s - 1) * 60, -36000),
            time(s * 60, -36001),
            68,
        )
    for h in range(1001, 1017):
        a("entity_config", h, "选手" + str(h), "hero", "controller", "standard", None)
    for h, name, t, price in [
        (0, "原款", "skin", 0),
        (3001, "流光", "skin", 88),
        (4001, "赛季证", "battle_pass", 68),
    ]:
        a("entity_config", h, name, t, None, "epic", price)
    for d in range(120):
        dt, s = date(d), 1 + d // 60
        active = sorted(
            [u for u in U if r.random() < 0.63 * (0.65 if streak[u] <= -4 else 1)],
            key=mmr.get,
        )
        played = {}
        if d % 60 == 0:
            levels.clear()
        for j in range(0, len(active) - 9, 10):
            g = active[j : j + 10]
            r.shuffle(g)

            def gap():
                return (sum(mmr[u] for u in g[:5]) - sum(mmr[u] for u in g[5:])) / 5

            for _ in range(40):
                if abs(gap()) < 40:
                    break
                r.shuffle(g)
            if abs(gap()) > 80:
                continue
            win = 0 if r.random() < 1 / (1 + 10 ** (-gap() / 400)) else 1
            k = rng.poisson(6.5, 10).tolist()
            scores = [sum(k[:5]), sum(k[5:])]
            if scores[0] == scores[1]:
                k[0] += 1
                scores[0] += 1
            if scores[win] < scores[1 - win]:
                k = k[5:] + k[:5]
                scores.reverse()
            mid = f"M{d}_{j}"
            teams = ["TEAM_A", "TEAM_B"]
            dur = r.randint(800, 2100)
            a(
                "match_summary",
                mid,
                s,
                "ranked",
                "MAP_01",
                time(d, 300),
                time(d, 300 + dur),
                dur,
                *scores,
                teams[win],
                int(abs(scores[0] - scores[1]) >= 14),
                dt,
            )
            picks = r.sample(range(1001, 1017), 12)
            for i, u in enumerate(g):
                side = i // 5
                ok = int(side == win)
                delta = (2 * ok - 1) * 20
                party = i % 5 < 2 and j % 30 == 0
                a(
                    "match_player_detail",
                    mid,
                    u,
                    teams[side],
                    mid + str(side) if party else None,
                    2 if party else 1,
                    r.randint(5, 95),
                    mmr[u],
                    delta,
                    picks[i],
                    0,
                    k[i],
                    k[(i + 5) % 10],
                    r.randint(0, 17),
                    r.randint(3000, 30000),
                    None,
                    ok,
                    int(r.random() < 0.015),
                    dt,
                )
                a("ban_pick_log", mid, u, "PICK", picks[i], dt)
                if i % 5 == 0:
                    a("ban_pick_log", mid, u, "BAN", picks[10 + side], dt)
                mmr[u] += delta
                streak[u] = max(streak[u], 0) + 1 if ok else min(streak[u], 0) - 1
                levels[u] += 2
                played[u] = ok
        for u in U:
            if u in active:
                a(
                    "login_log",
                    u,
                    time(d),
                    time(d, 3000),
                    3000,
                    r.randint(15, 180),
                    60,
                    dt,
                )
                if r.random() < 0.006 * (3 if d % 60 < 7 or d % 60 >= 53 else 1):
                    bp = (s, u) not in passes and r.random() < 0.7
                    value = 68 if bp else 88
                    if bp:
                        passes.add((s, u))
                    first.setdefault(u, time(d, 120))
                    paid[u] += value
                    a(
                        "commerce_order",
                        u,
                        s,
                        time(d, 120),
                        4001 if bp else 3001,
                        value,
                        "SUCCESS",
                        dt,
                    )
            a(
                "user_daily_snapshot",
                u,
                s,
                mmr[u],
                ["Bronze", "Silver", "Gold", "Platinum", "Diamond"][
                    sum(mmr[u] >= x for x in [1000, 1400, 1800, 2200])
                ],
                min(100, levels[u]),
                int((s, u) in passes),
                int(u in played),
                played.get(u, 0),
                streak[u],
                paid[u],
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
            (
                "non_payer"
                if not paid[u]
                else (
                    "bp_only"
                    if paid[u] == 68 * sum((s, u) in passes for s in [1, 2])
                    else "skin_collector"
                )
            ),
        )
