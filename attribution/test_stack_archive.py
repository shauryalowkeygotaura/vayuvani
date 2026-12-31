"""The chimney archive: whole days only, written once, nothing personal."""

import csv
import json
from datetime import datetime, timedelta, timezone

from attribution.ingest import stack_archive as sa

NOW = datetime(2026, 12, 26, 13, tzinfo=timezone.utc)


def units(hours=24 * 7, **k):
    rows = [[(NOW - timedelta(hours=h)).isoformat(), 80.0, None if h % 2 else 50.0] for h in range(hours, 0, -1)]
    return {"DPCC-7": {"board": "DPCC", "name": "Test Works", "address": "Bawana", "type": "Foundry", "region": "CMC-V",
                       "contact": "A Person", "readings": {"Stack | 1|PM": rows}, **k}}


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_writes_only_whole_settled_days(tmp_path):
    days = sa.archive(units(), str(tmp_path), NOW)
    assert days == ["2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24"]
    for d in days:
        rows = read(tmp_path / f"{d}.csv")
        assert len(rows) == 24 and rows[0]["chimney"] == "Stack | 1" and rows[0]["gas"] == "PM"
        assert {r["limit"] for r in rows} == {"", "50.0"}


def test_a_saved_day_is_never_rewritten_and_a_missed_run_catches_up(tmp_path):
    sa.archive(units(), str(tmp_path), NOW)
    before = (tmp_path / "2026-12-24.csv").read_bytes()
    assert sa.archive({"DPCC-7": {"readings": {"0|PM": [["2026-12-24T01:00:00+00:00", 1.0, None]]}}}, str(tmp_path), NOW) == []
    assert (tmp_path / "2026-12-24.csv").read_bytes() == before
    late = tmp_path / "late"
    sa.archive(units(), str(late), NOW - timedelta(days=4))
    assert "2026-12-24" in sa.archive(units(), str(late), NOW)


def test_names_survive_a_unit_leaving_and_nothing_personal_is_kept(tmp_path):
    sa.archive(units(), str(tmp_path), NOW)
    gone = {"DPCC-9": {"name": "Other", "readings": {"0|SO2": [["2026-12-25T01:00:00+00:00", 5.0, None]]}}}
    assert sa.archive(gone, str(tmp_path), NOW + timedelta(days=1)) == ["2026-12-25"]
    known = sa.load(str(tmp_path / "units.json"))
    assert known["DPCC-7"]["name"] == "Test Works" and known["DPCC-9"]["name"] == "Other"
    assert "A Person" not in (tmp_path / "units.json").read_text(encoding="utf-8")


def test_a_board_that_went_silent_fails_the_run_after_saving(tmp_path):
    live = units()
    assert sa.silent(live, NOW) == []
    assert sa.silent(live, NOW + timedelta(days=3)) == ["DPCC"]
    both = {**live, "HSPCB-1": {"board": "HSPCB", "readings": {}}}      # its last readings already aged out
    assert sa.silent(both, NOW) == ["HSPCB"]
    state = tmp_path / "stacks.json"
    state.write_text(json.dumps(both), encoding="utf-8")
    assert sa.main(str(state), str(tmp_path / "out"), NOW) == 1
    assert len(list((tmp_path / "out").glob("*.csv"))) == 5
    state.write_text(json.dumps(live), encoding="utf-8")
    assert sa.main(str(state), str(tmp_path / "out"), NOW) == 0
