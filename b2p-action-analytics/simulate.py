from engine import BASE, date, time
from collections import defaultdict, Counter
from math import exp


def simulate(w):
    a, r, U = w.add, w.r, w.users
    targets = [2, 4, 6, 9, 7, 12]
    for i, k in enumerate(targets):
        a(
            "boss_chapter_config",
            101 + i,
            "章节" + str(i + 1),
            i + 1,
            "FINAL_BOSS" if i == 5 else "CHAPTER_BOSS",
            5 + 10 * i,
            k,
        )
    a("product_sku", "BASE_STD", "标准版", 268, date(0))
    a("product_sku", "DLC_EXPANSION_1", "扩展篇", 98, date(42))
    for u in U:
        start = (
            r.randrange(7)
            if r.random() < 0.58
            else r.choices(
                range(7, 56), [4 if j in (28, 42) else 1 for j in range(7, 56)]
            )[0]
        )
        gpu = r.choice(["LOW", "MID", "HIGH"])
        fps = {"LOW": 38, "MID": 72, "HIGH": 126}[gpu]
        unstable = gpu == "LOW" and r.random() < 0.35
        refund = r.random() < (0.4 if unstable else 0.025)
        a(
            "player_account",
            u,
            time(start, -120),
            date(start),
            "STEAM",
            "STANDARD",
            "CN",
            gpu,
            int(refund),
        )
        disc = 0.75 if start in [28, 42] else 1
        a(
            "sales_order_log",
            u,
            "BASE_STD",
            time(start, -120),
            disc,
            268 * disc,
            0 if refund else round(268 * disc * 0.7, 2),
            "REFUNDED" if refund else "COMPLETED",
            time(start, 6000) if refund else None,
            date(start),
        )
        remaining = (
            5400 if refund else int(max(2, min(145, r.gammavariate(2, 16))) * 3600)
        )
        total = deaths = cleared = ach = attempt = i = 0
        cycle = 1
        for d in range(start, 100):
            dt = date(d)
            if d == 42 and not refund and r.random() < (0.35 if cleared else 0.06):
                a(
                    "sales_order_log",
                    u,
                    "DLC_EXPANSION_1",
                    time(d, -60),
                    1,
                    98,
                    68.60,
                    "COMPLETED",
                    None,
                    dt,
                )
            if remaining and (d == start or r.random() < 0.66):
                for j in range(2 if d == start else 1):
                    sec = j * 3000
                    length = min(
                        2700 if d == start else r.randint(4000, 9000), remaining
                    )
                    if length <= 0:
                        break
                    reason = (
                        "CLIENT_CRASH" if unstable and d == start else "NORMAL_QUIT"
                    )
                    remaining -= length
                    if i < 6 and length >= 1200:
                        attempt += 1
                        ok = int(
                            r.random() < 1 / (1 + exp(-0.45 * (attempt - targets[i])))
                        )
                        a(
                            "boss_encounter_log",
                            u,
                            cycle,
                            101 + i,
                            attempt,
                            time(d, sec + 300),
                            r.randint(90, 480),
                            5 + 10 * i,
                            "FAST_COMBO",
                            ok,
                            r.randrange(6),
                            dt,
                        )
                        if ok:
                            i += 1
                            attempt = 0
                            ach += 1
                            a(
                                "achievement_unlock_log",
                                u,
                                f"CH{cycle}_{i}",
                                time(d, sec + 850),
                                round((total + 850) / 3600, 2),
                                dt,
                            )
                            if i == 6:
                                cleared = 1
                                if cycle == 1 and r.random() < 0.4:
                                    cycle = 2
                                    i = 0
                        else:
                            deaths += 1
                            if attempt > 2.5 * targets[i] and r.random() < 0.4:
                                reason = "ALT_F4_RAGE"
                                remaining = 0
                    a(
                        "play_session_telemetry",
                        u,
                        time(d, sec),
                        time(d, sec + length),
                        length,
                        fps + r.randint(-5, 5),
                        fps * 0.6,
                        reason,
                        dt,
                    )
                    total += length
            a(
                "player_progress_snapshot",
                u,
                int(not refund),
                round(total / 3600, 2),
                6 if cleared else min(6, i + 1),
                cycle,
                cleared,
                ach,
                deaths,
                dt,
            )
