from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    farms = set(U[: round(0.04 * w.n)])
    servers = {u: 3001 + u % 2 for u in U}
    for s in (3001, 3002):
        a("server_season", s, 1, date(0), date(89), "SHU")
        for j in range(3):
            a("alliance_info", s * 10 + j, s, "联盟" + str(j), j + 1, 200, date(0))
    paid, gems, level = Counter(), Counter(), Counter()
    alliance, segment, first = {}, {}, {}
    for i, u in enumerate(U):
        alliance[u] = (
            servers[u] * 10 + i // 2 % 3
            if i < 1200 and r.random() < 0.64 and u not in farms
            else None
        )
        segment[u] = (
            "non_payer"
            if u in farms
            else (
                "whale"
                if u in U[-2:]
                else r.choices(
                    ["non_payer", "monthly_card", "mid_core", "whale"],
                    [75, 18, 5.6, 1.4],
                )[0]
            )
        )
    for d in range(90):
        dt = date(d)
        merit = Counter()
        for u in U:
            s = servers[u]
            if u in farms and d % 7 < 5:
                owner = U[-1] if servers[U[-1]] == s else U[-2]
                a(
                    "pvp_battle_log",
                    s,
                    owner,
                    u,
                    "CITY_RAID",
                    time(d, 1200 + u - BASE),
                    0,
                    0,
                    0,
                    2500000,
                    1,
                    dt,
                )
            seg = segment[u]
            value = (
                648
                if seg == "whale" and d in (0, 1, 2, 21, 42)
                else (
                    30
                    if seg == "monthly_card" and d % 30 == 0
                    else (
                        98
                        if seg == "mid_core"
                        and (d == 0 or r.random() < 0.08 * exp(-d / 35))
                        else 0
                    )
                )
            )
            if (
                d == 0
                or value
                or u in farms
                or u in U[-2:]
                or r.random() < (0.77 if alliance[u] else 0.19)
            ):
                a(
                    "login_log",
                    u,
                    s,
                    time(d),
                    time(d, 3000),
                    3000,
                    "shared" if u in farms else str(u),
                    dt,
                )
                level[u] = min(15 if u in farms else 25, level[u] + 1)
                if value:
                    status = "REFUNDED" if d > 0 and r.random() < 0.025 else "SUCCESS"
                    a(
                        "recharge_order",
                        u,
                        s,
                        time(d, 60),
                        d,
                        (
                            "monthly_card"
                            if value == 30
                            else "speedup_bundle" if value == 98 else "gacha_pack"
                        ),
                        value,
                        status,
                        dt,
                    )
                    if status == "SUCCESS":
                        paid[u] += value
                        gems[u] += value * 10
                        first.setdefault(u, time(d, 60))
                gems[u] += 50
                if u not in farms:
                    if gems[u] >= 100:
                        draw = r.random() < 0.55
                        a(
                            "gacha_speedup_log",
                            u,
                            s,
                            time(d, 100),
                            "HERO_GACHA" if draw else "BUILD_SPEEDUP",
                            100,
                            0 if draw else 60,
                            int(draw and r.random() < 0.03),
                            dt,
                        )
                        gems[u] -= 100
                    v = U[(u - BASE + 2) % len(U)]
                    if v not in farms:
                        x, y = r.randint(30, 800), r.randint(30, 800)
                        merit[u] = (x + y) // 5
                        a(
                            "pvp_battle_log",
                            s,
                            u,
                            v,
                            "FIELD_PVP",
                            time(d, 500),
                            x,
                            y,
                            merit[u],
                            0,
                            int(x < y),
                            dt,
                        )
            a(
                "user_daily_snapshot",
                u,
                s,
                alliance[u],
                level[u],
                level[u] * 5000 + paid[u] * 20,
                gems[u],
                paid[u],
                merit[u],
                int(u in farms),
                dt,
            )
    for u in U:
        channel = r.choice(["ORGANIC", "CAMP_DOUYIN_01", "CAMP_WECHAT_02"])
        a(
            "user_info",
            u,
            servers[u],
            time(0, -60),
            date(0),
            channel,
            0 if channel == "ORGANIC" else r.randint(70, 130),
            first.get(u),
            segment[u],
        )
