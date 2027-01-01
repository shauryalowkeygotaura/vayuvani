import numpy as np

from attribution.validation import plumes4 as r
from attribution.validation.test_plumes import LATS, LONS, plume


def test_list_is_usable():
    rows = r.places()
    assert sum(x["source"] == "0" for x in rows) >= 10
    assert len(r.decoys(rows)) > r.MIN_DECOYS and all(r.inside(d) for d in r.decoys(rows))
    assert not any(x["kind"] == "placebo" and r.bands(x["at"], rows) is None for x in rows)


def test_close_source_is_never_judged_and_a_far_one_costs_wind_lines():
    lat = r.CITIES["Moradabad"][0]
    lon = r.CITIES["Moradabad"][1]
    assert r.bands((lat + 0.1, lon), []) is None                  # 11 km north
    assert r.bands((lat - 1.0, lon), []) == []                    # 111 km
    (line, half), = r.bands((lat + 0.3, lon), [])                 # 33 km: a north-south line
    assert round(line) in (0, 180) and half == 40
    assert [r.keeps([(line, half)], w) for w in (0, 180, 30, 90, 270)] == [False, False, False, True, True]


def test_shuffles_match_the_slow_way():
    at = (28.49, 76.36)
    maps = [(d, plume(w), LATS, LONS) for d, w in (("a", 300), ("b", 90), ("c", 200))]
    winds = {"a": [5, 300], "b": [5, 90], "c": [5, 200]}
    used = sorted(winds)
    got = r.shuffles(maps, at, winds, used)
    order = np.random.default_rng(1).permutation(used)
    slow = r.q.daily(maps, at, {d: winds[e] for d, e in zip(used, order)})
    assert abs(got[0] - np.mean(list(slow.values()))) < 1e-9


def test_judge_and_whole_list_check():
    rng = np.random.default_rng(3)
    v, flat = rng.normal(2, 1, 60), list(rng.normal(0, 0.1, 105))
    assert r.judge(v, flat, flat * 10, 30)["pass"] is True
    assert r.judge(v, flat + [9, 9], flat * 10, 30)["pass"] is False
    assert r.judge(v - v.mean(), flat, flat * 10, 30)["pass"] is False
    assert r.judge(v[:29], flat, flat, 30)["pass"] is None
    assert r.both(4.0, flat, 30)["ok"] and not r.both(0.2, flat, 30)["ok"]
    yes, no, short = {"pass": True}, {"pass": False}, {"pass": None}
    assert r.verdict(yes, no, {"ok": True}) == "FAIL" == r.verdict(yes, yes, {"ok": False})
    assert r.verdict(yes, short, {"ok": True}) == "NOT ENOUGH DAYS" and r.verdict(yes, yes, {"ok": True}) == "PASS"
