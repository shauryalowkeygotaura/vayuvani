from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from attribution import http
from attribution.engine import places, smoke
from attribution.ingest import aloft, heat as src
from attribution.publish import heat
from attribution.store import LocalStore
from reporting import digest

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
SQUARE = [[77.0, 28.4], [77.4, 28.4], [77.4, 28.9], [77.0, 28.9]]


def fire(lat, lon, days_ago, **kw):
    return {"source": "VIIRS_SNPP_NRT", "latitude": lat, "longitude": lon, "confidence": "nominal", "frp": 5.0,
            "daynight": "N", "acq_time": NOW - timedelta(days=days_ago), **kw}


def snap(kinds=(), rows=()):
    return {"built": "2026-12-01", "states": {"Delhi": [SQUARE], "Haryana": [[[76.7, 28.1], [77.0, 28.1], [77.0, 29.0], [76.7, 29.0]]]},
            "about": [{"lat": 28.7, "lon": 77.2, "area": "Test Nagar", "district": None,
                       "map": [{"type": k, "name": f"{k} one"} for k in kinds]}], "detections": list(rows)}


def hot(lat=28.7, lon=77.2, days=(0.5, 3, 9, 20, 40)):
    return [fire(lat, lon, d) for d in days]


def test_a_place_needs_five_separate_days():
    assert len(places.group(hot())) == 1
    assert places.group(hot(days=(1, 1.05, 1.1, 5, 6, 7))) == []        # six detections, four days


def test_scatter_around_one_fire_is_one_place():
    two = hot() + hot(lat=28.7055, days=(1, 4, 10, 21, 41, 50))        # 610 m apart
    assert len(places.group(two)) == 2 and len(heat.build(snap(), two, NOW)["places"]) == 1


def test_only_validated_satellites_and_confident_detections_count():
    bad = [fire(28.7, 77.2, d, confidence="low") for d in range(9)] + [fire(28.7, 77.2, d, source="MODIS_NRT") for d in range(9)]
    assert heat.build(snap(), bad, NOW)["places"] == []


def test_snapshot_and_live_rows_are_joined_once():
    old = [[28.7, 77.2, (NOW - timedelta(days=d)).isoformat(), 5.0, "N"] for d in (3, 9, 20, 40)]
    p = heat.build(snap(rows=old), hot(days=(0.5, 3)), NOW)["places"]
    assert p[0]["days"] == 5 and p[0]["active"] and p[0]["state"] == "Delhi"


@pytest.mark.parametrize("lon,kinds,agency", [(77.2, (), "MCD"), (77.2, ("industrial",), "DPCC"),
                                              (77.2, ("landfill", "industrial"), "MCD"), (76.8, (), "HSPCB"), (77.6, (), None)])
def test_the_state_the_point_is_in_decides_the_agency(lon, kinds, agency):
    s = snap(kinds)
    s["about"][0]["lon"] = lon
    assert heat.build(s, hot(lon=lon), NOW)["places"][0]["agency"] == agency


def test_one_report_a_week_and_none_where_heat_is_expected(tmp_path):
    db = LocalStore(str(tmp_path / "db"))
    assert len(heat.enqueue(heat.build(snap(("industrial",)), hot(), NOW), db, NOW)) == 1
    assert heat.enqueue(heat.build(snap(), hot(), NOW), db, NOW + timedelta(days=2)) == []
    other = LocalStore(str(tmp_path / "db2"))
    assert heat.enqueue(heat.build(snap(("crematorium",)), hot(), NOW), other, NOW) == []
    assert heat.enqueue(heat.build(snap(), hot(days=(5, 9, 20, 40, 60)), NOW), other, NOW) == []     # not hot now


def test_heat_report_waits_for_a_human_unless_auto_send_is_on(tmp_path, monkeypatch):
    db = LocalStore(str(tmp_path / "db"))
    heat.enqueue(heat.build(snap(), hot(), NOW), db, NOW)
    monkeypatch.delenv("KAUN_AUTO_SEND", raising=False)
    sent = []
    out = digest.run(db, NOW, outbox=str(tmp_path / "o"), sender=lambda *a: sent.append(a),
                     contacts={"MCD": {"emails": ["a@example.org"], "verified": True}})
    assert not sent and not out["sent"]
    body = digest.compose("MCD", "MCD", db.select("complaint_queue"), "2026-12-20")[1]
    assert "28.70000, 77.20000" in body and "Possible source" not in body


def wind(speed_e=0.0, speed_n=0.0, days=20):
    h = np.arange(np.datetime64("2026-11-20T00", "h"), np.datetime64("2026-11-20T00", "h") + 24 * days)
    shape = (h.size, len(aloft.LATS), len(aloft.LONS))
    return {"hours": h, "u": np.full(shape, speed_e), "v": np.full(shape, speed_n)}


def straw(lat, lon, day):
    return {"latitude": lat, "longitude": lon, "frp": 500.0, "acq_time": datetime(2026, 11, 20, 8, tzinfo=timezone.utc) + timedelta(days=day)}


def test_smoke_arrives_only_when_the_wind_comes_from_the_fire():
    west = smoke.fire_arrays([straw(28.61, 75.6, d) for d in range(20)])      # 158 km west
    toward, away = (smoke.arriving(smoke.back_paths(wind(speed_e=e)), west).mean() for e in (5.0, -5.0))
    assert toward > 100 * max(away, 1e-9)


def test_fires_inside_the_city_are_not_transport():
    assert smoke.fire_arrays([straw(28.7, 77.2, 1)])["t"].size == 0


def test_comparison_says_more_only_after_a_real_rise():
    w = wind(speed_e=5.0)
    assert smoke.compared(w, [])["level"] == "little"
    late = [straw(28.61, 75.6, d) for d in (17, 18, 19) for _ in range(20)]
    assert smoke.compared(w, late)["level"] == "more"
    assert smoke.compared(wind(days=6), late) is None


def test_upper_wind_rejects_a_short_or_empty_grid():
    with pytest.raises(http.BadResponse):
        aloft.parse([{"hourly": {}}])
    n = len(aloft.LATS) * len(aloft.LONS)
    hole = {"hourly": {"time": ["2026-11-20T00:00"], "wind_speed_925hPa": [None], "wind_direction_925hPa": [None]}}
    with pytest.raises(http.BadResponse):
        aloft.parse([hole] * n)
    west = {"hourly": {"time": ["2026-11-20T00:00"], "wind_speed_925hPa": [4.0], "wind_direction_925hPa": [270.0]}}
    w = aloft.parse([west] * n)
    assert w["u"][0, 0, 0] == pytest.approx(4.0) and w["v"][0, 0, 0] == pytest.approx(0.0, abs=1e-9)


def test_the_place_test_finds_a_plume_and_not_noise():
    rng = np.random.default_rng(1)
    r, m = rng.normal(0, 20, 24 * 120), rng.random(24 * 120) < 0.15
    assert abs(places.rise(r, m, 0, len(r))[1]) < 3
    assert places.rise(r + 20 * m, m, 0, len(r))[1] > 4


def test_keys_in_urls_never_reach_errors(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    key = "0123456789abcdef" * 2
    with pytest.raises(http.BadResponse) as e:
        http.get(f"https://example.org/csv/{key}/x")          # the test wall blocks the call
    assert key not in str(e.value) and "KEY" in str(e.value)
