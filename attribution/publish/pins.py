"""
Exact fires -> public/data/pins.json, and reports made from them.

Each pin is a fire burning when a Sentinel-2 satellite passed (about 11 am), placed to about 20 m.
Rules and scores: attribution/validation/SITE_RULES.md part D and PINS_REPORT.md. A pin shows where
and when something burned. It does not show who lit it or whether it was allowed.
"""

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from .. import http
from ..config import STATE_DIR
from ..engine.pins import is_fire
from ..ingest import heat as heat_source
from ..ingest import sentinel
from ..ingest.firms import haversine_km
from .heat import BOARDS

logger = logging.getLogger(__name__)

SEED = os.path.join(os.path.dirname(sentinel.__file__), "fixtures", "pins_ncr.json")
DAYS = 60
SAME_KM = 0.06
NEAR_PLACE_KM = 0.6
REPORT_DAYS = 4              # an older fire is out: no new report
PER_AGENCY = 3               # new reports per agency per day, biggest fires first
NAMES_PER_RUN = 15
ACCURACY_M = 20


def refresh(now: datetime, limit: int = 6, seconds: int = 150) -> dict:
    """Read any new images. The first run starts from the shipped seed."""
    path = os.path.join(STATE_DIR, "pins.json")
    if not os.path.exists(path) and os.path.exists(SEED):
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(SEED, encoding="utf-8") as src, open(path, "w", encoding="utf-8") as dst:
            dst.write(src.read())
    try:
        return sentinel.scan(path, (now - timedelta(days=DAYS)).date().isoformat(), now.date().isoformat(), limit, seconds=seconds)
    except http.ExternalError as e:
        logger.warning(f"No new images: {e}")
        return sentinel.load(path)


def _name(fires: list, names: dict) -> None:
    """Village or neighbourhood for new pins; a missing name is only a missing name."""
    left = NAMES_PER_RUN
    for f in fires:
        if f["id"] not in names and left:
            left -= 1
            try:
                names[f["id"]] = heat_source._area(f)["area"]
            except http.ExternalError as e:
                logger.warning(f"Area names stopped: {e}")
                return


def build(state: dict, snap: dict, now: Optional[datetime] = None, names: Optional[dict] = None) -> dict:
    from reporting.agencies import agencies_for

    now = now or datetime.now(timezone.utc)
    since, names = (now - timedelta(days=DAYS)).isoformat(), {} if names is None else names
    rows = sentinel.merge([p for p in state["pins"] if is_fire(p) and since <= p["time"] <= now.isoformat()])
    out = []
    for p in sorted(rows, key=lambda p: p["time"], reverse=True):
        st = heat_source.state_of(p["lat"], p["lon"], snap)
        if not st:
            continue
        again = {q["time"][:10] for q in rows if haversine_km(p["lat"], p["lon"], q["lat"], q["lon"]) <= SAME_KM}
        out.append({"id": hashlib.sha1(f"pin|{p['lat']}|{p['lon']}|{p['time']}".encode()).hexdigest()[:16],
                    "lat": round(p["lat"], 5), "lon": round(p["lon"], 5), "time": p["time"], "state": st,
                    "agency": agencies_for("biomass_burning")[0] if st == "Delhi" else BOARDS.get(st),
                    "area_m2": p["pixels"] * 400, "excess": p["excess"], "days_here": len(again)})
    _name(out, names)
    for f in out:
        f["area"] = names.get(f["id"])
    return {"generated_at": now.isoformat(), "days": DAYS, "accuracy_m": ACCURACY_M,
            "last_image": max(state["done"].values(), default=None), "fires": out}


def attach(heat_feed: dict, feed: dict) -> dict:
    """Give each repeat place its exact fires, newest first."""
    for p in heat_feed["places"]:
        p["exact"] = [{k: f[k] for k in ("lat", "lon", "time")} for f in feed["fires"]
                      if haversine_km(p["lat"], p["lon"], f["lat"], f["lon"]) <= NEAR_PLACE_KM][:5]
    return heat_feed


def summary(f: dict) -> str:
    t = datetime.fromisoformat(f["time"]) + timedelta(hours=5, minutes=30)
    where = ", ".join(x for x in (f.get("area"), f["state"]) if x)
    return (f"A Sentinel-2 satellite image shows an open fire at {f['lat']:.5f}, {f['lon']:.5f} ({where}) at "
            f"{t:%H:%M} on {t:%d %b %Y}. The position is accurate to about {ACCURACY_M} m. "
            "Please inspect the spot for burnt ground or waste.")


def enqueue(feed: dict, store, now: Optional[datetime] = None) -> list:
    """Fresh fires wait for a person's approval: medium confidence never sends itself (reporting/digest.py)."""
    from reporting.digest import _agencies
    from reporting.queue import APPROVE_URL

    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=REPORT_DAYS)).isoformat()
    old = store.select("complaint_queue", {"kind": "eq.pin", "created_at": f"gte.{(now - timedelta(days=DAYS)).isoformat()}"})
    done, today = {r["attribution_id"] for r in old}, (now - timedelta(days=1)).isoformat()
    count, rows = {}, []
    for r in old:
        if str(r["created_at"]) >= today:
            for a in _agencies(r):
                count[a] = count.get(a, 0) + 1
    for f in sorted(feed["fires"], key=lambda f: -f["excess"]):
        n = count.get(f["agency"], 0)
        if f["time"] < since or not f["agency"] or f["id"] in done or n >= PER_AGENCY:
            continue
        count[f["agency"]] = n + 1
        text = summary(f)
        rows.append({"attribution_id": f["id"], "kind": "pin", "agencies": [f["agency"]], "top_source": "biomass_burning",
                     "confidence": "medium", "latitude": f["lat"], "longitude": f["lon"], "window_start": f["time"],
                     "summary": text, "evidence_md": f"{text}\n\nSource: Copernicus Sentinel-2, bands 11 and 12, 20 m.\n",
                     "status": "pending", "approve_url": APPROVE_URL, "created_at": now.isoformat()})
    if rows:
        store.upsert("complaint_queue", rows)
    logger.info(f"Exact fires: {len(feed['fires'])} in {DAYS} days, {len(rows)} new reports")
    return rows
