"""OpenAQ "latest" parsing: each sensor's own time and unit."""

from pipeline import fetcher


def _r(sensor, value, utc):
    return {"sensorsId": sensor, "value": value, "datetime": {"utc": utc}}


def test_an_old_value_does_not_take_the_newest_time():
    # PM10 stopped in November; PM2.5 is live.
    got = fetcher._parse_openaq_latest(1, [_r(1, 80.0, "2026-12-26T06:00:00Z"), _r(2, 900.0, "2026-11-01T06:00:00Z")],
                                       {1: "pm25", 2: "pm10"}, {1: "µg/m³", 2: "µg/m³"})
    assert got["pm25"] == 80.0 and got["pm10"] is None and got["timestamp"].startswith("2026-12-26T06")


def test_an_old_duplicate_sensor_does_not_replace_the_live_one():
    got = fetcher._parse_openaq_latest(1, [_r(1, 80.0, "2026-12-26T06:00:00Z"), _r(2, 9.0, "2026-12-26T04:00:00Z")],
                                       {1: "pm25", 2: "pm25"}, {1: "µg/m³", 2: "µg/m³"})
    assert got["pm25"] == 80.0


def test_co_is_converted_by_its_unit():
    def co(value, unit):
        return fetcher._parse_openaq_latest(1, [_r(1, value, "2026-12-26T06:00:00Z")], {1: "co"}, {1: unit})["co"]
    assert co(1500.0, "µg/m³") == 1.5 and co(1.5, "mg/m³") == 1.5
    assert co(1.5, "ppb") == 1.5       # CPCB's mg/m3 mislabelled by OpenAQ, see attribution/ingest/units.py


def test_the_location_list_supplies_the_units(monkeypatch):
    monkeypatch.setattr(fetcher, "fetch_openaq_delhi_locations", lambda: [{
        "id": 7, "name": "X", "coordinates": {"latitude": 28.6, "longitude": 77.2},
        "sensors": [{"id": 1, "parameter": {"name": "co", "units": "mg/m³"}}]}])

    class R:
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: {"results": [_r(1, 2.0, "2026-12-26T06:00:00Z")]})
    monkeypatch.setattr(fetcher.requests, "get", lambda *a, **k: R())
    assert fetcher.fetch_all_openaq_delhi()[0]["co"] == 2.0
