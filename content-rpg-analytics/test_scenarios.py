from datetime import date, timedelta

import pandas as pd

from scenarios import END, week_status, weekly_activity


def test_reactivation_counts_fourteen_full_inactive_days():
    observed = date(2026, 2, 2)
    cohort = date(2026, 1, 1)
    assert week_status(observed, cohort, observed-timedelta(days=14)) == "持续活跃"
    assert week_status(observed, cohort, observed-timedelta(days=15)) == "沉默 14 天后回流"
    assert week_status(observed, cohort, None) == "首次有效活跃晚于注册"
    assert week_status(observed, observed, None) == "新客"


def test_weekly_uses_distinct_players_and_excludes_partial_week():
    started = date(2026, 3, 16)
    registrations = pd.DataFrame({"player_id":[1,2],"cohort":[started,started]})
    events = pd.DataFrame([(1,started),(1,started+timedelta(days=1)),(2,started),(1,END)],
                          columns=["player_id","biz_date"])
    weeks = weekly_activity(events, registrations)
    assert [w["monday"] for w in weeks] == [str(started)]
    assert weeks[0]["wau"] == weeks[0]["status"]["新客"] == 2
