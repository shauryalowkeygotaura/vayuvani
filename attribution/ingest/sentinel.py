"""Scan new Sentinel-2 images of the region for fires. Free and keyless (Element 84 / AWS open data).

`scan` keeps its place in a JSON file, so a killed run carries on and no image is read twice.
"""

import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from statistics import median

import requests

from .. import http
from ..engine import pins

logger = logging.getLogger("kaun.sentinel")
STAC = "https://earth-search.aws.element84.com/v1/search"
HOST = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
NCR = (76.70, 28.20, 77.65, 28.95)
MAX_CLOUD = 60
LOOKS, MAX_LOOKS, LOOK_DAYS = 3, 6, 35
GDAL = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "AWS_NO_SIGN_REQUEST": "YES", "GDAL_HTTP_TIMEOUT": "30",
        "GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "2", "GDAL_HTTP_MERGE_CONSECUTIVE_RANGES": "YES"}


def scenes(start: str, end: str, box=NCR, cloud=MAX_CLOUD) -> list:
    """[{id, time, swir22, swir16, scl}] oldest first, one per tile and pass."""
    try:
        r = requests.post(STAC, timeout=40, headers={"User-Agent": http.USER_AGENT}, json={
            "collections": ["sentinel-2-l2a"], "bbox": list(box), "limit": 250,
            "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "query": {"eo:cloud_cover": {"lt": cloud}}})
    except requests.RequestException as e:
        raise http.BadResponse(f"image catalogue unreachable: {e}") from e
    if r.status_code != 200:
        raise http.BadResponse(f"image catalogue answered {r.status_code}")
    out = {}
    for f in http._parse_json(r, STAC).get("features") or []:
        try:
            s = {"id": f["id"], "time": f["properties"]["datetime"][:19] + "+00:00",
                 **{k: f["assets"][k]["href"] for k in ("swir22", "swir16", "scl", "nir08", "red")}}
        except (KeyError, TypeError):
            continue
        if all(s[k].startswith(HOST) for k in ("swir22", "swir16", "scl")):
            out["_".join(f["id"].split("_")[:3])] = s      # a reprocessed copy replaces the first
    return sorted(out.values(), key=lambda s: (s["time"], s["id"]))


def read(scene: dict, box=NCR) -> list:
    """Fire pins in one image, inside the box."""
    import rasterio
    from rasterio.warp import transform, transform_bounds
    from rasterio.windows import Window, from_bounds

    def band(k):
        with rasterio.Env(**GDAL), rasterio.open(scene[k]) as src:
            want = from_bounds(*transform_bounds("EPSG:4326", src.crs, *box), src.transform)
            w = want.round_offsets().round_lengths().intersection(Window(0, 0, src.width, src.height))
            return src.read(1, window=w), src.window_transform(w), src.crs

    with ThreadPoolExecutor(3) as ex:
        (b12, tf, crs), (b11, _, _), (scl, _, _) = ex.map(band, ("swir22", "swir16", "scl"))
    found = pins.find(b12, b11, scl)
    if not found:
        return []
    nir = band("nir08")[0]
    for p in found:
        r, c = p["peak"]
        p.update(b12=int(b12[r, c]), b11=int(b11[r, c]), nir=int(nir[r, c]))
    xy = [tf * (p["col"] + 0.5, p["row"] + 0.5) for p in found]
    lon, lat = transform(crs, "EPSG:4326", [x for x, _ in xy], [y for _, y in xy])
    return [{"lat": round(a, 6), "lon": round(o, 6), "time": scene["time"], **{k: p[k] for k in ("pixels", "excess", "b12", "b11", "nir")}}
            for a, o, p in zip(lat, lon, found) if box[1] <= a <= box[3] and box[0] <= o <= box[2]]


def usual(rows: list, scene: dict, earlier: list) -> None:
    """
    Add `was` and `was_gap` to each pin: how bright that exact spot usually is in band 12, and by how much band 12
    usually beats band 11 there. Each is the median of its last LOOKS clear images.
    A shiny roof is bright every time; ground that is on fire was not. None when there is no clear earlier look.
    """
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window

    if not rows:
        return
    t = datetime.fromisoformat(scene["time"])
    tile = scene["id"].split("_")[1]
    past = [s for s in sorted(earlier, key=lambda s: s["time"], reverse=True) if s["id"].split("_")[1] == tile
            and s["time"][:10] < scene["time"][:10] and t - datetime.fromisoformat(s["time"]) <= timedelta(days=LOOK_DAYS)][:MAX_LOOKS]

    def look(s):
        got = []
        with rasterio.Env(**GDAL), rasterio.open(s["scl"]) as c, rasterio.open(s["swir22"]) as b, \
                rasterio.open(s["swir16"]) as a:
            xs, ys = transform("EPSG:4326", b.crs, [p["lon"] for p in rows], [p["lat"] for p in rows])
            for x, y in zip(xs, ys):
                r, k = b.index(x, y)
                w = Window(k - 1, r - 1, 3, 3)
                sky, v, u = (f.read(1, window=w).astype("int32") for f in (c, b, a))
                got.append((int(v.max()), int((v - u).max())) if v.size and v.min() > 0 and not (set(sky.ravel().tolist()) & {0, 1, *pins.CLOUD}) else None)
        return got

    with ThreadPoolExecutor(MAX_LOOKS) as ex:
        looks = list(ex.map(look, past))
    for i, p in enumerate(rows):
        seen = [g[i] for g in looks if g[i] is not None][:LOOKS]
        p["was"], p["was_gap"] = (int(median(x)) for x in zip(*seen)) if seen else (None, None)


def merge(rows: list, km=0.06) -> list:
    """Tiles overlap: the same fire on the same day is one pin."""
    out = []
    for p in sorted(rows, key=lambda p: (p["time"][:10], -p["excess"])):
        if not any(q["time"][:10] == p["time"][:10] and abs(q["lat"] - p["lat"]) < km / 111 and abs(q["lon"] - p["lon"]) < km / 97
                   for q in out[-400:]):
            out.append(p)
    return out


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        return {"done": dict(s["done"]), "pins": list(s["pins"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {"done": {}, "pins": []}


def scan(path: str, start: str, end: str, limit=None, workers=2, seconds=None) -> dict:
    """Read images not read before, newest first. One bad image is retried next time, not fatal."""
    state = load(path)
    first = (datetime.fromisoformat(start) - timedelta(days=LOOK_DAYS)).date().isoformat()
    known = scenes(first, end)
    todo = [s for s in reversed(known) if s["time"][:10] >= start and s["id"] not in state["done"]][:limit]
    began = datetime.now(timezone.utc)

    def one(s):
        if seconds and datetime.now(timezone.utc) - began > timedelta(seconds=seconds):
            return s, None
        try:
            hot = [p for p in read(s) if pins.is_hot(p)]
            usual(hot, s, known)
            return s, hot
        except Exception as e:                                # rasterio raises its own family of errors
            logger.warning(f"image {s['id']} skipped: {type(e).__name__}")
            return s, None

    with ThreadPoolExecutor(workers) as ex:
        for s, got in ex.map(one, todo):
            if got is None:
                continue
            state["done"][s["id"]] = s["time"]
            state["pins"] += got
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(state, f)
            os.replace(path + ".tmp", path)
            logger.info(f"{s['id']}: {len(got)} pins")
    return state


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    s = scan(sys.argv[1], sys.argv[2], sys.argv[3])
    print(len(s["done"]), "images,", len(merge(s["pins"])), "pins")
