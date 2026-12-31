import numpy as np

from attribution.validation import plumes as p, plumes2 as q
from attribution.validation.test_plumes import LATS, LONS, plume


def test_enough_decoys_to_reach_the_corrected_level():
    assert len(q.decoys()) >= q.MIN_DECOYS and 1 / (1 + q.MIN_DECOYS) <= q.ALPHA


def test_delhi_filter_drops_wind_from_and_to_delhi():
    d = q.SITES["Dadri"]
    assert [q.off_axis(d, w) for w in (270, 300, 90, 0, 180, 330)] == [False, False, False, True, True, True]


def test_cut_map_scores_the_same():
    pt = q.SITES["Jharli"]
    full = [("d", plume(300), LATS, LONS)]
    a = q.daily(full, pt, {"d": [5, 300]})
    assert a == q.daily(q.near(full, pt), pt, {"d": [5, 300]}) and a["d"] > 0.2


def test_judge_needs_the_corrected_level():
    rng = np.random.default_rng(3)
    v, flat = rng.normal(2, 1, 60), rng.normal(0, 0.1, 114)
    assert q.judge(v, flat, flat)["verdict"] == "PASS"
    assert q.judge(v, np.append(flat, 9), flat)["verdict"] == "FAIL"  # one better decoy is too many
    assert q.judge(v, flat[:62], flat)["verdict"] == "NOT ENOUGH DATA"
    assert q.judge(v - v.mean(), flat, flat)["verdict"] == "FAIL"


def test_days_needed_tracks_plume_strength():
    rng = np.random.default_rng(5)
    noise = [{i: x for i, x in enumerate(rng.normal(0, 1, 60))} for _ in range(30)]
    need = [q.days_needed(dict(enumerate(rng.normal(s, 1, 60))), noise, draws=400) for s in (3, 1, 0)]
    a, b, c = (r["need"]["90%"] for r in need)
    assert a < b and c is None
    assert max(r["false_alarm"] for r in need[0]["rows"]) < 0.15
