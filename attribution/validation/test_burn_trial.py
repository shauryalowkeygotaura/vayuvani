import numpy as np
import pytest

from attribution.validation import burn_trial as b


@pytest.mark.parametrize("design,group", [("paired", 2), ("stepped", 4)])
def test_order_is_repeatable_and_balanced_in_every_group(design, group):
    rate = np.arange(24)[::-1]
    a, again = (b.order(rate, design, np.random.default_rng(7)) for _ in range(2))
    assert (a == again).all()
    want = [0, b.STEPS] if design == "paired" else [0, 1, 2, 3]
    for i in range(0, 24, group):
        assert sorted(a[i:i + group]) == want


def test_stepped_reports_everyone_and_leftover_places_keep_the_same_odds():
    at = b.order(np.arange(23), "stepped", np.random.default_rng(1), 4000)
    assert at.max() < b.STEPS
    assert np.allclose([(at == k).mean(0) for k in range(4)], .25, atol=.04)
    assert np.allclose((b.order(np.arange(23), "paired", np.random.default_rng(1), 4000) == 0).mean(0), .5, atol=.05)


def test_choosing_places_ignores_everything_from_the_start_date_on():
    rng = np.random.default_rng(2)
    day = np.tile(np.arange(0, 1000, 20), 2)
    xy = np.r_[np.zeros((50, 2)), np.full((50, 2), 10.)] + rng.normal(0, .05, (100, 2))
    full = b.choose(day, xy, 800, "usual")
    cut = b.choose(day[day < 800], xy[day < 800], 800, "usual")
    assert len(full) == len(cut) == 2
    assert all(np.allclose(p, q) for (p, _), (q, _) in zip(full, cut))


def test_places_never_share_a_detection():
    day = np.tile(np.arange(0, 730, 30), 2)
    xy = np.r_[np.zeros((25, 2)), np.tile([1.2, 0.], (25, 1))]
    assert len(b.choose(day, xy, 730, "looser")) == 1


@pytest.mark.parametrize("design", b.DESIGNS)
@pytest.mark.parametrize("shape", ["even", "all-or-nothing"])
def test_finds_a_stop_in_steady_places_and_rarely_finds_nothing(design, shape):
    rng = np.random.default_rng(3)
    hit = {0: 0, .9: 0}
    for d in hit:
        for _ in range(150):
            rate = rng.uniform(.1, .4, 40)
            burn = rng.random((40, 182)) < rate[:, None]
            hit[d] += b.trial(burn, rng.binomial(365, rate).astype(float), 26, design, d, shape, rng) <= .05
    assert hit[0] <= 16 and hit[.9] >= 140


def test_no_start_date_has_an_outcome_window_inside_the_data_gap():
    lo, hi = ((g - b.FIRST).days for g in b.GAP)
    s = b.starts(1850, 182)
    assert s and all(t + 182 <= lo or t >= hi for t in s) and max(s) + 182 <= 1851
