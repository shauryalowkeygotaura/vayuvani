import numpy as np
import pandas as pd

from attribution.validation import kanpur as K


def _idx(n, freq="h"):
    return pd.date_range("2024-12-13", periods=n, freq=freq, tz="Asia/Kolkata")


def test_hourly_rounds_the_one_ms_early_stamp_into_its_own_hour():
    d = pd.DataFrame({"dt_time": pd.to_datetime(["2024-12-13 08:59:59.999", "2024-12-13 09:30:00.000"]),
                      **{c: [10.0, 30.0] for c in K.INPUTS}, "HOA": [1.0, 3.0]})
    x, f = K.hourly(d)
    assert len(x) == 1 and x.index[0].hour == 9
    assert np.isclose(x.l_pm25.iloc[0], np.log10(20)) and f.columns.tolist() == ["HOA"] and f.HOA.iloc[0] == 2


def test_share_label_uses_its_own_solution():
    f = pd.DataFrame({"HOA": [1.0, 1.0, 3.0], "LVOOA": [3.0, 1.0, 1.0]}, index=_idx(3))
    assert np.allclose(K.label(f, ["HOA"], "share"), np.array([0.25, 0.5, 0.75]) / 0.5)


def test_oof_never_trains_on_the_day_or_its_neighbours():
    g = np.repeat(np.arange(8), 10)
    seen = []
    x = pd.DataFrame({"g": g})

    def spy(xtr, ytr, xte):
        seen.append(np.abs(xtr.g.to_numpy()[:, None] - xte.g.to_numpy()[None, :]).min())
        return np.zeros(len(xte))

    p = K.oof(x, np.tile([0, 1], 40), g, spy)
    assert len(seen) == 8 and min(seen) == 2 and np.isfinite(p).all()


def test_centring_cancels_units():
    x = pd.DataFrame({"a": np.log10([1.0, 2.0, 4.0])}, index=_idx(3))
    assert np.allclose(K.centred(x, False), K.centred(x + np.log10(1.88), False))


def test_bc_rule_needs_both_keys():
    row = lambda key, up, gain, a: {"key": key, "source": "biomass_burning", "label": "share", "up": up, "gain": gain,
                                    "auc": {"PM2.5 + gases + BC": a}}
    assert K.bc_verdict([row("organic", 1.5, 0.06, 0.71), row("elemental", 1.25, 0.06, 0.69)]) == (True, False)
    assert K.bc_verdict([row("organic", 1.5, 0.04, 0.9)]) == (False, False)
