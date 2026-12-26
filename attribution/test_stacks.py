"""Factory chimney readings: what is kept, what counts as a breach, and what is queued."""

import json
from datetime import datetime, timedelta, timezone

from attribution import http
from attribution.ingest import stacks as source
from attribution.publish import stacks
from attribution.store import LocalStore

NOW = datetime(2026, 12, 26, 13, tzinfo=timezone.utc)


def rows(values, limit=50.0):
    return [[(NOW - timedelta(hours=len(values) - i)).isoformat(), float(v), limit] for i, v in enumerate(values)]


def delhi(**k):
    return {"id": 7, "name": "Test  Works", "address": "Bawana", "industry_type": "Foundry", "region_name": "CMC-V",
            "last_update_date": "2026-12-26 18:00:37", "contact_person": "A Person", "contact_number": "9999999999",
            "parameter_values": json.dumps([{"name": "PM", "current": "80", "max": "50"}, {"name": "FLOW", "current": "9", "max": "5"}]), **k}


def test_keeps_chimney_values_and_no_personal_details(tmp_path, monkeypatch):
    outdoor = delhi(id=8, parameter_values=json.dumps([{"name": "PM 2.5", "current": "220", "max": "60"}, {"name": "SO2", "current": "90", "max": "80"}]))

    def post(url, json_body=None, **k):
        if "hspcb" in url:
            raise http.BadResponse("down")
        return {"data": [delhi(), outdoor]}
    monkeypatch.setattr(http, "post_json", post)
    path = str(tmp_path / "s.json")
    got = source.refresh(path, NOW)
    source.refresh(path, NOW)                              # the same reading twice is one reading
    text = open(path, encoding="utf-8").read()
    assert got["boards"] == ["DPCC"] and "A Person" not in text and "9999999999" not in text
    assert source.load(path)["DPCC-7"]["readings"] == {"0|PM": [["2026-12-26T12:30:00+00:00", 80.0, 50.0]]}
    assert "DPCC-8" not in got["units"]


def test_haryana_rechecks_a_unit_over_its_limit_first():
    ok = {"checked": "2026-12-26T01", "readings": {"a|PM": rows([10])}}
    over = {"checked": "2026-12-26T09", "readings": {"a|PM": rows([90])}}
    none = {"checked": "2026-12-26T01", "readings": {"a|PM": rows([90], None)}}
    assert sorted([ok, none, over, {}], key=lambda u: source._rank(u, NOW)) == [over, {}, ok, none]


def test_haryana_stops_at_its_time_budget_inside_a_unit(monkeypatch):
    clock, asked = [0.0], []
    monkeypatch.setattr(source.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(source.time, "sleep", lambda s: None)

    def post(board, path, body, *a):
        if path.startswith("get-all"):
            return [{"id": 3, "name": "Slow", "region_name": "Sonipat", "industry_status_id": 1, "parameter": "pm",
                     "last_update_date": "2026-12-26 18:00:00"}]
        if path.startswith("get-industry"):
            return {"ind_3": {str(i): {"station_id": i, "station_name": "s"} for i in range(50)}}
        clock[0] += 9
        asked.append(body["station_id"])
        return {}
    monkeypatch.setattr(source, "_post", post)
    units = {}
    source._haryana(units, NOW, 60)
    assert len(asked) == 7 and "checked" not in units["HSPCB-3"]


def test_breach_needs_repeats_and_a_working_monitor():
    assert stacks.breach(rows([70, 80, 75, 60]), NOW)["value"] == 80
    assert stacks.breach(rows([10, 10, 90, 12]), NOW) is None              # one blip
    assert stacks.breach(rows([90, 90, 90, 90, 90]), NOW) is None          # stuck
    assert stacks.breach(rows([70, 80, 5000, 60]), NOW) is None            # broken
    assert stacks.breach(rows([70, 80, 75, 60], None), NOW) is None        # no limit listed
    assert stacks.breach(rows([70, 80, 75, 60]), NOW + timedelta(days=2)) is None


def test_reports_wait_for_approval_and_do_not_repeat(tmp_path, monkeypatch):
    from reporting import digest
    monkeypatch.setenv("KAUN_AUTO_SEND", "1")
    units = {f"DPCC-{i}": {"board": "DPCC", "name": f"Unit {i}", "address": "Bawana", "last": NOW.isoformat(),
                           "readings": {"0|PM": rows([70, 80, 75, 60 + i])}} for i in range(5)}
    units["DPCC-9"] = {"board": "DPCC", "name": "Quiet", "address": "", "last": (NOW - timedelta(days=30)).isoformat()}
    feed, store = stacks.build({"units": units, "boards": ["DPCC"]}, NOW), LocalStore(str(tmp_path))
    assert len(feed["over"]) == 5 and [s["name"] for s in feed["silent"]] == ["Quiet"] and feed["reporting"] == 5
    first = stacks.enqueue(feed, store, NOW)
    assert len(first) == stacks.PER_BOARD and not any(digest._sendable(r, NOW) for r in first)
    assert "80 against 50 mg/Nm3" in first[0]["summary"]
    assert stacks.enqueue(feed, store, NOW + timedelta(hours=1)) == []
    assert len(stacks.enqueue(feed, store, NOW + timedelta(days=2))) == 2
