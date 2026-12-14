import numpy as np
import pandas as pd

from attribution.validation import btx as B


def _obs(n=300):
    idx = pd.date_range("2018-01-01", periods=n, freq="h", tz="UTC")
    rng = np.random.default_rng(0)
    a = pd.DataFrame({"station_id": "A", "hour": idx, "benzene": rng.uniform(1, 5, n), "toluene": rng.uniform(2, 9, n)})
    b = a.assign(station_id="B")                                   # exact copy of A
    c = a.assign(station_id="C", benzene=rng.uniform(1, 5, n))
    return pd.concat([a, b, c], ignore_index=True)


def test_duplicate_streams_are_both_dropped():
    ok = B.eligible(_obs())
    assert ("A", 2018) not in ok and ("B", 2018) not in ok and ("C", 2018) in ok


def test_low_coverage_station_is_not_eligible():
    o = _obs()
    o.loc[o.station_id == "C", "toluene"] = np.where(np.arange(300) % 3 == 0, 1.0, np.nan)
    assert ("C", 2018) not in B.eligible(o)


def test_features_are_causal_and_missing_stays_missing():
    o = _obs()
    g = o[o.station_id == "C"].copy()
    g.loc[g.index[200], "benzene"] = np.nan
    f = B.station_btx(g)
    assert f["b_lb_anom"].iloc[:72].isna().all()                  # no trailing week yet
    assert np.isnan(f["b_lbt"].iloc[200])                         # never imputed as zero
    g2 = g.copy()
    g2.loc[g2.index[250:], "benzene"] *= 100                      # change the future only
    f2 = B.station_btx(g2)
    assert np.allclose(f["b_lb_anom"].iloc[100:250].dropna(), f2["b_lb_anom"].iloc[100:250].dropna())


def test_dominant_target_drops_ties_and_reports_majority():
    idx = pd.date_range("2018-01-01", periods=4, freq="h", tz="UTC")
    f = pd.DataFrame({"SFC1": [3, 1, 2, 5], "SFC2": [3, 1, 0, 5], "Dust": [4, 5, 2, 1]}, index=idx)
    y, ties, maj = B._dominant(f, ["SFC1", "SFC2"])
    assert list(y) == [1, 0, 1] and ties == 1
    assert np.isclose(maj, 2 / 3)
