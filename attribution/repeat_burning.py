"""
Ranked list of places where satellites keep detecting burning, one evidence record per place.

    python -m attribution.repeat_burning [--fires .kaun_state/sites/fires.pkl]

Needs no key: committed VIIRS and Sentinel-2 snapshots, the older fires file from validation/site_data.py,
OpenStreetMap (Overpass) and Earth Search. Writes docs/repeat-burning.json and docs/repeat-burning.md.
A record says what was detected and where. It names no company and links no place to a station's reading.
"""

import argparse
import json
import pickle
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import requests

from reporting.agencies import PRIMARY_AGENCY

from .engine import pins, places
from .ingest import heat
from .ingest.firms import haversine_km

OUT = Path(__file__).parent.parent / "docs"
PINS = Path(heat.PATH).with_name("pins_ncr.json")
AGENT = {"User-Agent": "air-quality-study/1.0"}
STAC = "https://earth-search.aws.element84.com/v1"
NEAR_KM, AGAIN_DAYS, MIN_YEARS = 0.75, 3, 2       # the distance and day count that SITES_REPORT.md tested
FOLD_KM = 1.0                                     # closer than this to a higher place: same entry
BORDER_KM = 1.0
PIN_KM = 0.5
RULE = ("1) most full years (December to November) with burning on 3 or more days within 750 m, 2) most such days in the last 12 months, "
        "3) most such days in all years, 4) south to north")
PROCESS = {"works", "kiln", "chimney", "plant", "industrial"}
BOARDS = {"Haryana": "HSPCB", "Uttar Pradesh": "UPPCB", "Rajasthan": "RSPCB"}
DISTRICTS = {"Jhajjar": "Haryana", "Faridabad": "Haryana", "Sonipat": "Haryana", "Gurgaon": "Haryana", "Gurugram": "Haryana",
             "Rohtak": "Haryana", "Palwal": "Haryana", "Nuh": "Haryana", "Hapur": "Uttar Pradesh",
             "Ghaziabad": "Uttar Pradesh", "Gautam Buddha Nagar": "Uttar Pradesh", "Baghpat": "Uttar Pradesh",
             "Meerut": "Uttar Pradesh", "Bulandshahr": "Uttar Pradesh", "Khairthal-Tijara": "Rajasthan", "Alwar": "Rajasthan"}
AREA_NAME = re.compile(r"\b(industrial (area|estate)|udyog|nagar|sector|phase|landfill|dumping|sanitary)\b", re.I)
COMPANY = re.compile(r"\b(ltd|limited|pvt|private|llp|inc|corp\w*|compan\w+|industries|enterprises?|engineers|group|"
                     r"& sons|works|mills?|traders|products)\b", re.I)


def rank(rows: list[dict]) -> list[dict]:
    """RULE. Drops places without MIN_YEARS and folds near neighbours into the higher one."""
    out = []
    for r in sorted(rows, key=lambda r: (-r["years_burning"], -r["days_last_12_months"], -r["days_total"], r["lat"], r["lon"])):
        if r["years_burning"] < MIN_YEARS:
            continue
        host = next((o for o in out if haversine_km(o["lat"], o["lon"], r["lat"], r["lon"]) < FOLD_KM), None)
        if host:
            host["also"].append([r["lat"], r["lon"]])
        else:
            out.append({"rank": len(out) + 1, **r, "also": []})
    return out


def border_km(lat: float, lon: float, states: dict) -> float:
    """Distance to the nearest state outline in the snapshot."""
    p, best = places._xy([lat], [lon])[0], 9e9
    for rings in states.values():
        for ring in rings:
            a = places._xy([y for _, y in ring], [x for x, _ in ring])
            d = np.roll(a, -1, 0) - a
            t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
            best = min(best, float(np.hypot(*(a + t[:, None] * d - p).T).min()))
    return best


def jurisdiction(lat: float, lon: float, district, process: bool, snap: dict) -> dict:
    """Who would act on it, by location. Same routing as reporting/agencies.py."""
    inside = heat.state_of(lat, lon, snap)
    named = DISTRICTS.get(district or "") or ("Delhi" if "Delhi" in (district or "") else None)
    state, doubts = inside or named, []
    if state is None:
        return {"state": None, "agency": None, "uncertain": ["state not found"]}
    if inside and named and inside != named:
        doubts.append(f"outline says {inside}, address says {named}")
    km = border_km(lat, lon, snap["states"])
    if km < BORDER_KM:
        doubts.append(f"state border {km:.1f} km away")
    if state != "Delhi":
        return {"state": state, "agency": BOARDS.get(state), "uncertain": doubts}
    doubts.append("inside Delhi, NDMC, Cantonment, DDA or DSIIDC may hold the land instead")
    return {"state": state, "agency": PRIMARY_AGENCY["industry" if process else "biomass_burning"], "uncertain": doubts}


def safe_name(name):
    """Names of areas pass. A company name never does."""
    return name if name and AREA_NAME.search(name) and not COMPANY.search(name) else None


def year_of(day: str) -> str:
    """December to November, as in SITES_REPORT.md."""
    y = int(day[:4]) + (day[5:7] == "12")
    return f"Dec {y - 1} to Nov {y}"


def count(lat: float, lon: float, fires: list[dict], since: str, full: int) -> dict:
    """full: the last December to November year that has ended; a part year never adds to years_burning."""
    # Dates are UTC, as FIRMS prints them: a pass at 1:30 am in India carries the date before.
    xy = places._xy([f["latitude"] for f in fires], [f["longitude"] for f in fires]) - places._xy([lat], [lon])
    rows = [fires[i] for i in np.flatnonzero(np.hypot(*xy.T) <= NEAR_KM)]
    day = lambda f: f["acq_time"].strftime("%Y-%m-%d")
    days = sorted({day(f) for f in rows})
    years = Counter(year_of(d) for d in days)
    night, light = ({day(f) for f in rows if f.get("daynight") == k} for k in "ND")
    months = Counter(d[5:7] for d in days)
    return {"years_burning": sum(n >= AGAIN_DAYS for y, n in years.items() if int(y[-4:]) <= full), "days_last_12_months": sum(d >= since for d in days),
            "days_total": len(days), "days_by_year": dict(sorted(years.items(), key=lambda x: x[0][-4:])),
            "days_by_month": dict(sorted(months.items())), "days_seen_at_night": len(night), "days_seen_in_daytime": len(light),
            "when": "night" if len(night) > 2 * len(light) else "day" if len(light) > 2 * len(night) else "both", "dates": days}


def overpass(q: str) -> list[dict]:
    last = None
    for url in heat.ENDPOINTS:
        try:
            r = requests.post(url, data={"data": q}, headers=AGENT, timeout=70)
            if r.status_code == 200 and "remark" not in (j := r.json()):
                return j["elements"]
            last = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            last = type(e).__name__
    raise SystemExit(f"Overpass failed: {last}")


def _kind(t: dict) -> str:
    if t.get("power") == "plant":
        return "plant"
    return t["man_made"] if t.get("man_made") in ("works", "kiln", "chimney") else t.get("amenity") or t.get("landuse") or "industrial"


def on_map(pl: list[dict]) -> list[dict]:
    """Land use within 300 m, and the nearest area with a safe name within 2 km (distance to its centre)."""
    q = "[out:json][timeout:60];"
    for p in pl:
        for m, uses in ((300, "industrial|landfill|farmland|quarry|residential|forest|orchard|meadow|construction"),
                        (2000, "industrial|landfill|quarry")):
            at = f"(around:{m},{float(p['lat']):.5f},{float(p['lon']):.5f})"
            named = "[name]" if m == 2000 else ""
            q += (f'(wr{at}[landuse~"^({uses})$"]{named};nwr{at}[man_made~"^(works|kiln|chimney)$"]{named};'
                  f'nwr{at}[power=plant]{named};nwr{at}[amenity~"^(waste_transfer_station|recycling)$"]{named};);out tags center;out count;')
    blocks = [[]]
    for x in overpass(q):
        blocks.append([]) if x["type"] == "count" else blocks[-1].append(x)
    if len(blocks) != 2 * len(pl) + 1:
        raise SystemExit("Overpass: wrong number of answers")
    out = []
    for i, p in enumerate(pl):
        named = []
        for x in blocks[2 * i + 1]:
            t, c = x.get("tags") or {}, x.get("center") or x
            if n := safe_name(t.get("name:en") or t.get("name")):
                named.append((round(haversine_km(p["lat"], p["lon"], c["lat"], c["lon"]), 1), n, _kind(t)))
        out.append({"land_use": sorted({_kind(x.get("tags") or {}) for x in blocks[2 * i]}),
                    "nearest_named": dict(zip(("km", "name", "type"), min(named))) if named else None})
    return out


def settlements() -> list[dict]:
    w, s, e, n = heat.BOX
    q = f'[out:json][timeout:60];node[place~"^(city|town|suburb|village|neighbourhood|hamlet)$"][name]({s - .05},{w - .05},{n + .05},{e + .05});out;'
    return [{"name": x["tags"].get("name:en") or x["tags"]["name"], "type": x["tags"]["place"], "lat": x["lat"], "lon": x["lon"],
             "population_tag": x["tags"].get("population")} for x in overpass(q)]


def scenes(start: date, end: date) -> list[dict]:
    """Every Sentinel-2 image of the area with under 60% cloud."""
    out = {}
    while start <= end:
        stop = min(start + timedelta(days=14), end)
        r = requests.post(f"{STAC}/search", headers=AGENT, timeout=60, json={
            "collections": ["sentinel-2-l2a"], "bbox": list(heat.BOX), "limit": 200, "query": {"eo:cloud_cover": {"lt": 60}},
            "datetime": f"{start}T00:00:00Z/{stop}T23:59:59Z", "fields": {"include": ["id", "geometry", "properties.datetime"], "exclude": ["assets", "links"]}})
        r.raise_for_status()
        fs = r.json()["features"]
        if len(fs) == 200:
            raise SystemExit("image catalogue: more than one page, shorten the step")
        for f in fs:
            if f["geometry"]["type"] == "Polygon":
                out[f["id"]] = {"id": f["id"], "date": f["properties"]["datetime"][:10], "ring": f["geometry"]["coordinates"][0]}
        start = stop + timedelta(days=1)
    return list(out.values())


def views(p: dict, sc: list[dict], pin_days: list[str]) -> list[dict]:
    """Images that show a pinned fire first, then the image closest to each of the latest heat dates (within 3 days)."""
    here = [s for s in sc if heat._inside(p["lat"], p["lon"], s["ring"])]
    out, seen = [], set()
    for d in [*reversed(pin_days), *reversed(p["dates"])]:
        gap = lambda s: abs((date.fromisoformat(s["date"]) - date.fromisoformat(d)).days)
        s = min(here, key=lambda s: (gap(s), s["id"]), default=None)
        if s and gap(s) <= 3 and s["date"] not in seen:
            seen.add(s["date"])
            out.append({"heat_date": d, "image_date": s["date"], "shows_pinned_fire": s["date"] in pin_days,
                        "record": f"{STAC}/collections/sentinel-2-l2a/items/{s['id']}",
                        "view": f"https://browser.dataspace.copernicus.eu/?zoom=15&lat={p['lat']}&lng={p['lon']}&datasetId=S2_L2A_CDAS"
                                f"&fromTime={s['date']}T00:00:00.000Z&toTime={s['date']}T23:59:59.999Z&layerId=6-SWIR"})
        if len(out) == 3:
            break
    return out


def build(fires_path: str) -> dict:
    snap = heat.snapshot()
    end = date.fromisoformat(snap["built"])
    now = [{"latitude": a, "longitude": o, "acq_time": datetime.fromisoformat(t), "frp": f, "daynight": d}
           for a, o, t, f, d in snap["detections"]]
    first = min(f["acq_time"] for f in now)
    old = [f for f in pickle.loads(Path(fires_path).read_bytes())["ncr"] if f["confidence"] != "low" and f["acq_time"] < first]
    since = first.strftime("%Y-%m-%d")
    rows = [{"lat": p["lat"], "lon": p["lon"], **count(p["lat"], p["lon"], old + now, since, end.year - 1 + (end.month == 12))} for p in places.group(now)]
    ranked = rank(rows)
    spots = [p for p in json.loads(PINS.read_text(encoding="utf-8"))["pins"] if pins.is_fire(p)]
    towns, sc = settlements(), scenes(first.date(), end)
    for p, m in zip(ranked, on_map(ranked)):
        about = heat.about(p["lat"], p["lon"], snap)
        close = [q for q in spots if haversine_km(p["lat"], p["lon"], q["lat"], q["lon"]) <= PIN_KM]
        process = bool(PROCESS & set(m["land_use"]))
        km = sorted((haversine_km(p["lat"], p["lon"], t["lat"], t["lon"]), i) for i, t in enumerate(towns))
        doubts = []
        if process:
            doubts.append("industry is mapped within 300 m: the heat may be a furnace, kiln or stack, not open burning")
        if not close:
            doubts.append("no Sentinel-2 fire pin here, so the position is the centre of 375 m pixels")
        if not m["land_use"]:
            doubts.append("nothing mapped within 300 m")
        j = jurisdiction(p["lat"], p["lon"], about.get("district"), process, snap)
        p.update(m, area=about.get("area"), district=about.get("district"),
                 statement=f"{'Heat (possibly industrial)' if process else 'Burning'} was detected here on {p['days_total']} dates, "
                           f"{p['dates'][0]} to {p['dates'][-1]}.",
                 exact_fires=[{"lat": q["lat"], "lon": q["lon"], "date": q["time"][:10]} for q in close],
                 jurisdiction={k: j[k] for k in ("state", "agency")}, uncertain=doubts + j["uncertain"],
                 people_nearby={"nearest": {**{k: towns[km[0][1]][k] for k in ("name", "type", "population_tag")}, "km": round(km[0][0], 1)},
                                "named_settlements_within_3_km": sum(d <= 3 for d, _ in km)},
                 heat_map=f"https://firms.modaps.eosdis.nasa.gov/map/#d:{p['dates'][-1]};@{p['lon']},{p['lat']},14.0z",
                 images=views(p, sc, sorted({q["time"][:10] for q in close})))
    return {"built_from": f"VIIRS heat {min(f['acq_time'] for f in old):%Y-%m-%d} to {snap['built']}", "last_12_months_from": since,
            "gap": f"no data between {max(f['acq_time'] for f in old):%Y-%m-%d} and {since}", "rule": RULE, "source": snap["source"],
            "places_tested": len(rows), "not_repeating": sum(r["years_burning"] < MIN_YEARS for r in rows), "places": ranked}


def table(d: dict) -> str:
    cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
    L = ["# Places where burning keeps being detected", "",
         f"{d['built_from']}, {d['gap']}. {len(d['places'])} entries from {d['places_tested']} places; "
         f"{d['not_repeating']} did not repeat, the rest sit within {FOLD_KM:g} km of a higher entry.", "",
         f"**Rank rule:** {d['rule']}.", "",
         "**What a row means:** burning was detected here on these dates. It does not say who lit it, and it does not say this place",
         "caused any station's reading: that was tested and failed ([SITES_REPORT](../attribution/validation/SITES_REPORT.md)).",
         "\"Heat?\" marks places with industry mapped within 300 m, where the heat may be a furnace or stack.",
         "The agency follows from location only. Links to images, every date and every doubt: [repeat-burning.json](repeat-burning.json).", "",
         "| # | Place | Coordinates | Years | Days, last 12 months | Days, all | Top months | Seen | What | Mapped within 300 m | Nearest named area (to centre) | Agency | Nearest settlement | Exact fires | Look |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in d["places"]:
        top = sorted(p["days_by_month"].items(), key=lambda x: -x[1])[:3]
        n, j, t = p["nearest_named"], p["jurisdiction"], p["people_nearby"]["nearest"]
        border = any("border" in u or "outline" in u for u in p["uncertain"])
        look = [f"[heat]({p['heat_map']})"] + [f"[{i['image_date']}{' fire' if i['shows_pinned_fire'] else ''}]({i['view']})" for i in p["images"][:1]]
        L.append("| " + " | ".join(map(cell, (
            p["rank"], ", ".join(x for x in (p["area"], p["district"]) if x) or "unnamed", f"{p['lat']}, {p['lon']}", p["years_burning"],
            p["days_last_12_months"], p["days_total"], ", ".join(date(2000, int(m), 1).strftime("%b") for m, _ in top), p["when"],
            "Heat?" if PROCESS & set(p["land_use"]) else "Burning", ", ".join(p["land_use"]) or "nothing mapped",
            f"{n['name']} ({n['type']}, {n['km']} km)" if n else "none in 2 km", f"{j['agency'] or 'unknown'}{' (near border, check)' if border else ''}",
            f"{t['name']}, {t['km']} km", len(p["exact_fires"]) or "none", " ".join(look)))) + " |")
    return "\n".join(L + ["", "Map data (c) OpenStreetMap contributors, ODbL. Heat: NASA FIRMS VIIRS. Images: Copernicus Sentinel-2.", ""])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--fires", default=".kaun_state/sites/fires.pkl")
    d = build(a.parse_args().fires)
    (OUT / "repeat-burning.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (OUT / "repeat-burning.md").write_text(table(d), encoding="utf-8", newline="\n")
    print(len(d["places"]), "places")


if __name__ == "__main__":
    main()
