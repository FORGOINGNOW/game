from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    for i in range(1, 201):
        a(
            "stage_map_config",
            f"L{i}",
            "OFFICIAL_LEVEL",
            i,
            int(i % 10 == 0),
            None,
            date(0),
        )
    a("stage_map_config", "UGC", "UGC_CREATOR", None, 0, BASE, date(0))
    a("stage_map_config", "PARTY", "OFFICIAL_PARTY", None, 0, None, date(0))
    for u in U:
        invited = (u - BASE) % 5 == 4
        start = int(invited)
        tier = r.choice(["HIGH", "MID", "LOW"])
        mean = {"HIGH": 0.12, "MID": 0.06, "LOW": 0.025}[tier]
        source = "SOCIAL_SHARE" if invited else r.choice(["AD_PAID", "ORGANIC"])
        if invited:
            a(
                "social_share_log",
                u - 1,
                "WECHAT_CHAT",
                "TEAM_UP",
                time(0, 450),
                1,
                date(0),
            )
        level = tries = paid = noad = fatigue = 0
        plays = Counter()
        for d in range(start, 32):
            dt = date(d)
            rv = inter = rev = money = 0
            if d == start or r.random() < 0.52 * (0.70 if fatigue else 1):
                if r.random() < 0.012:
                    prod = (
                        "no_ad_card" if not noad and r.random() < 0.45 else "blind_box"
                    )
                    money = 18 if prod == "no_ad_card" else 6
                    a("iap_order", u, time(d, 10), prod, money, "SUCCESS", dt)
                    paid += money
                    noad = int(noad or prod == "no_ad_card")
                n = r.randint(5, 19)
                for i in range(n):
                    sec = 60 + 120 * i
                    if r.random() < 0.16 or level >= 200:
                        key = r.choice(["PARTY", "UGC"])
                        plays[key] += 1
                        a(
                            "stage_play_log",
                            u,
                            key,
                            plays[key],
                            r.choice([2, 4]),
                            time(d, sec),
                            60,
                            r.randrange(2),
                            0,
                            0,
                            int(key == "UGC" and r.random() < 0.3),
                            dt,
                        )
                        continue
                    k = level + 1
                    tries += 1
                    gate = k % 10 == 0
                    ok = r.random() < max(0.18, 0.92 * exp(-0.006 * k) - 0.25 * gate)
                    revive = not ok and r.random() < 0.14 * (3.5 if gate else 1)
                    item = (
                        not ok
                        and not revive
                        and paid > 0
                        and r.random() < 0.08 * (3.5 if gate else 1)
                    )
                    a(
                        "stage_play_log",
                        u,
                        "L" + str(k),
                        tries,
                        1,
                        time(d, sec),
                        60,
                        int(ok),
                        int(revive),
                        int(item),
                        0,
                        dt,
                    )
                    if ok:
                        level += 1
                        tries = 0
                    if revive or (not noad and r.random() < 0.85):
                        rv += int(revive)
                        inter += int(not revive)
                        amt = (
                            0
                            if noad
                            else max(
                                1,
                                round(
                                    10000
                                    * r.gauss(mean, mean / 4)
                                    * (1 if revive else 0.5)
                                ),
                            )
                        )
                        rev += amt
                        a(
                            "ad_impression_log",
                            u,
                            time(d, sec + 65),
                            "REWARDED_VIDEO" if revive else "INTERSTITIAL",
                            "FAIL_REVIVE" if revive else "STAGE_END_POP",
                            1,
                            amt / 10000,
                            dt,
                        )
                fatigue = inter > 12
                a(
                    "login_session_log",
                    u,
                    time(d),
                    time(d, 60 + 120 * n),
                    60 + 120 * n,
                    (
                        "AFTER_AD"
                        if r.random() < (0.42 if fatigue else 0.06)
                        else "NORMAL_CLOSE"
                    ),
                    dt,
                )
            else:
                fatigue = 0
            a(
                "user_daily_snapshot",
                u,
                level,
                noad,
                rv,
                inter,
                rev / 10000,
                money,
                rev / 10000 + money,
                0,
                dt,
            )
        a(
            "user_info",
            u,
            time(start, -60),
            date(start),
            source,
            u - 1 if invited else None,
            "WECHAT_MINI",
            tier,
            "minnow_iap" if paid else "ad_only",
        )
