from datetime import date, timedelta

import numpy as np
import pytest

from attribution.validation import generation, plumes3 as t


def season(year, every=2):
    a, b = t.span(year)
    return [str(a + timedelta(i)) for i in range(0, (b - a).days + 1, every)]


def made_up(share, seed=0):
    """Three winters of plumes that follow the site's output by `share`, and 20 unrelated plants."""
    rng, days = np.random.default_rng(seed), [d for y in (2021, 2022, 2023) for d in season(y)]
    every = [d for y in (2021, 2022, 2023) for d in season(y, 1)]
    walk = lambda: np.repeat(rng.uniform(10, 60, len(every) // 10 + 1), 10)[:len(every)]
    out = {"Jharli": dict(zip(every, walk())), **{f"P{i}": dict(zip(every, walk())) for i in range(20)}}
    g = np.array([out["Jharli"][d] for d in days])
    wind = rng.uniform(2, 7, len(days))
    return days, 1 + share * (g / g.mean() - 1) + rng.normal(0, 0.5, len(days)) - 0.05 * wind, wind, out, g


def test_a_plume_that_follows_output_passes_and_one_that_does_not_fails():
    d, c, w, out, _ = made_up(1.0)
    assert t.judge(d, c, w, "Jharli", out, 200, 200)["verdict"] == "PASS"
    d, c, w, out, _ = made_up(0.0)
    assert t.judge(d, c, w, "Jharli", out, 200, 200)["verdict"] == "FAIL"


def test_size_recovers_the_share_that_moves_with_output():
    d, c, w, _, g = made_up(0.6)
    best, low, high = t.size(d, c, w, g, 200)["share"]
    assert low < 0.6 < high and abs(best - 0.6) < 0.2


def test_real_months_flag_the_month_the_plant_was_off():
    days = season(2021, 1)
    g = np.array([0.0 if d[:7] == "2021-12" else 30.0 for d in days])
    got = t.real_months(days, np.random.default_rng(0).normal(0, 0.3, len(days)), 0.8, g)
    assert [m["month"] for m in got if m["alarm"]] == ["2021-12"]


def test_wind_month_and_winter_alone_do_not_look_like_tracking():
    d, _, w, _, _ = made_up(0)
    drift = np.array([t.winter(x) - 2021 + (x[5:7] == "01") for x in d], float)
    rng = np.random.default_rng(1)
    r = t.track(drift + rng.normal(0, .1, len(d)), drift + rng.normal(0, .1, len(d)), t.design(d, w))
    assert abs(r) < 0.2


def test_moved_output_stays_in_its_winter_and_never_on_its_own_date():
    d, _, _, _, _ = made_up(0)
    every = [x for y in (2021, 2022, 2023) for x in season(y, 1)]
    got = t.moved(d, {x: date.fromisoformat(x).toordinal() for x in every}, np.random.default_rng(0))
    own = np.array([date.fromisoformat(x).toordinal() for x in d])
    assert (abs(got - own) >= t.MIN_SHIFT).all()
    assert [t.winter(str(date.fromordinal(int(x)))) for x in got] == [t.winter(x) for x in d]


def test_smallest_cut_is_bigger_when_less_of_the_plume_moves():
    noise = np.random.default_rng(0).normal(0, 0.3, 300)
    full, half = t.smallest_cut(noise, 1.0, 10), t.smallest_cut(noise, 0.5, 10)
    assert 10 < full["80%"] < 45 and half["80%"] == pytest.approx(2 * full["80%"], abs=3)
    assert t.smallest_cut(noise, 0.0, 10)["80%"] is None


def test_report_rows_are_read_by_heading_and_a_wrong_date_is_refused():
    day = date(2026, 11, 15)
    rows = [["POWER STATION ", "MONITORED\nCAP.\n(MW)", "GENERATION  (MU)", "", "", "",
             "CAP. UNDER\nOUTAGE\n(MW)\n"],
            ["", "", "TODAY'S\nPROGRAM ", "TODAY'S\nACTUAL\n", "APRIL 1 TILL DATE", "", ""],
            ["", "", "", "", "PROG.", "ACTUAL", 46341.0],
            ["PANIPAT TPS", 710.0, 7.37, 0.0, 2334.55, 2892.26, 710.0], ["OTHER", 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]]
    assert generation.parse(rows, day) == {"PANIPAT TPS": [710.0, 0.0, 2892.26, 710.0]}
    with pytest.raises(ValueError):
        generation.parse(rows, date(2026, 11, 14))
