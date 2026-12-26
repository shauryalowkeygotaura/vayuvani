"""
A year of satellite heat inside the station area, and what the map shows there.

    doppler run -- python -m attribution.ingest.heat     # rebuild the snapshot

The snapshot (fixtures/heat_ncr.json) is built by hand or by CI once in a while.
The hourly run only reads it and adds the newer detections already in
fire_points, so it never waits on FIRMS history, Nominatim or Overpass.
"""

import csv
import io
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from .. import http
from ..engine import places
from ..config import STATE_DIR
from . import firms
from .landuse import ENDPOINTS

logger = logging.getLogger(__name__)

PATH = os.path.join(os.path.dirname(__file__), "fixtures", "heat_ncr.json")
BOX = (76.7, 28.15, 77.7, 29.0)
SATELLITES = ("VIIRS_SNPP", "VIIRS_NOAA20")      # the two the 2022 to 2025 test used
WINDOW_DAYS = 365
STEP = 5
NOMINATIM = "https://nominatim.openstreetmap.org"
STATES = {"Delhi": "Delhi, India", "Uttar Pradesh": "Uttar Pradesh, India", "Haryana": "Haryana, India"}


def usable(f: dict) -> bool:
    return (str(f.get("source", "")).startswith(SATELLITES) and f.get("confidence") != "low"
            and BOX[1] <= float(f["latitude"]) <= BOX[3] and BOX[0] <= float(f["longitude"]) <= BOX[2])


def _time(v) -> datetime:
    t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def snapshot(path: Optional[str] = None) -> dict:
    with open(path or PATH, encoding="utf-8") as f:
        return json.load(f)


def detections(snap: dict, live: list[dict], now: datetime) -> list[dict]:
    """The last WINDOW_DAYS of usable detections, snapshot plus fire_points, each once."""
    rows = [dict(zip(("latitude", "longitude", "acq_time", "frp", "daynight"), r)) for r in snap["detections"]]
    out = {}
    for f in rows + [f for f in live if usable(f)]:
        t = _time(f["acq_time"])
        if now - timedelta(days=WINDOW_DAYS) <= t <= now:
            key = (round(float(f["latitude"]), 3), round(float(f["longitude"]), 3), t.strftime("%Y%m%d%H"))
            out[key] = {"latitude": float(f["latitude"]), "longitude": float(f["longitude"]), "acq_time": t,
                        "frp": f.get("frp"), "daynight": f.get("daynight")}
    return list(out.values())


def _inside(lat: float, lon: float, ring: list) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def state_of(lat: float, lon: float, snap: dict) -> Optional[str]:
    return next((s for s, rings in snap["states"].items() if any(_inside(lat, lon, r) for r in rings)), None)


def about(lat: float, lon: float, snap: dict) -> dict:
    """What the map listed there when the snapshot was built ({} for a new place)."""
    near = [(firms.haversine_km(lat, lon, a["lat"], a["lon"]), a) for a in snap["about"]]
    d, a = min(near, key=lambda x: x[0], default=(9, {}))
    return a if d <= places.PLACE_KM else {}


def _available(key: str) -> dict:
    text = http.get_text(f"https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/{key}/ALL")
    return {r["data_id"]: (date.fromisoformat(r["min_date"]), date.fromisoformat(r["max_date"]))
            for r in csv.DictReader(io.StringIO(text))}


def _history(today: date) -> list[dict]:
    have = _available(os.environ["FIRMS_MAP_KEY"].strip())
    jobs = []
    for sat in SATELLITES:
        d, sp_end = today - timedelta(days=WINDOW_DAYS), have[f"{sat}_SP"][1]
        while d <= today:
            src = f"{sat}_SP" if d <= sp_end else f"{sat}_NRT"
            last = min(d + timedelta(days=STEP - 1), today, sp_end if d <= sp_end else today)
            if src.endswith("NRT") and d < have[src][0]:
                raise SystemExit(f"FIRMS gap: {sat} has no data for {d}")
            jobs.append(((last - d).days + 1, d.isoformat(), (src,), BOX, None, True))
            d = last + timedelta(days=1)
    with ThreadPoolExecutor(4) as ex:
        return [f for rows in ex.map(lambda j: _kept(f"{j[2][0]}_{j[1]}_{j[0]}", lambda: firms.fetch(*j)), jobs)
                for f in rows if usable(f)]


def _kept(name: str, get):
    """Each finished answer stays on disk for the day, so an interrupted build resumes."""
    d = os.path.join(STATE_DIR, "heat", datetime.now(timezone.utc).strftime("%Y%m%d"))
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name + ".json")
    if not os.path.exists(p):
        got = json.dumps(get(), default=str)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(got)
        os.replace(p + ".tmp", p)
    with open(p, encoding="utf-8") as f:
        rows = json.load(f)
    if isinstance(rows, list):
        for r in rows:
            if isinstance(r, dict) and "acq_time" in r:
                r["acq_time"] = _time(r["acq_time"])
    return rows


def _overpass(q: str) -> list[dict]:
    last = None
    for url in ENDPOINTS:
        try:
            return http.post_json(url, data={"data": q}, timeout=200, retries=1).get("elements", [])
        except http.ExternalError as e:       # a busy mirror answers 429; the next one may not
            last = e
    raise http.BadResponse(f"all Overpass endpoints failed: {last}")


def _states() -> dict:
    out = {}
    for name, q in STATES.items():
        r = http.get_json(f"{NOMINATIM}/search", params={"q": q, "format": "jsonv2", "polygon_geojson": 1,
                                                          "polygon_threshold": 0.002, "limit": 1}, timeout=60)
        g = r[0]["geojson"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        out[name] = [[[round(x, 4), round(y, 4)] for x, y in p[0]] for p in polys if len(p[0]) > 3]
        time.sleep(1.1)
    return out


def _area(p: dict) -> dict:
    r = http.get_json(f"{NOMINATIM}/reverse", params={"lat": p["lat"], "lon": p["lon"], "format": "jsonv2",
                                                       "zoom": 16, "accept-language": "en"}, timeout=30)
    time.sleep(1.1)                           # Nominatim allows one request a second
    adr = r.get("address") or {}
    return {"area": next((adr[k] for k in ("neighbourhood", "suburb", "village", "hamlet", "town", "city_district", "city")
                          if adr.get(k)), None),
            "district": adr.get("state_district") or adr.get("county")}


def _on_map(pl: list[dict]) -> list[list[dict]]:
    """Landuse and works within 300 m of each place, in one Overpass call. "out count" ends each place's block."""
    q = "[out:json][timeout:180];"
    for p in pl:
        at = f"(around:300,{float(p['lat']):.5f},{float(p['lon']):.5f})"
        q += (f'(wr{at}[landuse~"^(industrial|landfill|farmland|quarry)$"];'
              f'nwr{at}[man_made~"^(works|kiln|chimney)$"];nwr{at}[industrial];nwr{at}[power=plant];'
              f'nwr{at}[amenity~"^(waste_transfer_station|crematorium|recycling)$"];);out tags 20;out count;')
    blocks, cur = [], []
    for x in _overpass(q):
        t = x.get("tags") or {}
        if x.get("type") == "count":
            blocks.append([{"type": k, "name": n} for k, n in sorted(set(cur), key=lambda y: (y[1] is None, str(y)))][:6])
            cur = []
        else:
            kind = (t.get("man_made") if t.get("man_made") in ("works", "kiln", "chimney") else None) or (
                "plant" if t.get("power") == "plant" else None) or t.get("amenity") or t.get("landuse") or "industrial"
            cur.append((kind, t.get("name:en") or t.get("name")))
    if len(blocks) != len(pl):
        raise http.BadResponse(f"Overpass: {len(blocks)} blocks for {len(pl)} places")
    return blocks


def build(today: Optional[date] = None) -> dict:
    today = today or datetime.now(timezone.utc).date()
    rows = _history(today)
    pl = places.group(rows)
    logger.info(f"{len(rows)} detections, {len(pl)} repeat places")
    areas = [_kept(f"area_{p['lat']}_{p['lon']}", lambda: _area(p)) for p in pl]
    listed = _kept("map", lambda: _on_map(pl))
    return {"built": today.isoformat(), "source": "NASA FIRMS VIIRS 375 m; map data (c) OpenStreetMap contributors, ODbL",
            "states": _kept("states", _states),
            "about": [{"lat": p["lat"], "lon": p["lon"], **a, "map": m} for p, a, m in zip(pl, areas, listed)],
            "detections": sorted([f["latitude"], f["longitude"], f["acq_time"].strftime("%Y-%m-%dT%H:%M:%S+00:00"),
                                  f["frp"], f["daynight"]] for f in rows)}


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    snap = build()
    if len(snap["detections"]) < 300 or not snap["about"]:
        raise SystemExit("too few detections: snapshot not replaced")
    with open(PATH + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(snap, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(PATH + ".tmp", PATH)


if __name__ == "__main__":
    main()
