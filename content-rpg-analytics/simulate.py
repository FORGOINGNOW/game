from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    for k in [101, 102, 201, 1001, 1002, 1003, 1004, 1005, 1006, 2001, 2002]:
        a(
            "item_config",
            k,
            "物品" + str(k),
            (
                "currency"
                if k < 200
                else (
                    "gacha_ticket"
                    if k == 201
                    else "character" if k < 2000 else "weapon"
                )
            ),
            1 if k < 1000 else 4 if k in (1001, 2002) else 3 if k == 2001 else 5,
        )
    for i in range(4):
        a(
            "gacha_pool",
            i + 1,
            "限定" + str(i + 1),
            "limited_char",
            1002 + i,
            time(i * 21, -36000),
            time(i * 21 + 21, -36001),
        )
    for u in U:
        seg = r.choices(["non_payer", "minnow", "dolphin", "whale"], [82, 13, 4, 1])[0]
        first = None
        paid = 0
        balance = Counter()
        obtained = {1001: time(0, -30)}
        copies = Counter({1001: 1})
        pity = guarantee = level = 0
        for d in range(84):
            dt = date(d)
            t = d % 42 + 1
            pulse = (
                (3.5 if t <= 3 else 2.2) * exp(-0.3 * ((t - 1) % 21))
                if (t - 1) % 21 < 3
                else (0.75 + 0.25 * exp(-0.05 * t))
                * (1.15 if time(d).weekday() >= 5 else 1)
            )
            online = 0
            pool = 1 + d // 21
            value = {
                "non_payer": 0,
                "minnow": 30 if d % 30 == 0 else 0,
                "dolphin": 328 if d % 42 == 0 else 0,
                "whale": 648 if d % 21 < 5 else 0,
            }[seg]
            if d == 0 or value or r.random() < 0.45 * pulse:
                level += 1
                online = r.randint(1800, 5100)
                a(
                    "login_log",
                    u,
                    time(d),
                    time(d, online),
                    online,
                    r.randint(36, 90),
                    dt,
                )
                sec = 10

                def flow(k, x, reason):
                    nonlocal sec
                    sec += 1
                    a(
                        "resource_flow",
                        u,
                        time(d, sec),
                        k,
                        "IN" if x > 0 else "OUT",
                        abs(x),
                        balance[k],
                        balance[k] + x,
                        reason,
                        dt,
                    )
                    balance[k] += x

                if value:
                    first = first or time(d, 5)
                    paid += value
                    a(
                        "recharge_order",
                        u,
                        time(d, 5),
                        "monthly_card" if value == 30 else "topup_" + str(value),
                        value,
                        "SUCCESS",
                        dt,
                    )
                    flow(102, value * 10, "RECHARGE")
                flow(101, 1600 if d == 0 else 260, "DAILY_QUEST")
                for _ in range(round(2 * pulse) + (6 if value else 0)):
                    if balance[101] < 160:
                        if balance[102] < 160:
                            break
                        flow(102, -160, "RECHARGE_CONVERT")
                        flow(101, 160, "RECHARGE_CONVERT")
                    flow(101, -160, "GACHA_EXCHANGE")
                    flow(201, 1, "GACHA_EXCHANGE")
                    flow(201, -1, "GACHA")
                    pity += 1
                    rare = pity == 90 or r.random() < 0.006 + 0.06 * max(0, pity - 73)
                    item = (
                        (1001 + pool if guarantee or r.random() < 0.5 else 1006)
                        if rare
                        else 2002 if r.random() < 0.06 else 2001
                    )
                    sec += 1
                    a(
                        "gacha_detail",
                        u,
                        pool,
                        time(d, sec),
                        1,
                        201,
                        pity,
                        guarantee,
                        item,
                        5 if rare else 4 if item == 2002 else 3,
                        dt,
                    )
                    if rare:
                        guarantee = int(item == 1006)
                        pity = 0
                        obtained.setdefault(item, time(d, sec))
                        copies[item] += 1
                abyss = level > 10 and r.random() < 0.4
                ok = r.random() < (0.6 if abyss else 0.92)
                a(
                    "quest_battle_log",
                    u,
                    "ABYSS" if abyss else "MAIN_QUEST",
                    "ABYSS_1" if abyss else "STORY",
                    time(d, 300),
                    time(d, 600),
                    "COMPLETE" if ok else "FAIL",
                    3 * int(ok) if abyss else None,
                    0,
                    "[1001]",
                    dt,
                )
            a(
                "user_daily_snapshot",
                u,
                min(60, level),
                balance[101],
                balance[102],
                paid,
                online,
                int(online > 0),
                dt,
            )
            for item, stamp in obtained.items():
                lv = min(90, 1 + (time(d) - stamp).days * 2)
                a(
                    "user_character_snapshot",
                    u,
                    item,
                    stamp,
                    lv,
                    min(6, lv // 15),
                    min(6, copies[item] - 1),
                    dt,
                )
        a(
            "user_info",
            u,
            time(0, -60),
            date(0),
            "organic",
            r.choice(["high", "mid", "low"]),
            first,
            seg,
        )
