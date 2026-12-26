"""Exact fire pins: the detector, the image reader's bookkeeping, the feed and its reports."""

from datetime import datetime, timedelta, timezone

import numpy as np

from attribution import http
from attribution.engine import pins as engine
from attribution.ingest import sentinel
from attribution.publish import pins
from attribution.store import LocalStore

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
SNAP = {"states": {"Haryana": [[[76, 28], [77, 28], [77, 29], [76, 29]]]}, "about": [], "detections": []}


def image():
    b12, b11 = np.full((200, 200), 1500, "uint16"), np.full((200, 200), 2000, "uint16")
    return b12, b11, np.full((200, 200), 5, "uint8")


def fire(**k):
    return {"lat": 28.7, "lon": 76.9, "time": (NOW - timedelta(days=1)).isoformat(), "pixels": 3, "excess": 6000,
            "b12": 8000, "b11": 2000, "nir": 1500, "was": 1800, "was_gap": -400, **k}


def test_finds_a_flame_at_its_centre():
    b12, b11, scl = image()
    b12[60:62, 70:72] = 9000
    (p,) = engine.find(b12, b11, scl)
    assert (p["row"], p["col"], p["pixels"]) == (60.5, 70.5, 4) and p["peak"][0] in (60, 61)


def test_ignores_fires_under_cloud_and_haze():
    b12, b11, scl = image()
    b12[60, 70] = 9000
    scl[50:100, 50:100] = 9
    assert engine.find(b12, b11, scl) == []
    b12, b11, scl = image()
    b12[50:100, 50:100] = 4000
    b12[60, 70] = 9000
    assert engine.find(b12, b11, scl) == []


def test_metal_roof_is_not_a_fire():
    assert engine.is_fire(fire())
    assert not engine.is_fire(fire(excess=1650, b12=3600, nir=2950))
    assert not engine.is_fire(fire(was=5000)) and not engine.is_fire(fire(was_gap=300))
    assert not engine.is_fire(fire(was=None, was_gap=None))
    assert not engine.is_fire(fire(excess=3036, b12=9000, nir=5774))


def test_scan_reads_each_image_once_and_retries_a_failed_one(tmp_path, monkeypatch):
    shots = [{"id": f"S_{i}", "time": f"2026-12-0{i}T05:00:00+00:00"} for i in (1, 2)]
    calls = []

    def read(s):
        calls.append(s["id"])
        if s["id"] == "S_2" and calls.count("S_2") == 1:
            raise RuntimeError("broken image")
        return [fire()]
    monkeypatch.setattr(sentinel, "scenes", lambda a, b: shots)
    monkeypatch.setattr(sentinel, "read", read)
    monkeypatch.setattr(sentinel, "usual", lambda rows, s, known: None)
    path = str(tmp_path / "s.json")
    assert set(sentinel.scan(path, "2026-12-01", "2026-12-03")["done"]) == {"S_1"}
    assert set(sentinel.scan(path, "2026-12-01", "2026-12-03")["done"]) == {"S_1", "S_2"}
    assert calls.count("S_1") == 1


def test_same_fire_in_two_tiles_is_one_pin():
    assert len(sentinel.merge([fire(), fire(lat=28.7002, excess=5000), fire(lat=28.71)])) == 2


def test_feed_routes_to_the_right_state_and_drops_the_rest():
    state = {"done": {"x": "2026-12-19"}, "pins": [fire(), fire(lon=77.5), fire(excess=1200), fire(time="2026-01-01T05:00:00+00:00")]}
    feed = pins.build(state, SNAP, NOW, {pins.build(state, SNAP, NOW, _all())["fires"][0]["id"]: "Testpur"})
    (f,) = feed["fires"]
    assert f["agency"] == "HSPCB" and f["area"] == "Testpur" and f["area_m2"] == 1200


class _all(dict):
    def __contains__(self, k):
        return True


def test_reports_are_capped_never_repeat_and_never_send_themselves(tmp_path, monkeypatch):
    from reporting import digest
    monkeypatch.setenv("KAUN_AUTO_SEND", "1")
    state = {"done": {}, "pins": [fire(lat=28.5 + i / 50) for i in range(6)] + [fire(lat=28.2, time=(NOW - timedelta(days=9)).isoformat())]}
    feed, store = pins.build(state, SNAP, NOW, _all()), LocalStore(str(tmp_path))
    first = pins.enqueue(feed, store, NOW)
    assert len(first) == pins.PER_AGENCY and not any(digest._sendable(r, NOW) for r in first)
    assert pins.enqueue(feed, store, NOW + timedelta(hours=1)) == []
    second = pins.enqueue(feed, store, NOW + timedelta(days=2))
    assert not {r["attribution_id"] for r in first} & {r["attribution_id"] for r in second}


def test_no_new_images_keeps_the_old_pins(monkeypatch):
    def down(*a, **k):
        raise http.BadResponse("down")
    monkeypatch.setattr(sentinel, "scan", down)
    assert pins.refresh(NOW) == {"done": {}, "pins": []}
