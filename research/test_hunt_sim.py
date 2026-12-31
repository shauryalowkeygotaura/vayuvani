import csv

import numpy as np
import pytest

from research import hunt_sim as h


def test_plume_reaches_downwind_only_and_matches_hand_value():
    # 300 m downwind, 1.5 m/s: sy = 45.36 m, sz = 40.22 m, so 1e6 / (pi sy sz u) = 116.3
    assert h.plume(300.0, 0.0, 0.0, 1.5) == pytest.approx(116.3, abs=0.2)
    assert h.plume(-300.0, 0.0, 0.0, 1.5) == 0
    assert h.plume(300.0, 150.0, 0.0, 1.5) < 1


def test_same_seed_same_readings():
    a = h.simulate("walk", "suspect", 1, 2, 7)[0]
    assert np.array_equal(a, h.simulate("walk", "suspect", 1, 2, 7)[0])
    assert not np.array_equal(a, h.simulate("walk", "suspect", 1, 2, 8)[0])


def test_strong_source_in_quiet_air_is_named_and_a_rival_is_not_blamed_on_the_suspect():
    quiet = h.World(q=2, background_sd=1, local_sd=1, place_sd=1, noise=1, gain_sd=0, vane_err=1,
                    duty=1)
    r = h.evaluate("walk", 4, 20, w=quiet, bar=h.WALK_BAR)
    assert r["suspect"] == 1 and r["none"] <= 0.1 and r["mapped"] == 0


@pytest.mark.parametrize("name", h.STRATEGIES)
def test_sensor_count_matches_the_layout(name):
    assert h.simulate(name, "none", 1, 2, 1)[0].shape == (2, 120, h.STRATEGIES[name])


def test_published_bar_keeps_false_accusations_low_on_fresh_seeds():
    r = h.evaluate("walk", 8, 100, seed=99, bar=h.WALK_BAR)
    assert r["none"] <= 0.12 and r["mapped"] <= 0.12


def _files(tmp_path, scenario):
    y, pos, felt, speed, known = h.simulate("walk", scenario, 4, 1, 5, h.World(q=2))
    log, sites = tmp_path / "log.csv", tmp_path / "sites.csv"
    with open(log, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("minute sensor x y pm25 wind_from_deg wind_ms".split())
        for i in range(y.shape[1]):
            w.writerow([i * h.DT, "A", *pos[0, i, 0], y[0, i, 0],
                        (270 - np.degrees(felt[0, i])) % 360, max(speed[0, i], 0.5)])
    with open(sites, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "x", "y"])
        w.writerows([n, *p] for n, p in zip(("suspect", "rival1", "rival2"), known[0]))
    return log, sites


def test_scoring_a_logged_weekend_uses_compass_wind_correctly(tmp_path):
    fits, ahead = h.score_files(*_files(tmp_path, "suspect"))
    assert max(fits, key=fits.get) == "suspect" and ahead > h.WALK_BAR
    fits, ahead = h.score_files(*_files(tmp_path, "mapped"))
    assert fits["rival1"] > fits["suspect"] and ahead < h.WALK_BAR


def test_scoring_refuses_a_log_with_missing_rows(tmp_path):
    log, sites = _files(tmp_path, "none")
    lines = log.read_text().splitlines()
    log.write_text("\n".join(lines[:50] + lines[51:]) + "\n")
    with pytest.raises(SystemExit):
        h.score_files(log, sites)
