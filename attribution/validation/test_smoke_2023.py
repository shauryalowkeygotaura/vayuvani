import numpy as np
import pytest

from .. import http
from ..ingest import aloft
from . import smoke_2023 as s

HEAD = "latitude,longitude,brightness,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_t31,frp,daynight,type\n"


def _row(lat, lon, day):
    return f"{lat},{lon},330,0.4,0.4,{day},0812,N,VIIRS,n,2,300,5.5,D,0\n"


def test_yearly_file_keeps_only_the_season_and_the_farm_box():
    text = HEAD + _row(30.5, 75.5, "2023-11-01") + _row(30.5, 75.5, "2023-05-01") + _row(12.9, 77.6, "2023-11-01")
    got = s.in_box(text, "VIIRS_SNPP_SP")
    assert [(f["latitude"], f["frp"], f["acq_time"].month) for f in got] == [(30.5, 5.5, 11)]


def test_yearly_file_that_is_an_error_page_is_refused():
    with pytest.raises(http.BadResponse):
        s.in_box("<html>not found</html>\n", "VIIRS_SNPP_SP")


def _payload(level):
    return [{"hourly": {"time": ["2023-11-01T00:00"], f"wind_speed_{level}": [4.0],
                        f"wind_direction_{level}": [270.0]}} for _ in range(len(aloft.LATS) * len(aloft.LONS))]


def test_wind_parser_reads_100_m_and_never_mixes_heights():
    w = aloft.parse(_payload("100m"), "wind_speed_100m,wind_direction_100m")
    assert np.allclose(w["u"], 4.0) and np.allclose(w["v"], 0.0)      # from the west = blowing east
    with pytest.raises(http.BadResponse):
        aloft.parse(_payload("100m"))                                 # the shipped call still wants 925 hPa


@pytest.mark.parametrize("days,rho,beaten,want", [
    (11, 0.9, 1.0, "untested"), (12, 0.5, 0.95, "pass"), (12, 0.49, 1.0, "fail"), (30, 0.8, 0.94, "fail")])
def test_verdict_follows_the_written_rule(days, rho, beaten, want):
    assert s.verdict(days, rho, beaten) == want
