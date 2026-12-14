import numpy as np
import pandas as pd

from attribution.validation import signal as G


def _f():
    idx = pd.date_range("2018-01-01", periods=4, freq="h", tz="UTC")
    return pd.DataFrame({"SFC1": [1, 2, 4, 1], "SFC2": [1, 2, 4, 1], "Dust": [2, 4, 0, 8]}, index=idx)


def test_share_label_uses_the_solution_total_not_pm():
    s = G.labels("wang", _f(), "biomass_burning", "share")
    share = np.array([0.5, 0.5, 1.0, 0.2])
    assert np.allclose(s.to_numpy(), share / np.median(share))


def test_absolute_label_is_factor_over_median():
    s = G.labels("wang", _f(), "biomass_burning", "absolute")
    a = np.array([2, 4, 8, 2])
    assert np.allclose(s.to_numpy(), a / np.median(a))


def test_missing_family_gives_none():
    assert G.labels("asap", _f(), "traffic", "absolute") is None


def test_episode_ci_counts_episodes_not_hours():
    idx = pd.date_range("2018-01-01", periods=10, freq="h", tz="UTC")
    ci, eps = G.episode_ci(idx, 10)
    assert eps == 1 and ci[0] < 0.25          # one episode is one observation
