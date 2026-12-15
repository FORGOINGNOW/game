from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    for i in range(4):
        a(
            "event_campaign",
            "E" + str(i),
            ["NORMAL_PATCH", "BIRTHDAY", "COZY_EVENT", "FESTIVAL_BANNER"][i],
            [0, 1, 0, 2][i],
            time(i * 14, -36000),
            time((i + 1) * 14, -36001),
        )
    for i in range(1, 6):
        a("collectible_config", 1000 + i, "card_memory", i, "ROMANTIC", 5, None)
    for i in range(1, 31):
        a(
            "collectible_config",
            2000 + i,
            "outfit_piece",
            0,
            "ELEGANT",
            4,
            "SET" + str((i - 1) // 5),
        )
        a("collectible_config", 3000 + i, "furniture", 0, "COZY", 3, None)
    for u in U:
        fav = r.randint(1, 5)
        seg = r.choices(
            ["non_payer", "card_pass", "collector", "whale"], [84, 11, 4, 1]
        )[0]
        first = None
        owned = set()
        paid = bonds = pity = 0
        for d in range(56):
            dt = date(d)
            phase = d // 14
            camp = "E" + str(phase)
            if d % 14 == 0:
                pity = 0
            mult = 3 if fav == [0, 1, 0, 2][phase] else 1
            money = b = c = 0
            if not d or r.random() < 0.45 * (1.8 if d % 14 == 0 else 1):
                a("login_log", u, time(d), time(d, 7200), 7200, dt)
                if seg != "non_payer" and (
                    d == 0
                    or r.random()
                    < mult * {"card_pass": 0.02, "collector": 0.09, "whale": 0.21}[seg]
                ):
                    money = {"card_pass": 30, "collector": 98, "whale": 648}[seg]
                    status = "REFUNDED" if d and r.random() < 0.04 else "SUCCESS"
                    a(
                        "commerce_order",
                        u,
                        camp,
                        time(d, 15),
                        {
                            "card_pass": "monthly_card",
                            "collector": "outfit_bundle",
                            "whale": "gacha_pack",
                        }[seg],
                        money,
                        status,
                        dt,
                    )
                    if status == "REFUNDED":
                        money = 0
                    first = first or time(d, 15)
                    paid += money
                new = False
                for j in range(mult * r.randint(0, 3) + (10 if money else 0)):
                    pity += 1
                    item = (
                        1000 + (fav if mult == 3 else r.randint(1, 5))
                        if pity == 70 or r.random() < 0.02
                        else r.choice([2000, 3000]) + r.randint(1, 30)
                    )
                    a(
                        "gacha_collect_log",
                        u,
                        camp,
                        time(d, 30 + j),
                        "PAID_GEM" if money else "FREE_GEM",
                        pity,
                        item,
                        {1: 5, 2: 4, 3: 3}[item // 1000],
                        int(item not in owned),
                        dt,
                    )
                    new |= item > 3000 and item not in owned
                    owned.add(item)
                    if item < 2000:
                        pity = 0
                acts = [
                    r.choice(["STORY_DATE", "COMPANION_TOUCH"]) for _ in range(mult)
                ]
                if r.random() < 0.6:
                    acts.append(r.choice(["DRESS_UP", "HOME_BUILD"]))
                if r.random() < (0.3 if new else 0.1):
                    acts.append("PHOTO_SHARE")
                for j, act in enumerate(acts):
                    bond = act in ["STORY_DATE", "COMPANION_TOUCH"]
                    b += int(bond)
                    c += int(not bond)
                    a(
                        "bond_creation_log",
                        u,
                        act,
                        fav if bond else 0,
                        act + str(d),
                        time(d, 100 + j * 1200),
                        min(1100, max(10, int(r.lognormvariate(5.9, 0.48)))),
                        int(r.random() < 0.76),
                        dt,
                    )
            bonds += b
            a(
                "user_daily_snapshot",
                u,
                fav,
                1 + bonds // 4,
                len(owned),
                b,
                c,
                money,
                paid,
                dt,
            )
        a("user_info", u, time(0, -60), date(0), "organic", fav, first, seg)
