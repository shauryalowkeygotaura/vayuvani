"""Tests for the HTTP helper, checkpoint, store, and the hourly runner wiring."""

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from attribution import http, run, synthetic
from attribution.checkpoint import Checkpoint
from attribution.store import LocalStore, clean_rows


class FakeResp:
    def __init__(self, code, text=""):
        self.status_code, self.text = code, text

    def json(self):
        import json
        return json.loads(self.text)


class FakeSession:
    def __init__(self, *resps):
        self.resps = list(resps)
        self.calls = 0

    def get(self, *a, **k):
        self.calls += 1
        return self.resps.pop(0)


def test_http_status_mapping(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    with pytest.raises(http.AuthError):
        http.get("u", session=FakeSession(FakeResp(401)))
    with pytest.raises(http.RateLimited):
        http.get("u", session=FakeSession(FakeResp(429)))
    with pytest.raises(http.RateLimited):
        http.get("u", session=FakeSession(FakeResp(451)))
    with pytest.raises(http.BadResponse):
        http.get("u", session=FakeSession(FakeResp(404, "nope")))
    s = FakeSession(FakeResp(503), FakeResp(200, '{"ok": 1}'))
    assert http.get_json("u", session=s) == {"ok": 1} and s.calls == 2
    with pytest.raises(http.BadResponse):
        http.get_json("u", session=FakeSession(FakeResp(200, "<html>")))
    with pytest.raises(http.BadResponse):
        http.get_json("u", session=FakeSession(FakeResp(200, "  ")))


def test_checkpoint_roundtrip_and_corruption(tmp_path):
    p = tmp_path / "c.json"
    c = Checkpoint(str(p))
    t = datetime(2026, 11, 1, 5, tzinfo=timezone.utc)
    c.set("ingest", t)
    assert Checkpoint(str(p)).get("ingest") == t
    p.write_text("{broken")
    assert Checkpoint(str(p)).get("ingest") is None


def test_local_store_idempotent_upsert_and_whitelist(tmp_path):
    s = LocalStore(str(tmp_path))
    h = datetime(2026, 11, 1, tzinfo=timezone.utc)
    s.upsert("hourly_obs", [{"station_id": "a", "hour": h, "pm25": 10.0}])
    s.upsert("hourly_obs", [{"station_id": "a", "hour": h, "pm25": 12.0}])
    rows = s.select("hourly_obs")
    assert len(rows) == 1 and rows[0]["pm25"] == 12.0
    assert s.select("hourly_obs", {"hour": f"gte.{(h + timedelta(hours=1)).isoformat()}"}) == []
    with pytest.raises(ValueError):
        s.upsert("users; drop table x", [{"a": 1}])


def test_clean_rows_strips_nan_recursively():
    out = clean_rows([{"a": float("nan"), "ev": {"x": [float("nan"), 1.0]}}])
    assert out == [{"a": None, "ev": {"x": [None, 1.0]}}]


def test_merge_sources_prefers_openaq():
    h = datetime(2026, 11, 1, tzinfo=timezone.utc)
    oa = [{"station_id": "a", "hour": h, "pm25": 100.0, "so2": None, "source": "openaq"}]
    cp = [{"station_id": "a", "hour": h, "pm25": 999.0, "so2": 8.0, "source": "cpcb"},
          {"station_id": "b", "hour": h, "pm25": 50.0, "source": "cpcb"}]
    m = {r["station_id"]: r for r in run.merge_sources(oa, cp)}
    assert m["a"]["pm25"] == 100.0 and m["a"]["so2"] == 8.0 and m["a"]["source"] == "openaq+cpcb"
    assert m["b"]["pm25"] == 50.0


def test_hourly_end_to_end_offline(tmp_path, monkeypatch):
    """Runner wiring: ingest (stubbed) -> attribute -> queue -> publish, checkpoints advance."""
    monkeypatch.setenv("KAUN_STORE", "local")
    monkeypatch.setattr("attribution.store.STATE_DIR", str(tmp_path))
    monkeypatch.setattr("attribution.checkpoint.STATE_DIR", str(tmp_path))
    monkeypatch.setattr("reporting.evidence.STATE_DIR", str(tmp_path))

    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    obs, wind = synthetic.generate(end=now)

    def fake_ingest(store, ckpt, since, until, archive=False):
        store.upsert("kaun_stations", [{"id": k, **v, "active": True} for k, v in synthetic.STATIONS.items()])
        store.upsert("hourly_obs", obs.to_dict("records"))
        store.upsert("wind_obs", wind.to_dict("records"))
        return {"obs": len(obs)}

    monkeypatch.setattr(run, "ingest", fake_ingest)
    monkeypatch.setattr(run, "DEFAULT_LOOKBACK_HOURS", 72)  # synthetic spikes are 1-2 days back; keep them in the window at any hour
    monkeypatch.setattr("attribution.ingest.landuse.refresh", lambda store, stations, **k: 0)  # no network in tests
    monkeypatch.setattr("attribution.ingest.archive.fetch", lambda *a, **k: ([], [], {"found": 0, "missing": 0, "failed": 0}))
    hours = [now + timedelta(hours=h) for h in range(-24 * 14, 72)]
    monkeypatch.setattr("attribution.ingest.cams.fetch", lambda stations, **k: [
        {"station_id": s["id"], "hour": h, "model": 60.0} for s in stations for h in hours])
    # Fires upwind on a steady west wind, and one place inside the city that burned on six days.
    from attribution.ingest import aloft
    def steady(past_days):
        h = np.arange(np.datetime64(now.replace(tzinfo=None), "h") - 24 * past_days, np.datetime64(now.replace(tzinfo=None), "h"))
        shape = (h.size, len(aloft.LATS), len(aloft.LONS))
        return {"hours": h, "u": np.full(shape, 5.0), "v": np.zeros(shape)}
    monkeypatch.setattr("attribution.ingest.aloft.fetch", steady)
    monkeypatch.setattr("attribution.ingest.heat.snapshot", lambda: {
        "built": "2020-01-01", "states": {"Delhi": [[[76.9, 28.4], [77.4, 28.4], [77.4, 28.9], [76.9, 28.9]]]},
        "about": [], "detections": []})
    seen = {"source": "VIIRS_SNPP_NRT", "confidence": "nominal", "frp": 9.0, "daynight": "N", "bearing_from_delhi": 0.0}
    LocalStore(str(tmp_path / "db")).upsert("fire_points", [
        {**seen, "latitude": 28.7, "longitude": 77.2, "dist_km": 9.0, "acq_time": (now - timedelta(days=d, hours=1)).isoformat()}
        for d in (0, 2, 4, 6, 8, 10)])
    fire = {"lat": 28.7005, "lon": 77.2003, "time": (now - timedelta(hours=5)).isoformat(), "pixels": 3, "excess": 5000, "b12": 7000, "b11": 2000, "nir": 1500, "was": 1800, "was_gap": -400}
    monkeypatch.setattr("attribution.ingest.sentinel.scan", lambda *a, **k: {"done": {"x": fire["time"]}, "pins": [fire]})
    monkeypatch.setattr("attribution.ingest.heat._area", lambda p: {"area": "Testpur"})
    monkeypatch.setattr("attribution.ingest.stacks.refresh", lambda path, at: {"boards": ["DPCC"], "units": {"DPCC-1": {
        "board": "DPCC", "name": "Test Works", "address": "Bawana", "last": now.isoformat(),
        "readings": {"0|PM": [[(now - timedelta(hours=h)).isoformat(), 90.0 + h, 50.0] for h in (5, 4, 3, 2)]}}}})
    args = type("A", (), {"skip_preflight": True})()
    assert run.hourly(args) == 0
    heat_rows = [r for r in LocalStore(str(tmp_path / "db")).select("complaint_queue") if r["kind"] == "heat"]
    assert len(heat_rows) == 1 and "MCD" in heat_rows[0]["agencies"] and heat_rows[0]["status"] == "pending"

    import json
    feed = json.loads((tmp_path / "public" / "data" / "latest.json").read_text())
    assert feed["attributions"], "expected recent attributions in the feed"
    assert all(a["confidence"] in ("low", "medium", "high") for a in feed["attributions"])
    now_feed = json.loads((tmp_path / "public" / "data" / "now.json").read_text())
    assert now_feed["stations"] and all(s["aqi"] for s in now_feed["stations"])
    data = {n: json.loads((tmp_path / "public" / "data" / f"{n}.json").read_text(encoding="utf-8"))
            for n in ("today", "forecast", "reports", "heat", "pins", "stacks")}
    assert [f["name"] for f in data["stacks"]["over"]] == ["Test Works"]
    assert data["pins"]["fires"][0]["area"] == "Testpur" and len(data["heat"]["places"][0]["exact"]) == 1
    assert [p["days"] for p in data["heat"]["places"]] == [6] and data["today"]["farm_smoke"]["level"] == "little"
    assert data["today"]["health"]["status"] == "ok" and data["forecast"]["stations"]
    assert data["reports"]["cards"]
    assert all((tmp_path / "public" / "r" / f"{c['id']}.html").exists() for c in data["reports"]["cards"])
    ck = Checkpoint(str(tmp_path / "checkpoint.json"))
    assert ck.get("ingest") == now and ck.get("publish") == now
    q = LocalStore(str(tmp_path / "db")).select("complaint_queue")
    assert q and all(r["status"] == "pending" for r in q)


def test_hourly_rate_limit_keeps_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setenv("KAUN_STORE", "local")
    monkeypatch.setattr("attribution.store.STATE_DIR", str(tmp_path))
    monkeypatch.setattr("attribution.checkpoint.STATE_DIR", str(tmp_path))

    def boom(*a, **k):
        raise http.RateLimited("429")

    monkeypatch.setattr(run, "ingest", boom)
    args = type("A", (), {"skip_preflight": True})()
    assert run.hourly(args) == run.EXIT_RATE
    assert Checkpoint(str(tmp_path / "checkpoint.json")).get("ingest") is None


def _offline_preflight(monkeypatch):
    """FIRMS/OpenAQ probes stubbed out so only the Supabase branch is exercised."""
    from attribution import preflight
    monkeypatch.setattr(preflight.http, "get_json", lambda *a, **k: {})
    return preflight


def test_preflight_skips_supabase_with_local_store(monkeypatch):
    preflight = _offline_preflight(monkeypatch)
    monkeypatch.setenv("KAUN_STORE", "local")
    monkeypatch.setenv("SUPABASE_URL", "https://nonexistent-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_KEY", "x")

    def no_network(*a, **k):
        raise AssertionError("Supabase must not be probed when KAUN_STORE=local")

    monkeypatch.setattr(preflight, "SupabaseStore", no_network)
    assert preflight.check(require_firms=False) == []


def test_preflight_reports_unresolvable_supabase(monkeypatch):
    import requests
    preflight = _offline_preflight(monkeypatch)
    monkeypatch.delenv("KAUN_STORE", raising=False)
    monkeypatch.setenv("SUPABASE_URL", "https://nonexistent-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_KEY", "x")

    class DeadStore:
        def select(self, *a, **k):
            raise requests.exceptions.ConnectionError("Failed to resolve host")

    monkeypatch.setattr(preflight, "SupabaseStore", DeadStore)
    problems = preflight.check(require_firms=False)
    assert len(problems) == 1 and "unreachable" in problems[0]


def test_http_sends_identifying_user_agent(monkeypatch):
    seen = {}

    class Resp:
        status_code = 200
        text = "{}"

        def json(self):
            return {}

    def fake_get(url, params=None, headers=None, timeout=None):
        seen.update(headers or {})
        return Resp()

    monkeypatch.setattr(http.requests, "get", fake_get)
    http.get("https://example.org", headers={"X-API-Key": "k"}, retries=1)
    assert seen["User-Agent"].startswith("VayuVani-Kaun/")
    assert seen["X-API-Key"] == "k"


def test_supabase_select_pages_in_key_order(monkeypatch):
    """Offset pagination without ORDER BY drops and repeats rows (seen live: 15% of wind_obs)."""
    from attribution.store import SupabaseStore
    seen = []

    class R:
        status_code = 200
        text = "[]"

        def json(self):
            return []

    def fake_request(method, url, params=None, timeout=None, **kw):
        seen.append(dict(params))
        return R()

    s = SupabaseStore(url="https://x.supabase.co", key="k")
    monkeypatch.setattr(s.session, "request", fake_request)
    s.select("wind_obs", {"hour": "gte.2026-11-01T00:00:00+00:00"})
    assert seen[0]["order"] == "station_id,hour"
    s.select("attributions", order="window_start.desc")
    assert seen[1]["order"] == "window_start.desc"


def test_regions_whitelist(monkeypatch):
    from attribution import regions
    monkeypatch.setenv("KAUN_REGION", "mumbai")
    r = regions.current()
    assert r["id"] == "mumbai" and regions.inside(r, 19.07, 72.88) and not regions.inside(r, 28.6, 77.2)
    monkeypatch.setenv("KAUN_REGION", "../etc")
    with pytest.raises(ValueError):
        regions.current()


def test_supabase_upsert_sends_uniform_keys_per_request():
    """PostgREST bulk insert rejects mixed key sets (PGRST102)."""
    import json as _json
    from attribution.store import SupabaseStore

    posts = []

    class Resp:
        status_code = 201
        text = ""

    class FakeSession:
        def request(self, method, url, params=None, headers=None, data=None, timeout=None):
            assert method == "POST"
            posts.append(_json.loads(data))
            return Resp()

    s = SupabaseStore(url="https://x.supabase.co", key="k")
    s.session = FakeSession()
    rows = [{"station_id": "a", "hour": "2026-11-07T05:00:00+00:00", "pm25": 1.0},
            {"station_id": "b", "hour": "2026-11-07T05:00:00+00:00", "pm25": 2.0, "no": 3.0},
            {"station_id": "c", "hour": "2026-11-07T05:00:00+00:00", "pm25": 4.0}]
    assert s.upsert("hourly_obs", rows) == 3
    for batch in posts:
        assert len({frozenset(r) for r in batch}) == 1
    assert sorted(r["station_id"] for b in posts for r in b) == ["a", "b", "c"]


def _ingest_env(monkeypatch, oa_rows, cpcb_fetch, stations=()):
    from attribution.ingest import cpcb, firms, openaq, wind
    monkeypatch.setattr(openaq, "fetch_locations", lambda: [dict(s) for s in stations])
    monkeypatch.setattr(openaq, "fetch_hourly", lambda *a: (oa_rows, []))
    monkeypatch.setattr(cpcb, "fetch", cpcb_fetch)
    monkeypatch.setattr(wind, "fetch", lambda *a, **k: [])
    monkeypatch.setattr(firms, "fetch", lambda *a, **k: [])


U = datetime(2026, 12, 26, 6, tzinfo=timezone.utc)


def test_optional_cpcb_source_cannot_kill_the_run(tmp_path, monkeypatch):
    def dead():
        raise http.AuthError("403 from data.gov.in")
    h = U - timedelta(hours=2)
    _ingest_env(monkeypatch, [{"station_id": "a", "hour": h, "pm25": 90.0}], dead)
    store = LocalStore(str(tmp_path / "db"))
    got = run.ingest(store, Checkpoint(str(tmp_path / "c.json")), U - timedelta(hours=6), U)
    assert got["obs"] == 1


def test_cpcb_units_never_checked_are_not_stored(tmp_path, monkeypatch):
    # OpenAQ is down, so nothing can show whether pollutant_avg is ug/m3 or a sub-index.
    h = U - timedelta(hours=2)
    rows = [{"station_id": "a", "hour": h, "pm25": 310.0, "source": "cpcb"}]
    st = [{"id": "a", "name": "A", "latitude": 28.6, "longitude": 77.2}]
    store, ck = LocalStore(str(tmp_path / "db")), Checkpoint(str(tmp_path / "c.json"))
    _ingest_env(monkeypatch, [], lambda: (rows, st))
    assert run.ingest(store, ck, U - timedelta(hours=6), U)["obs"] == 0
    # Checked good once, the fallback works through a later outage.
    _ingest_env(monkeypatch, [{"station_id": "a", "hour": h, "pm25": 300.0}], lambda: (rows, st))
    run.ingest(store, ck, U - timedelta(hours=6), U)
    _ingest_env(monkeypatch, [], lambda: (rows, st))
    assert run.ingest(store, ck, U - timedelta(hours=6), U)["obs"] == 1
    # Checked bad, it stays out.
    _ingest_env(monkeypatch, [{"station_id": "a", "hour": h, "pm25": 130.0}], lambda: (rows, st))
    run.ingest(store, ck, U - timedelta(hours=6), U)
    _ingest_env(monkeypatch, [], lambda: (rows, st))
    assert run.ingest(store, ck, U - timedelta(hours=6), U)["obs"] == 0


def test_hours_delivered_after_an_outage_are_fetched(tmp_path, monkeypatch):
    # The feed stopped 20 h ago; runs carried on, so the window is only 4 h. Now the station is back.
    from attribution.ingest import openaq
    real, asked = openaq.fetch_hourly, []
    _ingest_env(monkeypatch, [{"station_id": "a", "hour": U - timedelta(hours=20), "pm25": 90.0}],
                lambda: ([], []))
    store, ck = LocalStore(str(tmp_path / "db")), Checkpoint(str(tmp_path / "c.json"))
    run.ingest(store, ck, U - timedelta(hours=24), U - timedelta(hours=16))

    def sensor(sid, since, until):
        asked.append(since)
        return {"results": [{"value": 80, "period": {"datetimeFrom": {"utc": (U - timedelta(hours=i, minutes=30)).isoformat()}}}
                            for i in range(1, 30) if U - timedelta(hours=i, minutes=30) >= since]}
    st = {"id": "a", "name": "A", "latitude": 28.6, "longitude": 77.2, "last": U,
          "sensors": {"pm25": [{"id": 1, "units": "µg/m³"}]}}
    _ingest_env(monkeypatch, [], lambda: ([], []), [st])
    monkeypatch.setattr(openaq, "fetch_hourly", real)
    monkeypatch.setattr(openaq, "_fetch_sensor", sensor)
    monkeypatch.setattr(openaq.time, "sleep", lambda s: None)
    got = run.ingest(store, ck, U - timedelta(hours=4), U)
    assert asked == [U - timedelta(hours=20)] and got["obs"] >= 19


def test_fire_satellites_down_does_not_stop_the_run_or_read_as_no_fires(tmp_path, monkeypatch):
    from attribution.ingest import firms
    row = [{"station_id": "a", "hour": U - timedelta(hours=2), "pm25": 90.0}]
    store, ck = LocalStore(str(tmp_path / "db")), Checkpoint(str(tmp_path / "c.json"))
    _ingest_env(monkeypatch, row, lambda: ([], []))
    assert run.ingest(store, ck, U - timedelta(hours=6), U)["fires_known"] is True

    def down(*a, **k):
        raise http.BadResponse("503")
    monkeypatch.setattr(firms, "fetch", down)
    soon = run.ingest(store, ck, U - timedelta(hours=6), U + timedelta(hours=3))
    assert soon["fires"] is None and soon["fires_known"] is True             # stored fires still cover the last passes
    assert run.ingest(store, ck, U - timedelta(hours=6), U + timedelta(hours=30))["fires_known"] is False
    with pytest.raises(http.BadResponse):                                    # a backfill must not store a gap as fire-free
        run.ingest(store, ck, U - timedelta(hours=6), U, archive=True)


def test_unknown_fires_reach_the_record_and_the_smoke_line_as_unknown(tmp_path, monkeypatch):
    obs, wind = synthetic.generate()
    from attribution.engine import attribute as engine
    recs = engine.run(obs, wind, [], synthetic.STATIONS, fires_known=False)
    assert recs and all(r["cause"]["regional"]["upwind_fires"] is None for r in recs)
    assert run._farm_smoke(None, U, fires_known=False) is None


def test_late_hours_are_attributed_and_survive_a_failed_run(tmp_path, monkeypatch):
    # Round 1 fetched an outage's hours when a station came back, but only the last hours were searched for spikes.
    from attribution.ingest import wind
    st = {"id": "a", "name": "A", "latitude": 28.6, "longitude": 77.2, "last": U}
    store, ck = LocalStore(str(tmp_path / "db")), Checkpoint(str(tmp_path / "c.json"))
    old, new = U - timedelta(hours=40), U - timedelta(hours=2)
    _ingest_env(monkeypatch, [{"station_id": "a", "hour": old, "pm25": 90.0}], lambda: ([], []), [dict(st, last=old)])
    assert run.ingest(store, ck, old - timedelta(hours=4), old + timedelta(hours=1))["late_from"] is None
    back = [{"station_id": "a", "hour": old + timedelta(hours=h), "pm25": 90.0} for h in range(39)]
    _ingest_env(monkeypatch, back, lambda: ([], []), [st])

    def limited(*a, **k):
        raise http.RateLimited("429")
    monkeypatch.setattr(wind, "fetch", limited)
    with pytest.raises(http.RateLimited):
        run.ingest(store, ck, U - timedelta(hours=4), U)
    monkeypatch.setattr(wind, "fetch", lambda *a, **k: [])
    assert run.ingest(store, ck, U - timedelta(hours=4), U)["late_from"] == (old + timedelta(hours=1)).isoformat()
    assert run.ingest(store, ck, U - timedelta(hours=4), U)["late_from"] is None      # delivered once, searched once


def test_hourly_searches_the_late_hours(tmp_path, monkeypatch):
    late = (datetime.now(timezone.utc) - timedelta(hours=40)).isoformat()
    monkeypatch.setenv("KAUN_STORE", "local")
    monkeypatch.setattr("attribution.store.STATE_DIR", str(tmp_path))
    monkeypatch.setattr("attribution.checkpoint.STATE_DIR", str(tmp_path))
    monkeypatch.setattr("attribution.ingest.landuse.refresh", lambda *a, **k: 0)
    monkeypatch.setattr(run, "ingest", lambda *a, **k: {"late_from": late})
    monkeypatch.setattr(run, "_heal", lambda *a: None)
    monkeypatch.setattr(run, "publish", lambda *a, **k: [])
    seen = []
    monkeypatch.setattr(run, "attribute", lambda store, now, since, *a, **k: seen.append(since) or [])
    assert run.hourly(type("A", (), {"skip_preflight": True})()) == 0
    assert seen == [datetime.fromisoformat(late)]
