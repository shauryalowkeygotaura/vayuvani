import numpy as np
import pandas as pd

from . import shutdowns as S


def _made_up(drop):
    days = pd.date_range("2018-03-01", "2020-04-20")
    r = np.random.default_rng(1)
    w = pd.DataFrame({"temp": r.normal(25, 5, len(days)), "rh": r.uniform(20, 90, len(days)),
                      "speed": r.uniform(1, 5, len(days)), "u": r.normal(size=len(days)),
                      "v": r.normal(size=len(days)), "rain": 0.0}, index=days)
    y = pd.Series(3 - 0.8 * np.log(w.speed) + r.normal(0, 0.1, len(days)), index=days)
    y[days >= "2020-03-23"] += np.log(1 - drop)
    return y, S.design(w)


def test_finds_a_planted_drop_and_not_an_absent_one():
    hit, miss = S.judge(*_made_up(0.4), S.LOCKDOWN), S.judge(*_made_up(0.0), S.LOCKDOWN)
    assert abs(hit["effect_%"] + 40) < 5 and hit["rank"] == 1
    assert abs(miss["effect_%"]) < 8 and miss["p"] > 0.025


def test_windows_match_the_rules():
    pre, post = S.windows(**S.LOCKDOWN)
    assert [str(d.date()) for d in (pre[0], pre[-1], post[0], post[-1])] == ["2020-02-17", "2020-03-15", "2020-03-23", "2020-04-12"]
    pre, post = S.windows(**S.BADARPUR)
    assert [str(d.date()) for d in (pre[0], pre[-1], post[0], post[-1])] == ["2018-09-17", "2018-10-14", "2018-10-16", "2018-10-31"]
