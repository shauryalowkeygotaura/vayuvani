import numpy as np
import pytest

from attribution.validation import plumes as p

LATS, LONS = np.arange(30.5, 26.9, -0.035), np.arange(74.5, 79.1, 0.035)
LAT0, LON0 = p.SITE[1:]


def plume(wind_from, size=1.0):
    e, n = p.km(LATS[:, None], LONS[None, :], LAT0, LON0)
    x, y = p.rotate(e, n, wind_from)
    return size * (x > 0) * np.exp(-np.clip(x, 0, None) / 30) * np.exp(-(y / 8) ** 2)


@pytest.mark.parametrize("wind_from,east,north", [(270, 10, 0), (0, 0, -10), (315, 7.07, -7.07)])
def test_downwind_is_positive_x(wind_from, east, north):
    x, y = p.rotate(np.array(east), np.array(north), wind_from)
    assert x == pytest.approx(10, abs=0.01) and y == pytest.approx(0, abs=0.01)


def test_contrast_finds_plume_and_flips_with_wrong_wind():
    g = plume(300)
    assert p.contrast(g, LATS, LONS, LAT0, LON0, 300) > 0.2
    assert p.contrast(g, LATS, LONS, LAT0, LON0, 120) < -0.2


def test_cloudy_day_is_skipped():
    assert p.contrast(np.full((len(LATS), len(LONS)), np.nan), LATS, LONS, LAT0, LON0, 300) is None


def test_decoys_are_enough_and_away_from_known_sources():
    d = p.decoys()
    assert len(d) >= 20
    assert all(np.hypot(*p.km(a, b, *k)) >= p.MIN_KM for a, b in d for k in p.KNOWN)


def test_judge():
    rng = np.random.default_rng(3)
    noise, flat = rng.normal(0, 1, 60), rng.normal(0, 0.13, 40)
    assert p.judge(noise + 2, flat, flat)["verdict"] == "PASS"
    assert p.judge(noise - noise.mean(), flat, flat)["verdict"] == "FAIL"
    assert p.judge(noise + 2, flat + 2, flat)["verdict"] == "FAIL"  # everywhere looks the same
    assert p.judge(noise[:10] + 2, flat, flat)["verdict"] == "NOT ENOUGH DATA"


def test_lzw_spec_example_and_long_stream():
    # TIFF 6.0 section 13 example, and a stream long enough to widen the codes.
    codes = [256, 7, 258, 8, 8, 258, 6, 6, 257]
    bits = "".join(f"{c:09b}" for c in codes)
    raw = bytes(int(bits[i:i + 8].ljust(8, "0"), 2) for i in range(0, len(bits), 8))
    assert p.lzw(raw, 99) == bytes([7, 7, 7, 8, 8, 7, 7, 6, 6])
    data = np.random.default_rng(0).integers(0, 9, 60000).astype("u1").tobytes()
    assert p.lzw(encode(data), len(data)) == data


def encode(data):
    out, table, width, cur = [f"{256:09b}"], {bytes([i]): i for i in range(256)}, 9, b""
    n = 258
    for b in data:
        nxt = cur + bytes([b])
        if nxt in table:
            cur = nxt
            continue
        out.append(f"{table[cur]:0{width}b}")
        table[nxt] = n
        n += 1
        if n == 4094:
            out.append(f"{256:0{width}b}")
            table, width, n = {bytes([i]): i for i in range(256)}, 9, 258
        elif n in (512, 1024, 2048):
            width += 1
        cur = bytes([b])
    out.append(f"{table[cur]:0{width}b}")
    s = "".join(out)
    return bytes(int(s[i:i + 8].ljust(8, "0"), 2) for i in range(0, len(s), 8))


def test_range_read_accepts_206_and_refuses_whole_file(monkeypatch):
    class Reply:
        status_code, content, ok = 206, b"abc", True
    monkeypatch.setattr("requests.get", lambda *a, **k: Reply())
    monkeypatch.setattr("requests.Session.request", lambda *a, **k: Reply())
    assert p._range("https://x", 0, 2) == b"abc"
    Reply.status_code = 200
    with pytest.raises(p.http.BadResponse):
        p._range("https://x", 0, 2)
