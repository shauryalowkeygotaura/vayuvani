"""Archive parsing, gap healing, and skipping dead stations."""

from datetime import date, datetime, timedelta, timezone

import pandas as pd

from attribution import heal
from attribution.checkpoint import Checkpoint
from attribution.ingest import archive, openaq

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
HEAD = "location_id,sensors_id,location,datetime,lat,lon,parameter,units,value\n"


def line(t, value, param="pm25", sensor=1, units="µg/m³"):
    return f'1,{sensor},"X",{t}+05:30,28.8,77.1,{param},{units},{value}\n'


def test_archive_hours_match_the_live_label():
    # Samples ending 01:15 to 02:00 IST are the 01:00 to 02:00 IST hour = 19:30 to 20:30 UTC, labelled 20:00.
    text = HEAD + "".join(line(f"2025-10-20T{t}:00", v) for t, v in
                          (("01:15", 10), ("01:30", 20), ("01:45", 30), ("02:00", 40), ("02:15", 999)))
    obs, _ = archive.rows(archive.parse(text, "x"), "x")
    assert len(obs) == 1 and obs[0]["pm25"] == 25.0      # the lone 02:15 sample is under 75% complete
    assert obs[0]["hour"] == openaq._label_hour(datetime(2025, 10, 19, 19, 30, tzinfo=timezone.utc))


def test_archive_units_and_newest_sensor():
    quarter = ("01:15", "01:30", "01:45", "02:00")
    text = HEAD + "".join(line(f"2025-10-20T{t}:00", 1.5, "co", 2, "ppb") for t in quarter) \
        + "".join(line(f"2025-10-20T{t}:00", 50, sensor=9) for t in quarter) \
        + "".join(line(f"2025-10-20T{t}:00", 10, sensor=3) for t in quarter) \
        + "".join(line(f"2025-10-20T{t}:00", -5, "no2") for t in quarter)
    obs, _ = archive.rows(archive.parse(text, "x"), "x")
    assert obs[0]["co"] == 1.5 and obs[0]["pm25"] == 50 and "no2" not in obs[0]


class Store:
    def __init__(self):
        self.rows = {}

    def upsert(self, table, rows):
        self.rows.setdefault(table, []).extend(rows)


def test_heal_refills_a_hole_once(tmp_path, monkeypatch):
    stations = {s: {"openaq_location_id": i} for i, s in enumerate("abcd", 1)}
    hours = pd.date_range(end=pd.Timestamp(NOW), periods=24 * 20, freq="h")
    obs = pd.DataFrame([{"station_id": s, "hour": h, "pm25": 1.0} for s in stations for h in hours])
    gap = date(2026, 12, 13)
    obs = obs.loc[obs["hour"].dt.tz_convert("Asia/Kolkata").dt.date != gap]
    calls = []

    def fake(sts, start, end, cache=None):
        calls.append((start, len(sts)))
        h = datetime(2026, 12, 12, 19, tzinfo=timezone.utc)
        return [{"station_id": "a", "hour": h, "pm25": 5.0}], [], {"found": 4, "missing": 0, "failed": 0}

    monkeypatch.setattr(archive, "fetch", fake)
    ckpt, store = Checkpoint(str(tmp_path / "c.json")), Store()
    assert heal.run(store, ckpt, stations, obs, NOW) == datetime(2026, 12, 12, 19, tzinfo=timezone.utc)
    assert calls == [(gap, 4)] and len(store.rows["hourly_obs"]) == 1
    # The archive had little to give: do not ask again every hour.
    assert heal.run(store, Checkpoint(ckpt.path), stations, obs, NOW) is None and len(calls) == 1


def test_heal_retries_after_failed_downloads(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "fetch", lambda *a, **k: ([], [], {"found": 0, "missing": 0, "failed": 4}))
    ckpt = Checkpoint(str(tmp_path / "c.json"))
    heal.run(Store(), ckpt, {"a": {"openaq_location_id": 1}}, pd.DataFrame(), NOW)
    assert not (ckpt.data.get("notes") or {}).get("healed_days")


def test_a_day_the_archive_does_not_have_yet_is_not_marked_healed(tmp_path, monkeypatch):
    stations, calls = {s: {"openaq_location_id": i} for i, s in enumerate("abcd", 1)}, []

    def late(sts, start, end, cache=None):      # every file is a 404 until the 21st
        calls.append(start)
        found = len(sts) if clock[0] > NOW else 0
        return [], [], {"found": found, "missing": len(sts) - found, "failed": 0}

    monkeypatch.setattr(archive, "fetch", late)
    path, clock = str(tmp_path / "c.json"), [NOW]
    first = heal.MAX_DAYS
    heal.run(Store(), Checkpoint(path), stations, pd.DataFrame(), NOW)
    assert len(calls) == first and not (Checkpoint(path).data.get("notes") or {}).get("healed_days")
    heal.run(Store(), Checkpoint(path), stations, pd.DataFrame(), NOW + timedelta(hours=1))
    assert len(calls) == len(set(calls))        # not asked again within the day, and newer days get their turn
    clock[0] = NOW + timedelta(days=1)
    calls.clear()
    heal.run(Store(), Checkpoint(path), stations, pd.DataFrame(), clock[0])
    assert calls and set(calls) <= {date.fromisoformat(d) for d in Checkpoint(path).data["notes"]["healed_days"]}


def test_dead_stations_cost_no_requests(monkeypatch):
    since = NOW - timedelta(hours=6)
    base = {"name": "X", "sensors": {"pm25": [{"id": 1, "units": "µg/m³"}]}}
    calls = []
    monkeypatch.setattr(openaq, "_fetch_sensor", lambda *a: calls.append(a) or {"results": []})
    monkeypatch.setattr(openaq.time, "sleep", lambda s: None)
    openaq.fetch_hourly([{**base, "id": "dead", "last": since - timedelta(hours=20)},
                         {**base, "id": "live", "last": NOW}], since, NOW)
    assert len(calls) == 1
