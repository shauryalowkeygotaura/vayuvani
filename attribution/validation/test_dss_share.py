import numpy as np
import pandas as pd

from attribution.validation import dss_figure, dss_share as d


def _days(signal: float) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    i = pd.date_range("2021-10-02", periods=140)
    speed, blh = rng.gamma(4, 1, 140), rng.gamma(4, 100, 140)
    dss = 40 - 2 * speed + rng.normal(0, 4, 140)
    inc = -.05 * speed + signal * (dss + 2 * speed) + rng.normal(0, .1, 140)
    return pd.DataFrame({"dss": dss, "inc": inc, "speed": speed, "blh": blh, "winter": (i >= d.WINTER) * 1.0}, index=i)


def test_shared_wind_alone_is_not_a_link_but_a_real_one_is_found():
    null, real = _days(0), _days(.03)
    assert null.dss.corr(null.inc, method="spearman") > .2      # wind drives both
    assert abs(d.partial(null)) < .2
    assert d.partial(real) > .5


def test_upwind_is_the_side_the_wind_comes_from_and_outside_delhi():
    day = pd.Timestamp("2021-10-05")
    pos = pd.DataFrame({"km": [2.0] * 5 + [25, 25, 25], "deg": [0.0] * 5 + [315, 135, 315],
                        "noida": [False] * 6 + [True, False], "delhi": [True] * 5 + [False, False, True]},
                       index=list("abcdeNSD"))
    pm = pd.DataFrame([[100.0] * 5 + [60, 120, 500]], index=[day], columns=pos.index)
    hours = pd.date_range(day, periods=24, freq="h").strftime("%Y-%m-%dT%H:%M")
    w = d.weather(pd.DataFrame({"time": hours, "wind_speed_100m": 4.0, "wind_direction_100m": [310, 320] * 12,
                                "boundary_layer_height": 300.0}))
    r = d.table(pm, w, pos, pd.Series({day: 35.0})).loc[day]
    assert (r.up, r.noida, round(r.inc, 2)) == (60, 120, .4)


def test_slide_wraps_inside_each_panel():
    s = pd.Series(range(6), index=pd.date_range("2021-11-28", periods=6))
    assert list(d.slide(s, 1)) == [2, 0, 1, 5, 3, 4]


def test_figure_vertices_come_back_and_a_wrong_grid_does_not_fit():
    true = np.random.default_rng(2).uniform(20, 45, 60)
    x = np.arange(200, 986.0)
    y = np.interp((x - 200) / 785 * 59, range(60), true)
    v, err = dss_figure.daily(x, y, 200, 985, 59)
    assert np.allclose(v, true, atol=.01) and err < .01
    assert dss_figure.daily(x, y, 200, 985, 58)[1] > .5
