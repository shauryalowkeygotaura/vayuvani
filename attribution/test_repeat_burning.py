from datetime import datetime, timezone

from attribution import repeat_burning as R
from attribution.ingest import heat

SNAP = heat.snapshot()


def row(lat, lon=77.0, years=3, recent=5, total=20):
    return {"lat": lat, "lon": lon, "years_burning": years, "days_last_12_months": recent, "days_total": total}


def test_rank_puts_years_before_recent_days_before_all_days():
    got = R.rank([row(28.1, years=2, recent=90, total=400), row(28.2, recent=9), row(28.3, recent=5, total=99), row(28.4)])
    assert [(p["rank"], p["lat"]) for p in got] == [(1, 28.2), (2, 28.3), (3, 28.4), (4, 28.1)]


def test_rank_drops_one_year_places_and_folds_neighbours():
    got = R.rank([row(28.1), row(28.105, recent=4), row(28.5, years=1)])
    assert [p["lat"] for p in got] == [28.1]
    assert got[0]["also"] == [[28.105, 77.0]]


def test_rank_does_not_depend_on_input_order():
    rows = [row(28.1), row(28.2), row(28.3)]
    assert R.rank(rows) == R.rank(rows[::-1])


def fire(day, dn="N", lat=28.5):
    return {"latitude": lat, "longitude": 77.0, "daynight": dn, "acq_time": datetime.fromisoformat(day + "T20:00").replace(tzinfo=timezone.utc)}


def test_count_needs_three_days_a_year_and_starts_the_year_in_december():
    fires = [fire(d) for d in ("2023-11-30", "2023-12-01", "2023-12-02", "2023-12-02", "2024-11-30", "2024-12-01")]
    c = R.count(28.5, 77.0, fires + [fire("2024-05-01", lat=28.51)], "2024-11-30", 2024)
    assert (c["years_burning"], c["days_total"], c["days_last_12_months"]) == (1, 5, 2)
    assert c["days_by_year"] == {"Dec 2022 to Nov 2023": 1, "Dec 2023 to Nov 2024": 3, "Dec 2024 to Nov 2025": 1}
    assert c["when"] == "night"


def test_delhi_routes_burning_to_mcd_and_industry_to_dpcc():
    assert R.jurisdiction(28.65, 77.2, "Central Delhi", False, SNAP)["agency"] == "MCD"
    assert R.jurisdiction(28.65, 77.2, "Central Delhi", True, SNAP)["agency"] == "DPCC"


def test_other_states_go_to_their_own_board():
    assert R.jurisdiction(28.34727, 77.25648, "Faridabad", False, SNAP)["agency"] == "HSPCB"
    assert R.jurisdiction(28.70032, 77.60265, "Hapur", True, SNAP)["agency"] == "UPPCB"
    assert R.jurisdiction(28.17222, 76.8567, "Khairthal-Tijara", False, SNAP)["agency"] == "RSPCB"


def test_unknown_or_conflicting_state_is_marked():
    assert R.jurisdiction(20.0, 70.0, None, False, SNAP) == {"state": None, "agency": None, "uncertain": ["state not found"]}
    assert "address says Haryana" in R.jurisdiction(28.65, 77.2, "Sonipat", False, SNAP)["uncertain"][0]


def test_a_place_on_the_border_is_marked():
    lon, lat = SNAP["states"]["Delhi"][0][0]
    assert any("border" in u for u in R.jurisdiction(lat, lon, "Jhajjar", False, SNAP)["uncertain"])


def test_company_names_never_pass():
    for n in ("Ramky Enviro Engineers Ltd (WtE)", "Sharma Industries, Sector 5", "ABC Pvt Ltd Industrial Area", "Kumar Bricks", None):
        assert R.safe_name(n) is None
    assert R.safe_name("Bawana Industrial Area") == "Bawana Industrial Area"


def test_a_part_year_does_not_count_as_a_year():
    fires = [fire(d) for d in ("2026-11-01", "2026-11-02", "2026-11-03", "2026-12-01", "2026-12-02", "2026-12-03")]
    assert R.count(28.5, 77.0, fires, "2026-01-01", 2026)["years_burning"] == 1
