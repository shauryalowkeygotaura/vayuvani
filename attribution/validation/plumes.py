"""
Does a named power plant show a downwind plume from space? Rules in PLUME_RULES.md.

Each day's Sentinel-5P map is turned so the wind blows along +x, then days are
averaged (wind rotation: Valin 2013, Pommier 2013, Fioletov 2015).

Data: public meeo-s5p bucket (Cloud Optimised GeoTIFFs, no key), read by HTTP
range so only the tile over Delhi is fetched. Wind: Open-Meteo archive, 100 m.

    python -m attribution.validation.plumes fetch CACHE_DIR [NO2|SO2]
    python -m attribution.validation.plumes score CACHE_DIR [NO2|SO2]
"""

import io
import json
import math
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import requests

from .. import http

BUCKET = "https://meeo-s5p.s3.amazonaws.com/"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
GASES = {"NO2": ("L2__NO2___", "nitrogendioxide_tropospheric_column", 75),
         "SO2": ("L2__SO2___", "sulfurdioxide_total_vertical_column", 50)}
START, END = date(2021, 10, 1), date(2022, 2, 28)
BOX = (26.9, 30.5, 74.5, 79.1)  # south, north, west, east
SITE = ("Jhajjar (Jharli) power plants", 28.49, 76.36)
# Decoys must be 40 km or more from all of these.
KNOWN = [SITE[1:], (28.60, 77.61), (29.40, 76.88), (28.63, 77.21), (28.41, 77.31),
         (28.46, 77.03), (28.67, 77.45), (29.35, 75.87), (30.11, 77.33), (28.02, 78.13)]
MIN_KM, NEAR, FAR, HALF = 40.0, 5.0, 35.0, 10.0
MIN_WIND, MIN_DAYS, MIN_PIX = 2.0, 30, 10


def km(lat, lon, lat0, lon0):
    """East and north distance in km from (lat0, lon0)."""
    return ((np.asarray(lon) - lon0) * 111.32 * math.cos(math.radians(lat0)),
            (np.asarray(lat) - lat0) * 110.57)


def rotate(east, north, wind_from):
    """Turn km offsets so +x is downwind. wind_from is the usual 'blowing from' bearing."""
    to = math.radians(wind_from + 180.0)
    s, c = math.sin(to), math.cos(to)
    return east * s + north * c, -east * c + north * s


def contrast(grid, lats, lons, lat0, lon0, wind_from):
    """Mean downwind box minus mean upwind box; None if either is thinly covered."""
    e, n = km(lats[:, None], lons[None, :], lat0, lon0)
    x, y = rotate(e, n, wind_from)
    lane = (np.abs(y) <= HALF) & np.isfinite(grid)
    down = grid[lane & (x >= NEAR) & (x <= FAR)]
    up = grid[lane & (x <= -NEAR) & (x >= -FAR)]
    if min(down.size, up.size) < MIN_PIX:
        return None
    return float(down.mean() - up.mean())


def decoys():
    out = []
    for lat in np.arange(27.4, 30.01, 0.35):
        for lon in np.arange(75.0, 78.61, 0.35):
            if all(math.hypot(*map(float, km(lat, lon, a, b))) >= MIN_KM for a, b in KNOWN):
                out.append((round(float(lat), 2), round(float(lon), 2)))
    return out


def lzw(data, need):
    """TIFF LZW, stopping once `need` bytes are out (tiles are read from the top)."""
    out, size = [], 0
    base = [bytes([i]) for i in range(256)] + [b"", b""]
    table, width, buf, bits, prev = list(base), 9, 0, 0, None
    for byte in data:
        buf, bits = (buf << 8) | byte, bits + 8
        if bits < width:
            continue
        bits -= width
        code, buf = buf >> bits, buf & ((1 << bits) - 1)
        if code == 256:
            table, width, prev = list(base), 9, None
            continue
        if code == 257:
            break
        if prev is None:
            cur = table[code]
        else:
            cur = table[code] if code < len(table) else prev + prev[:1]
            table.append(prev + cur[:1])
        out.append(cur)
        size += len(cur)
        if size >= need:
            break
        prev, n = cur, len(table) + 1
        width = 9 if n < 512 else 10 if n < 1024 else 11 if n < 2048 else 12
    return b"".join(out)


def _range(url, a, b):
    # Not http.get: that helper treats 206 Partial Content as an error.
    r = requests.get(url, headers={"Range": f"bytes={a}-{b}"}, timeout=30)
    if r.status_code != 206:  # a 200 would be the whole 35 MB file
        raise http.BadResponse(f"no range support: {r.status_code}")
    return r.content


def read_box(url, box=BOX):
    """The BOX window of a remote tiled LZW GeoTIFF: values, lats, lons.

    Some orbits are saved as a partial image. Cells it does not cover are 0 (NaN for floats).
    """
    import tifffile

    page = tifffile.TiffFile(io.BytesIO(_range(url, 0, 32767))).pages[0]
    tag = {t.name: t.value for t in page.tags.values()}
    if int(tag["Compression"]) != 5 or int(tag["Predictor"]) != 1:
        raise http.BadResponse("unexpected TIFF encoding")
    step, west, north = tag["ModelPixelScaleTag"][0], *tag["ModelTiepointTag"][3:5]
    tw, th = tag["TileWidth"], tag["TileLength"]
    across = math.ceil(tag["ImageWidth"] / tw)
    r0, r1 = math.floor((north - box[1]) / step), math.floor((north - box[0]) / step)
    c0, c1 = math.floor((box[2] - west) / step), math.floor((box[3] - west) / step)
    dt = np.dtype("<f4") if tag["BitsPerSample"] == 32 else np.dtype("u1")
    out = np.full((r1 - r0, c1 - c0), np.nan if dt.kind == "f" else 0, dt)
    top, bottom = max(r0, 0), min(r1, tag["ImageLength"])
    left, right = max(c0, 0), min(c1, tag["ImageWidth"])
    for tr in range(top // th, (bottom - 1) // th + 1 if left < right and top < bottom else 0):
        for tc in range(left // tw, (right - 1) // tw + 1):
            i = tr * across + tc
            a, n = tag["TileOffsets"][i], tag["TileByteCounts"][i]
            rows = min(th, bottom - tr * th)
            raw = lzw(_range(url, a, a + n - 1), rows * tw * dt.itemsize)
            tile = np.frombuffer(raw, dt, rows * tw).reshape(rows, tw)
            ra, rb = max(top, tr * th), min(bottom, (tr + 1) * th)
            ca, cb = max(left, tc * tw), min(right, (tc + 1) * tw)
            out[ra - r0:rb - r0, ca - c0:cb - c0] = \
                tile[ra - tr * th:rb - tr * th, ca - tc * tw:cb - tc * tw]
    lats = north - (np.arange(r0, r1) + 0.5) * step
    lons = west + (np.arange(c0, c1) + 0.5) * step
    return out, lats, lons


def fetch_day(day, gas, cache):
    """Save every orbit that saw the box on `day`. An empty day is saved too."""
    done = cache / f"{gas}_{day}.npz"
    if done.exists():
        return
    folder, var, min_qa = GASES[gas]
    prefix = f"COGT/OFFL/{folder}/{day:%Y/%m/%d}/"
    listing = http.get(BUCKET, params={"list-type": "2", "prefix": prefix}, timeout=60).text
    save = {}
    for key in sorted(re.findall(rf"<Key>([^<]*PRODUCT_{var}_4326\.tif)</Key>", listing)):
        start = re.search(r"_\d{8}T(\d{4})\d\d_", key).group(1)
        if not "0530" <= start <= "0830":  # orbits that can pass over Delhi in daylight
            continue
        qa, qlats, qlons = read_box(BUCKET + key.replace(var, "qa_value"))
        good = (qa >= min_qa) & (qa <= 100)
        if not good.any():
            continue
        val, lats, lons = read_box(BUCKET + key)
        # The two images can start at different places: take the quality of the nearest cell.
        good = good[np.ix_(np.abs(qlats - lats[:, None]).argmin(1), np.abs(qlons - lons[:, None]).argmin(1))]
        good &= np.isfinite(val) & (val > -1)
        save[f"v{start}"] = np.where(good, val, np.nan).astype("f4")
        save[f"a{start}"], save[f"o{start}"] = lats, lons
    np.savez_compressed(done, **save)


def fetch_wind(cache):
    pts = [SITE[1:]] + decoys()
    data = http.get_json(ARCHIVE, params={
        "latitude": ",".join(str(p[0]) for p in pts),
        "longitude": ",".join(str(p[1]) for p in pts),
        "start_date": str(START), "end_date": str(END), "timezone": "UTC",
        "hourly": "wind_speed_100m,wind_direction_100m", "wind_speed_unit": "ms"})
    if len(data) != len(pts):
        raise http.BadResponse("wind: wrong number of points")
    rows = []
    for item in data:
        h, days = item["hourly"], {}
        for t, s, d in zip(h["time"], h["wind_speed_100m"], h["wind_direction_100m"]):
            if t[11:13] == "08" and s is not None and d is not None:
                days[t[:10]] = [s, d]
        rows.append(days)
    (cache / "wind.json").write_text(json.dumps({"points": pts, "wind": rows}))


def fetch(cache, gas):
    cache.mkdir(parents=True, exist_ok=True)
    if not (cache / "wind.json").exists():
        fetch_wind(cache)
    # Spread over the season, so a run cut short still samples all of it.
    n = (END - START).days + 1
    days = [START + timedelta(d) for s in range(5) for d in range(s, n, 5)]

    def one(day):
        try:
            fetch_day(day, gas, cache)
        except Exception as e:  # one bad day must not lose the rest; it is counted
            print(day, "failed:", type(e).__name__, str(e)[:120], flush=True)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, days))


def judge(site, others, shuffled, seed=0):
    """Apply PLUME_RULES.md to daily site contrasts, decoy means and shuffled-wind means."""
    site, rng = np.asarray(site, float), np.random.default_rng(seed)
    out = {"days": len(site), "decoys": len(others)}
    if len(site) < MIN_DAYS or len(others) < 20:
        return {**out, "verdict": "NOT ENOUGH DATA"}
    mean = site.mean()
    low = np.percentile(rng.choice(site, (2000, len(site))).mean(1), 2.5)
    out.update(mean=float(mean), low=float(low), decoy_median=float(np.median(others)),
               beats_decoys=float(np.mean(mean > np.asarray(others))),
               beats_shuffles=float(np.mean(mean > np.asarray(shuffled))))
    ok = low > 0 and out["beats_decoys"] >= 0.95 and out["beats_shuffles"] >= 0.95
    return {**out, "verdict": "PASS" if ok else "FAIL"}


def score(cache, gas, shuffles=200):
    w = json.loads((cache / "wind.json").read_text())
    maps = []
    files = sorted(cache.glob(f"{gas}_*.npz"))
    for f in files:
        with np.load(f) as z:
            maps += [(f.stem[4:], z["v" + k[1:]], z["a" + k[1:]], z["o" + k[1:]])
                     for k in z.files if k[0] == "v"]

    def daily(i, winds):
        by_day = {}
        for day, grid, lats, lons in maps:
            if day in winds and winds[day][0] >= MIN_WIND:
                c = contrast(grid, lats, lons, *w["points"][i], winds[day][1])
                if c is not None:
                    by_day.setdefault(day, []).append(c)
        return {d: float(np.mean(v)) for d, v in by_day.items()}

    site = daily(0, w["wind"][0])
    others = [list(d.values()) for d in (daily(i, w["wind"][i]) for i in range(1, len(w["points"])))]
    others = [float(np.mean(d)) for d in others if len(d) >= MIN_DAYS]
    rng, used, shuffled = np.random.default_rng(1), sorted(site), []
    for _ in range(shuffles if used else 0):
        mixed = {d: w["wind"][0][e] for d, e in zip(used, rng.permutation(used))}
        got = daily(0, mixed)
        if got:
            shuffled.append(float(np.mean(list(got.values()))))
    return {"gas": gas, "files": len(files), "maps": len(maps),
            **judge(list(site.values()), others, shuffled)}


if __name__ == "__main__":
    verb, folder = sys.argv[1], Path(sys.argv[2])
    gas_name = sys.argv[3] if len(sys.argv) > 3 else "NO2"
    if verb == "fetch":
        fetch(folder, gas_name)
    else:
        print(json.dumps(score(folder, gas_name), indent=1))
