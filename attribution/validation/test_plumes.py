import struct
from datetime import date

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


def tiff(west, north, width, height, dtype="u1", step=0.05):
    """A tiled LZW GeoTIFF whose cells hold 1 + (column + row) % 90, as the archive writes them."""
    tw, across, down = 32, -(-width // 32), -(-height // 32)
    full = np.zeros((down * tw, across * tw), dtype)
    full[:height, :width] = 1 + np.add.outer(np.arange(height), np.arange(width)) % 90
    tiles = [encode(full[r * tw:(r + 1) * tw, c * tw:(c + 1) * tw].astype(np.dtype(dtype).newbyteorder("<")).tobytes())
             for r in range(down) for c in range(across)]
    n, head = len(tiles), 1024 + 8 * down * across
    offs = np.cumsum([head] + [len(t) for t in tiles])[:-1]
    size = np.dtype(dtype).itemsize
    tags = [(256, 4, [width]), (257, 4, [height]), (258, 3, [8 * size]), (259, 3, [5]), (262, 3, [1]),
            (277, 3, [1]), (317, 3, [1]), (322, 4, [tw]), (323, 4, [tw]), (324, 4, list(offs)),
            (325, 4, [len(t) for t in tiles]), (339, 3, [3 if size == 4 else 1]),
            (33550, 12, [step, step, 0.0]), (33922, 12, [0.0, 0.0, 0.0, west, north, 0.0])]
    ifd, extra, at = struct.pack("<H", len(tags)), b"", 8 + 2 + 12 * len(tags) + 4
    for num, kind, vals in tags:
        raw = struct.pack(f"<{len(vals)}{ {3: 'H', 4: 'I', 12: 'd'}[kind]}", *vals)
        if len(raw) > 4:
            ref, extra = struct.pack("<I", at + len(extra)), extra + raw
        else:
            ref = raw.ljust(4, b"\0")
        ifd += struct.pack("<HHI", num, kind, len(vals)) + ref
    return (b"II*\0" + struct.pack("<I", 8) + ifd + b"\0" * 4 + extra).ljust(head, b"\0") + b"".join(tiles)


BOX = (27.0, 30.0, 75.0, 79.0)


def reader(monkeypatch, blob):
    monkeypatch.setattr(p, "_range", lambda url, a, b: blob[a:b + 1])
    return p.read_box("x", BOX)


def test_image_that_covers_the_box_is_read_in_place(monkeypatch):
    got, lats, lons = reader(monkeypatch, tiff(70.0, 35.0, 300, 300))
    assert got.shape == (60, 80) and lats[0] == pytest.approx(29.975) and lons[0] == pytest.approx(75.025)
    assert np.array_equal(got, 1 + np.add.outer(np.arange(100, 160), np.arange(100, 180)) % 90)


@pytest.mark.parametrize("west,north,width,height", [
    (17.9, 84.0, 1400, 200),    # 16 January 2022: the image stops far north of Delhi
    (10.0, 35.0, 200, 300),     # stops west of the box
    (70.0, 35.0, 300, 90),      # stops just north of it, inside the same row of tiles
    (90.0, 35.0, 300, 300)])    # starts east of it
def test_image_that_misses_the_box_is_all_empty(monkeypatch, west, north, width, height):
    got, _, _ = reader(monkeypatch, tiff(west, north, width, height))
    assert got.shape == (60, 80) and not got.any()  # quality 0 is dropped by fetch_day


def test_image_that_covers_part_of_the_box_keeps_that_part(monkeypatch):
    got, _, _ = reader(monkeypatch, tiff(77.0, 29.0, 300, 300, "f4"))
    assert np.isnan(got[:20]).all() and np.isnan(got[:, :40]).all()
    assert np.array_equal(got[20:, 40:], 1 + np.add.outer(np.arange(40), np.arange(40)) % 90)


def test_quality_on_a_shifted_grid_is_matched_by_place(monkeypatch, tmp_path):
    # 2 February 2023: the quality image starts elsewhere, so its window is one column wider.
    lats, lons = 30.0 - 0.035 * np.arange(20), 75.0 + 0.035 * np.arange(30)
    qlons = 75.0 - 0.012 + 0.035 * np.arange(31)
    qa = np.where(np.arange(31) < 10, 100, 0).astype("u1") * np.ones((20, 1), "u1")
    name = "COGT/x_20230202T065100_PRODUCT_nitrogendioxide_tropospheric_column_4326.tif"
    monkeypatch.setattr(p.http, "get", lambda *a, **k: type("R", (), {"text": f"<Key>{name}</Key>"}))
    monkeypatch.setattr(p, "read_box", lambda url: (qa, lats, qlons) if "qa_value" in url
                        else (np.ones((20, 30), "f4"), lats, lons))
    p.fetch_day(date(2023, 2, 2), "NO2", tmp_path)
    with np.load(tmp_path / "NO2_2023-02-02.npz") as z:
        assert np.isfinite(z["v0651"][:, :10]).all() and np.isnan(z["v0651"][:, 10:]).all()
