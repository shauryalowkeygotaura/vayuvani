"""
Factories over their own limit -> public/data/stacks.json, and reports made from them.

The numbers are the boards' own (ingest/stacks.py). A factory is listed as over its limit only when the
same chimney was over in MIN_OVER separate hours of the last day and in most of its readings. Readings
that never change, or are absurdly high, point to a faulty monitor and are left out. The units run these
monitors themselves, so a listed breach is a reason to inspect, not proof of an offence.
"""

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from ..config import STATE_DIR
from ..ingest import stacks as source

logger = logging.getLogger(__name__)

MIN_OVER = 3
FAULT_TIMES = 20             # this many times the limit is a broken monitor
STUCK = 4                    # this many readings in a row with one value is a stuck monitor
SILENT_DAYS, GONE_DAYS = 7, 180
REPORT_EVERY_DAYS = 7
PER_BOARD = 3


def refresh(now: datetime) -> dict:
    return source.refresh(os.path.join(STATE_DIR, "stacks.json"), now)


def breach(rows: list, now: datetime) -> Optional[dict]:
    """The last day of one chimney and gas, if it kept going over its limit."""
    day = [r for r in rows if r[0] >= (now - timedelta(days=1)).isoformat() and r[2]]
    over = [r for r in day if r[1] > r[2]]
    hours = {r[0][:13] for r in over}
    if len(hours) < MIN_OVER or len(over) * 2 <= len(day) or max(r[1] for r in day) > FAULT_TIMES * day[-1][2]:
        return None
    if len({r[1] for r in day[-STUCK:]}) == 1:
        return None
    worst = max(over, key=lambda r: r[1] / r[2])
    return {"value": round(worst[1], 1), "limit": worst[2], "at": worst[0], "over": len(over), "readings": len(day)}


def build(state: dict, now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(timezone.utc)
    over, silent, live = [], [], 0
    for key, u in state["units"].items():
        base = {"id": key, "name": u["name"], "address": u["address"], "agency": u["board"],
                "source": source.BOARDS[u["board"]]["page"]}
        age = now - datetime.fromisoformat(u["last"]) if u.get("last") else None
        live += bool(age is not None and age <= timedelta(days=1))
        if age is not None and timedelta(days=SILENT_DAYS) < age <= timedelta(days=GONE_DAYS):
            silent.append({**base, "last": u["last"]})
        found = [{"gas": k.split("|")[1], **b} for k, rows in u.get("readings", {}).items() if (b := breach(rows, now))]
        if found:
            over.append({**base, "breaches": sorted(found, key=lambda b: -b["value"] / b["limit"])})
    return {"generated_at": now.isoformat(), "boards": state["boards"], "reporting": live,
            "over": sorted(over, key=lambda o: -o["breaches"][0]["value"] / o["breaches"][0]["limit"]),
            "silent": sorted(silent, key=lambda s: s["last"], reverse=True)}


def summary(f: dict) -> str:
    b = f["breaches"][0]
    at = datetime.fromisoformat(b["at"]) + timedelta(hours=5, minutes=30)
    return (f"{f['agency']}'s public monitoring page shows {f['name']} ({f['address']}) above its listed {b['gas']} limit: "
            f"{b['value']:g} against {b['limit']:g} mg/Nm3 at {at:%H:%M} on {at:%d %b %Y}, and over the limit in {b['over']} of "
            f"{b['readings']} readings seen in 24 hours. The unit runs this monitor itself. Please verify the reading and inspect.")


def enqueue(feed: dict, store, now: Optional[datetime] = None) -> list:
    """At most one report per factory a week, PER_BOARD a day. Medium confidence: a person approves each one."""
    from reporting.digest import _agencies
    from reporting.queue import APPROVE_URL

    now = now or datetime.now(timezone.utc)
    old = store.select("complaint_queue", {"kind": "eq.stack", "created_at": f"gte.{(now - timedelta(days=REPORT_EVERY_DAYS)).isoformat()}"})
    done, today, count, rows = {r["station_id"] for r in old}, (now - timedelta(days=1)).isoformat(), {}, []
    for r in old:
        if str(r["created_at"]) >= today:
            for a in _agencies(r):
                count[a] = count.get(a, 0) + 1
    for f in feed["over"]:
        if f["id"] in done or count.get(f["agency"], 0) >= PER_BOARD:
            continue
        count[f["agency"]] = count.get(f["agency"], 0) + 1
        text = summary(f)
        rows.append({"attribution_id": hashlib.sha1(f"stack|{f['id']}|{now:%Y-%m-%d}".encode()).hexdigest()[:16],
                     "station_id": f["id"], "kind": "stack", "agencies": [f["agency"]], "top_source": "industry",
                     "confidence": "medium", "window_start": f["breaches"][0]["at"], "summary": text,
                     "evidence_md": f"{text}\n\nSource: {f['source']}\n", "status": "pending",
                     "approve_url": APPROVE_URL, "created_at": now.isoformat()})
    if rows:
        store.upsert("complaint_queue", rows)
    logger.info(f"Chimneys: {feed['reporting']} reporting, {len(feed['over'])} over limit, {len(feed['silent'])} silent, {len(rows)} new reports")
    return rows
