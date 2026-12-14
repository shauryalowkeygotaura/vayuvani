import numpy as np
import pandas as pd

from attribution.validation import stress as S


def test_wilson_matches_known_interval():
    lo, hi = S.wilson(18, 20)
    assert round(lo, 3) == 0.699 and round(hi, 3) == 0.972
    assert all(np.isnan(S.wilson(0, 0)))


def test_episodes_split_on_gaps_of_six_hours():
    i = pd.DatetimeIndex(["2018-01-20 00:00", "2018-01-20 02:00", "2018-01-20 08:00", "2018-01-25 10:00"], tz="UTC")
    assert S.n_episodes(i) == 3
    assert S.n_episodes(i[:0]) == 0


def test_counts_separate_elevated_and_not_calls():
    idx = pd.date_range("2018-01-01", periods=6, freq="h", tz="UTC")
    p = np.array([0.99, 0.97, 0.5, 0.02, 0.01, 0.96])
    y = np.array([1, 0, 1, 0, 0, 1])
    r = S.counts(idx, p, y)
    assert (r["up_calls"], r["up_right"], r["down_calls"], r["down_right"]) == (3, 2, 2, 2)
    assert r["up_recall"] == 2 / 3
