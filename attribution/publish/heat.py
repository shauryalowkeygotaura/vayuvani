"""
Places that keep burning -> public/data/heat.json, and the reports made from them.

A place here is a spot the VIIRS satellites saw heat at on 5 or more separate
days in a year. On years never used to build the rule, 23 of 28 such places
burned again the next year, against 7% of spots 3 km away
(attribution/validation/SITES_REPORT.md). That proves heat at a point on named
dates. It does not show what burned, who lit it, or that a law was broken.
"""

import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from ..engine import places
from ..ingest import heat
from ..ingest.firms import haversine_km

logger = logging.getLogger(__name__)

SAME_SPOT_KM = 0.8        # one big fire scatters into neighbouring pixels: list the busiest spot only
ACTIVE_HOURS = 48
REPORT_EVERY_DAYS = 7
BOARDS = {"Uttar Pradesh": "UPPCB", "Haryana": "HSPCB"}
FACTORY = {"industrial", "works", "kiln", "chimney", "brickyard", "quarry", "recycling"}
# Heat is normal and expected here: shown on the page, never reported.
EXPECTED = {"crematorium", "plant"}


def _source(kinds: set) -> str:
    return "industry" if kinds & FACTORY and "landfill" not in kinds else "biomass_burning"


def build(snap: dict, live: list[dict], now: Optional[datetime] = None) -> dict:
    from reporting.agencies import agencies_for

    now = now or datetime.now(timezone.utc)
    out = []
    for p in places.group(heat.detections(snap, live, now)):
        if any(haversine_km(p["lat"], p["lon"], o["lat"], o["lon"]) < SAME_SPOT_KM for o in out):
            continue
        info = heat.about(p["lat"], p["lon"], snap)
        state = heat.state_of(p["lat"], p["lon"], snap)
        kinds = {m["type"] for m in info.get("map", [])}
        src = _source(kinds)
        agency = agencies_for(src)[0] if state == "Delhi" else BOARDS.get(state)
        out.append({"id": hashlib.sha1(f"heat|{p['lat']}|{p['lon']}".encode()).hexdigest()[:16],
                    "lat": p["lat"], "lon": p["lon"], "area": info.get("area"), "district": info.get("district"),
                    "state": state, "map": info.get("map", []), "source": src, "agency": agency,
                    "days": len(p["days"]), "nights": p["night_days"], "dates": p["dates"][-10:],
                    "last": p["last"], "max_frp_mw": p["max_frp_mw"],
                    "active": now - datetime.fromisoformat(p["last"]) <= timedelta(hours=ACTIVE_HOURS),
                    "expected": bool(kinds & EXPECTED)})
    return {"generated_at": now.isoformat(), "window_days": heat.WINDOW_DAYS, "min_days": places.MIN_DAYS,
            "places": out}


def where(p: dict) -> str:
    return ", ".join(x for x in (p["area"], p["district"], p["state"]) if x) or "Delhi NCR"


def summary(p: dict) -> str:
    named = [m["name"] for m in p["map"] if m["name"]][:2]
    text = (f"Satellites saw heat at {p['lat']:.5f}, {p['lon']:.5f} ({where(p)}) on {p['days']} separate days in the "
            f"past year, most recently on {p['dates'][-1]}. Each reading is accurate to about 400 m.")
    if named:
        text += f" The map lists {' and '.join(named)} within 300 m."
    return text + " Please inspect what is burning there."


def enqueue(feed: dict, store, now: Optional[datetime] = None) -> list[dict]:
    """
    One report for a repeat place that is hot again now, at most one per place a week.
    Sending stays behind every gate in reporting/digest.py.
    """
    from reporting.queue import APPROVE_URL

    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=REPORT_EVERY_DAYS)).isoformat()
    done = store.select("complaint_queue", {"kind": "eq.heat", "created_at": f"gte.{since}"})
    rows = []
    for p in feed["places"]:
        if not p["active"] or p["expected"] or not p["agency"]:
            continue
        if any(haversine_km(p["lat"], p["lon"], float(d["latitude"]), float(d["longitude"])) < 0.75 for d in done + rows):
            continue
        text = summary(p)
        rows.append({
            "attribution_id": hashlib.sha1(f"heat|{p['lat']}|{p['lon']}|{now:%Y-%m-%d}".encode()).hexdigest()[:16],
            "kind": "heat", "agencies": [p["agency"]], "top_source": p["source"], "confidence": "high",
            "latitude": p["lat"], "longitude": p["lon"], "window_start": p["last"], "summary": text,
            "evidence_md": f"{text}\n\nDays with heat: {', '.join(p['dates'])}\nStrongest: {p['max_frp_mw']} MW. "
                           f"Seen at night on {p['nights']} days.\nSource: NASA FIRMS, VIIRS 375 m.\n",
            "status": "pending", "approve_url": APPROVE_URL, "created_at": now.isoformat()})
    if rows:
        store.upsert("complaint_queue", rows)
    logger.info(f"Heat: {len(feed['places'])} repeat places, {len(rows)} new reports")
    return rows
