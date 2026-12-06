from datetime import timedelta

import pandas as pd

from analysis import FEATURES, ORIGIN, partitions
from pipeline import DAYS, simulate


def test_seed_reproducible_and_defects_present():
    result = simulate(per_day=3)
    assert result == simulate(per_day=3)
    players, events = result
    assert len(players) == 3 * DAYS
    assert len({e[0] for e in events}) < len(events)
    assert any(e[1] is None for e in events)
    assert any(e[4] == "session" and e[5] > 240 for e in events)
    assert any(e[4] == "refund" and e[6] < 0 for e in events)
    assert any(e[2].date() != (e[2] + timedelta(hours=8)).date() for e in events)
    assert any(a[2] > b[2] for a, b in zip(events, events[1:]))


def test_partition_dates_and_feature_allowlist():
    frame = pd.DataFrame({"player_id": range(84),
                          "cohort": [ORIGIN + timedelta(days=n) for n in range(84)]})
    train, val, test = partitions(frame)
    assert [len(x) for x in (train, val, test)] == [28, 14, 21]
    assert train.player_id.max() + 7 < val.player_id.min()
    assert val.player_id.max() + 7 < test.player_id.min()
    assert test.player_id.max() + 7 == 83
    assert set(FEATURES) == {"minutes", "tutorial", "story", "crash", "android"}
