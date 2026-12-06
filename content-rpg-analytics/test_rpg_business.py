from pytest import approx

from rpg_business import pity_survival


def test_survival_accounts_for_right_censoring():
    curve = pity_survival([
        {"length":1,"events":1,"censored":1},
        {"length":2,"events":1,"censored":0},
    ])
    assert curve["completed"]==2 and curve["censored"]==1
    assert curve["curve"][0]["five_star_cdf"]==approx(1/3)
    assert curve["curve"][1]["five_star_cdf"]==1
    assert curve["restricted_mean"]==approx(5/3)
