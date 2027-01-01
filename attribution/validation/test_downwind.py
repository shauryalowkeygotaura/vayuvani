import numpy as np
import pandas as pd
import pytest
from datetime import date, timedelta

from . import downwind as d


def test_air_is_followed_back_to_the_site_and_not_to_other_places():
    days = ["2020-01-01", "2020-01-02"]
    dx = (d.CENTRE[1] - d.SITE[1]) * d.KM * np.cos(np.radians(d.CENTRE[0]))
    dy = (d.CENTRE[0] - d.SITE[0]) * d.KM
    flow = {"x": np.full((72, 3), dx / 4), "y": np.full((72, 3), dy / 4)}   # four hours from site to city
    hit = d.passes(flow, days, [d.CENTRE], [d.SITE, d.around(d.SITE, 90), d.around(d.SITE, 180)])
    assert hit[:, :, 0].tolist() == [[1, 1], [0, 0], [0, 0]]
    back = {k: -v for k, v in flow.items()}
    assert d.passes(back, days, [d.CENTRE], [d.SITE, d.around(d.SITE, 180)])[:, :, 0].tolist() == [[0, 0], [1, 1]]


def test_turning_keeps_the_distance_and_goes_clockwise():
    assert np.allclose(d.around(d.SITE, 360), d.SITE)
    north = d.around(d.SITE, 90)                  # west-south-west, turned a quarter clockwise
    assert north[0] > d.CENTRE[0] + 0.5 and abs(north[1] - d.CENTRE[1]) < 0.3


@pytest.fixture(scope="module")
def made():
    """Two years of made-up days: weather drives both output and the air; the site adds 20 when upwind."""
    rng = np.random.default_rng(0)
    days = [str(date(2020, 10, 1) + timedelta(i)) for i in range(730)]
    n = len(days)
    tab = pd.DataFrame({"speed": rng.uniform(1, 8, n), "u": rng.normal(0, 3, n), "v": rng.normal(0, 3, n),
                        "temp": rng.normal(20, 5, n), "rh": rng.normal(60, 9, n), "rain": np.zeros(n),
                        "mix": rng.normal(5, .4, n)}, index=days)
    still = rng.normal(0, 1, n)                   # unseen: cold still days raise demand AND pollution everywhere
    g = 0.3 * still + 0.2 * rng.normal(0, 1, n)
    expo = np.clip(rng.uniform(-1, 1, (n, 1)) + rng.normal(0, .2, (n, 12)), 0, 1)
    base = 50 + 15 * still[:, None] + 5 * np.arange(12) + rng.normal(0, 4, (n, 12))
    return days, tab, g, expo, base


@pytest.mark.parametrize("kind", ["city", "within"])
def test_finds_the_planted_effect_and_not_the_shared_weather(made, kind):
    days, tab, g, expo, base = made
    for size in (0, 20):
        t = d.Test(kind, base + size * expo * (1 + g[:, None]), expo, days, tab)
        xs = t.columns(g)
        low, high = t.interval(xs, 400)
        error = (high - low) / 3.92
        assert abs(t.slope(xs) - size) < 3 * error and error < 4     # 20 must be five errors from nothing


def test_slid_output_stays_in_its_year_and_never_on_its_date():
    days = [str(date(2020, 10, 1) + timedelta(i)) for i in range(730)]
    g = np.arange(730.0)
    s = d.slid(g, days, np.random.default_rng(1))
    assert sorted(s) == sorted(g) and np.all(np.abs(s - g) >= 20)
    assert all((a < 365) == (b < 365) for a, b in zip(s, g))
