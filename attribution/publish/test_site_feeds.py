"""Data health, city summary, report board, share pages and forecast."""

import json
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from attribution.publish import board, feed, forecast, share, today

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
IDS = [f"s{i}" for i in range(12)]
STATIONS = {s: {"name": f"Place {s}, Delhi - DPCC", "latitude": 28.6, "longitude": 77.2} for s in IDS}


def grid(ids=IDS, days=9, end=NOW, value=100.0):
    hours = pd.date_range(end=pd.Timestamp(end), periods=24 * days, freq="h")
    return pd.DataFrame([{"station_id": s, "hour": h, "pm25": value} for s in ids for h in hours])


def rec(n=1, end=NOW, station="s1", source="biomass_burning", **kw):
    r = {"id": f"{n:016x}", "station_id": station, "station_name": STATIONS[station]["name"], "latitude": 28.6,
         "longitude": 77.2, "window_start": (end - timedelta(hours=3)).isoformat(), "window_end": end.isoformat(),
         "n_hours": 3, "peak_pm25": 300.0, "baseline_pm25": 100.0, "confidence": "medium", "top_source": source,
         "shares": {source: 1.0}, "sector": "E", "summary_en": "x", "summary_hi": "y",
         "cause": {"local": {"top": source, "share": 0.9, "candidates": []}, "regional": {"upwind_fires": 4}},
         "evidence": {"hourly": [{"hour": (end - timedelta(hours=h)).isoformat(), "pm25": 200.0, "base_pm25": 90.0}
                                 for h in (3, 2, 1)]}}
    r.update(kw)
    return r


# --- health: the 25 Dec 2026 outage, where runs passed with no data ---

def test_health_ok_delayed_down():
    assert today.health(grid(end=NOW - timedelta(hours=2)), 12, NOW)["status"] == "ok"
    assert today.health(grid(end=NOW - timedelta(hours=6)), 12, NOW)["status"] == "delayed"
    assert today.health(grid(end=NOW - timedelta(hours=26)), 12, NOW)["status"] == "down"
    assert today.health(pd.DataFrame(), 12, NOW)["status"] == "down"


def test_two_live_stragglers_do_not_hide_an_outage():
    obs = pd.concat([grid(IDS[2:], end=NOW - timedelta(hours=26)), grid(IDS[:2], end=NOW)])
    h = today.health(obs, 12, NOW)
    assert h["status"] == "down" and h["stations_fresh"] == 2


def test_summary_compares_same_stations_and_reads_calm_air():
    obs = grid()
    obs.loc[obs["hour"] > pd.Timestamp(NOW) - pd.Timedelta(hours=24), "pm25"] = 200.0
    wind = obs[["station_id", "hour"]].assign(wind_speed=0.8, pbl_height=300.0)
    c = today.summary(obs, wind, [rec()])
    assert (c["pm25"], c["pm25_usual"], c["ratio"]) == (200, 100, 2.0)
    assert c["why"] == "trapped" and c["stations_with_spike"] == 1 and c["upwind_fires"] == 4
    assert today.summary(grid(IDS[:3]), wind, []) is None   # three stations are not a city


def test_fires_nobody_counted_are_not_zero_fires():
    obs = grid()
    wind = obs[["station_id", "hour"]].assign(wind_speed=0.8, pbl_height=300.0)
    assert today.summary(obs, wind, [])["upwind_fires"] is None                       # no spike, so no count was made
    r = rec()
    r["cause"]["regional"]["upwind_fires"] = 0
    assert today.summary(obs, wind, [r])["upwind_fires"] == 0
    r["cause"]["regional"]["upwind_fires"] = None
    assert today.summary(obs, wind, [r])["upwind_fires"] is None


# --- board ---

def test_board_takes_only_routable_medium_or_high():
    recs = [rec(1), rec(2, confidence="low", station="s2"), rec(3, station="s3", source="secondary"),
            rec(4, station="s4", synthetic=True)]
    b = board.build(recs, [], grid(), NOW)
    assert [c["id"] for c in b["cards"]] == [f"{1:016x}"]
    assert b["cards"][0]["agency"] == "MCD"


def test_other_states_do_not_go_to_delhi_agencies():
    for name, agency in (("Sector 30, Faridabad - HSPCB", "HSPCB"), ("Sector - 62, Noida, UP - IMD", "UPPCB"),
                         ("Loni, Ghaziabad - UPPCB", "UPPCB"), ("Dwarka, Delhi - DPCC", "MCD"), ("ITO, Delhi - CPCB", "MCD")):
        assert board.build([rec(station_name=name)], [], grid(), NOW)["cards"][0]["agency"] == agency, name


def test_status_repeated_quiet_open():
    def status(recs, obs):
        return {c["id"]: c["status"] for c in board.build(recs, [], obs, NOW)["cards"]}
    old = NOW - timedelta(days=8)
    assert set(status([rec(1), rec(2, NOW - timedelta(days=2))], grid()).values()) == {"repeated"}
    assert set(status([rec(1, old)], grid()).values()) == {"quiet"}
    # The station died after the spike: silence is not clean air.
    assert set(status([rec(1, old)], grid(end=old)).values()) == {"open"}


def test_unmeasured_week_is_not_reported_as_zero():
    assert board.build([rec()], [], grid(days=16), NOW)["agencies"][0]["previous_week"] == 0
    assert board.build([rec()], [], grid(days=5), NOW)["agencies"][0]["previous_week"] is None


def test_citizen_card_leaks_nothing():
    row = {"attribution_id": "a" * 16, "kind": "citizen", "top_source": "biomass_burning", "confidence": "high",
           "latitude": 28.61234, "longitude": 77.20987, "window_start": NOW.isoformat(),
           "summary": "3 caller reports near SECRET LANE", "evidence_md": "\"my neighbour RAVI burns waste\""}
    out = json.dumps(board.build([], [row], grid(), NOW))
    assert "SECRET" not in out and "RAVI" not in out and "28.6123" not in out and "28.61" in out


def test_overlapping_windows_count_once():
    longer = rec(2, n_hours=6, window_start=(NOW - timedelta(hours=6)).isoformat())
    apart = rec(3, NOW - timedelta(days=1))
    assert {r["id"] for r in feed.distinct([rec(1), longer, apart])} == {f"{2:016x}", f"{3:016x}"}


# --- share pages ---

def test_share_pages_escape_and_whitelist_ids(tmp_path):
    cards = board.build([rec(1, station_name='<script>alert("x")</script>')], [], grid(), NOW)["cards"]
    assert share.write([*cards, {**cards[0], "id": "../../evil"}], root=str(tmp_path)) == 1
    page = (tmp_path / "r" / f"{1:016x}.html").read_text(encoding="utf-8")
    assert "<script>" not in page and "og:image" in page
    # docs/KAUN.md deployment gate: no card may say a source is the main one or caused a spike.
    assert "unverified guess" in page and "Likely" not in page
    assert (tmp_path / "r" / f"{1:016x}.png").read_bytes()[:4] == b"\x89PNG"
    assert len(list((tmp_path / "r").iterdir())) == 2


@pytest.mark.parametrize("change", [{"evidence": {"hourly": []}}, {"baseline_pm25": None}, {"baseline_pm25": 0.0}])
def test_share_handles_thin_cards(tmp_path, change):
    assert share.write(board.build([rec(**change)], [], grid(), NOW)["cards"], root=str(tmp_path)) == 1


# --- forecast ---

def model(value=50.0, ids=IDS):
    hours = pd.date_range(pd.Timestamp(NOW).floor("D") - pd.Timedelta(days=10), periods=24 * 14, freq="h")
    return [{"station_id": s, "hour": h, "model": value} for s in ids for h in hours]


def test_forecast_corrects_model_bias():
    f = forecast.build(STATIONS, model(), grid(days=12), NOW)   # model reads half of what is measured
    assert f["last_measured_day"] == "2026-12-19"
    assert [(d["lead"], d["pm25"]) for d in f["city"]] == [(1, 100), (2, 100), (3, 100)]
    s = f["stations"][0]
    assert s["modelled_now"] == 100 and s["days"][0]["low"] < 100 < s["days"][0]["high"]


def test_forecast_stops_when_measurements_are_too_old():
    f = forecast.build(STATIONS, model(), grid(days=5, end=NOW - timedelta(days=6)), NOW)
    assert f["city"] == []                               # beyond the scored leads
    assert f["stations"][0]["modelled_now"] == 100       # the labelled stand-in still works


def test_forecast_never_sees_the_day_it_predicts():
    meas, mod = forecast.daily(grid(days=12), pd.DataFrame(model()))
    last, target = pd.Timestamp("2026-12-16"), pd.Timestamp("2026-12-18")
    before = forecast.predict(meas, mod, last, target)
    meas.loc[meas.index > last] = 9999.0
    pd.testing.assert_series_equal(before, forecast.predict(meas, mod, last, target))


def test_forecast_log_is_scored_once_measured():
    log = [{"made": "2026-12-18", "target": "2026-12-19", "station": "s1", "pm25": 120.0, "last": 150.0}]
    f = forecast.build(STATIONS, model(), grid(days=12), NOW, log=log)
    assert f["live_score"] == {"n": 1, "mean_error": 20.0, "same_as_last_day_error": 50.0}
    n = len(log)
    forecast.build(STATIONS, model(), grid(days=12), NOW, log=log)
    assert len(log) == n                                 # an hourly rerun must not add duplicates
