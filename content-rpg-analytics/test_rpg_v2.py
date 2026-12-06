from datetime import date, datetime, timedelta

from rpg_mock import draw, weight
from rpg_pipeline import landing


class StubRng:
    def __init__(self,*values):
        self.values=iter(values)

    def random(self):
        return next(self.values)


def test_pity_boundaries_and_guarantee():
    common=(2001,1003)
    assert draw(StubRng(.06,.75),73,0,1010,1002,common)==(2001,3,74,0)
    assert draw(StubRng(.06,.75),74,0,1010,1002,common)==(1002,5,1,1)
    assert draw(StubRng(.999),90,1,1010,1002,common)==(1010,5,1,0)
    assert draw(StubRng(.9,.2),90,0,1010,1002,common)==(1010,5,1,0)
    assert weight(1)>weight(22)>weight(42)


def test_landing_keeps_original_date_defect_and_network_replay():
    dt=date(2026,1,1)
    local=datetime(2026,1,1,7,30)
    raw=landing("login_log",[("e",100000001,local,local+timedelta(minutes=30),1800,50.,dt,0)])
    duplicate,original=raw[:2]
    assert duplicate[0]==original[0]
    assert duplicate[-1]>original[-1]
    assert original[2].date()!=dt and original[6]==original[2].date()
    assert original[3]<original[2]
    assert len(raw)==204
