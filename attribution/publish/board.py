"""
Public report board -> public/data/reports.json (NEXT.md step 11, the primary
reporting channel). public/reports.html renders it.

One card per medium/high-confidence spike whose LOCAL source has an owning
agency, plus one per citizen-report cluster. A card says "please inspect": the
engine reads station chemistry and wind and cannot identify an emitter, so
named map sites are places of the right type nearby, never the accused.

Status comes from the data, not from an agency:
    repeated  the same source class spiked at the same station on 2+ days in 14
    quiet     no repeat for 7 days while the station kept measuring
    open      anything else
"quiet" is not "resolved": air clears for weather reasons too.

Privacy: a citizen card carries type, a location rounded to about 1 km, and
counts. Never descriptions, places as typed, numbers or ids of callers.
"""

import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional

import pandas as pd

from reporting.agencies import NOT_ROUTABLE, agencies_for, routing_source

from ..labels import LABELS_EN, LABELS_HI

WINDOW_DAYS = 28
REPEAT_DAYS = 14
QUIET_DAYS = 7

LOOK_FOR_EN = {
    "traffic": "Queues at signals, idling trucks or buses, diesel generators, vehicles with visible smoke.",
    "biomass_burning": "Open waste or leaf fires, landfill smoke, coal or wood tandoors, night heating fires.",
    "industry": "Stack smoke, furnaces or boilers on coal, furnace oil or pet coke, units running at night.",
    "dust": "Uncovered soil or debris, construction without nets or water spray, unswept broken roads.",
}
LOOK_FOR_HI = {
    "traffic": "सिग्नल पर जाम, खड़े चालू ट्रक या बसें, डीज़ल जनरेटर, धुआं छोड़ती गाड़ियां।",
    "biomass_burning": "कचरे या पत्तों की आग, लैंडफिल का धुआं, कोयले या लकड़ी के तंदूर, रात के अलाव।",
    "industry": "चिमनी का धुआं, कोयला या पेट कोक जलाती भट्ठियां और बॉयलर, रात में चलती इकाइयां।",
    "dust": "बिना ढकी मिट्टी या मलबा, बिना जाली या पानी के निर्माण, टूटी और बिना साफ़ की सड़कें।",
}


def _obj(v):
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return {}
    return v if isinstance(v, dict) else {}


def _t(v) -> pd.Timestamp:
    t = pd.Timestamp(str(v))
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def _ist_day(t: pd.Timestamp):
    return t.tz_convert("Asia/Kolkata").date()


def _list(v) -> list:
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return []
    return v if isinstance(v, list) else []


def eligible(rec: dict) -> bool:
    src = routing_source(rec)
    return (rec.get("confidence") in ("medium", "high") and not rec.get("synthetic")
            and src not in NOT_ROUTABLE and bool(agencies_for(src)))


def spike_card(rec: dict) -> dict:
    src = routing_source(rec)
    cause, ev = _obj(rec.get("cause")), _obj(rec.get("evidence"))
    local = cause.get("local") or {}
    hourly = [{"t": h["hour"], "v": h.get("pm25"), "b": h.get("base_pm25")}
              for h in ev.get("hourly") or [] if h.get("pm25") is not None]
    return {
        "id": rec["id"], "kind": "spike", "station_id": rec["station_id"], "place": rec["station_name"],
        "lat": rec.get("latitude"), "lon": rec.get("longitude"),
        "start": _t(rec["window_start"]).isoformat(), "end": _t(rec["window_end"]).isoformat(),
        "source": src, "agency": agencies_for(src, rec["station_name"])[0], "confidence": rec["confidence"],
        "peak": rec.get("peak_pm25"), "usual": rec.get("baseline_pm25"),
        "sector": rec.get("sector"),
        "sites": [{k: c.get(k) for k in ("name", "type", "km", "lat", "lon")}
                  for c in (local.get("candidates") or [])[:3]],
        "hourly": hourly[:48],
    }


def citizen_card(row: dict) -> Optional[dict]:
    src = row.get("top_source")
    if row.get("kind") != "citizen" or not agencies_for(src) or row.get("latitude") is None:
        return None
    start = _t(row.get("window_start") or row.get("created_at")).isoformat()
    lat, lon = round(float(row["latitude"]), 2), round(float(row["longitude"]), 2)
    return {"id": row["attribution_id"], "kind": "citizen", "station_id": None,
            "place": f"Near {lat:.2f}, {lon:.2f}", "lat": lat, "lon": lon, "start": start, "end": start,
            "source": src, "agency": (_list(row.get("agencies")) or agencies_for(src))[0], "confidence": row.get("confidence") or "medium",
            "peak": None, "usual": None, "sector": None, "sites": [], "hourly": []}


def set_status(cards: list[dict], last_seen: dict[str, pd.Timestamp]) -> None:
    """Adds status and repeat_days. last_seen: newest measured hour per station."""
    by_key = defaultdict(list)
    for c in cards:
        if c["kind"] == "spike":
            by_key[(c["station_id"], c["source"])].append(c)
    for c in cards:
        c["status"], c["repeat_days"] = "open", 1
    for (sid, _), group in by_key.items():
        ends = [_t(c["end"]) for c in group]
        newest = max(ends)
        # Quiet needs proof of measurement: a dead station is not a clean one.
        quiet = sid in last_seen and last_seen[sid] - newest >= pd.Timedelta(days=QUIET_DAYS)
        for c, end in zip(group, ends):
            days = {_ist_day(_t(o["start"])) for o, e in zip(group, ends)
                    if abs(end - e) <= pd.Timedelta(days=REPEAT_DAYS)}
            c["repeat_days"] = len(days)
            c["status"] = "quiet" if quiet else "repeated" if len(days) >= 2 else "open"


def covered(obs: pd.DataFrame, as_of: pd.Timestamp) -> bool:
    """Was the week before measured? Under 5 of its 7 days with data, a count would mislead."""
    if obs.empty or "pm25" not in obs:
        return False
    pm = obs.dropna(subset=["pm25"])
    age = as_of - pm["hour"]
    pm = pm.loc[(age >= pd.Timedelta(days=7)) & (age < pd.Timedelta(days=14))]
    per_day = pm.groupby(pm["hour"].dt.floor("D")).size()
    return bool((per_day >= 0.5 * 24 * max(1, pm["station_id"].nunique())).sum() >= 5)


def weekly(cards: list[dict], as_of: pd.Timestamp, prev_ok: bool = True) -> list[dict]:
    """Per agency: this week, last week (None if it was not measured), and the stations that keep coming back."""
    out = []
    for agency in sorted({c["agency"] for c in cards}):
        mine = [c for c in cards if c["agency"] == agency]
        age = [as_of - _t(c["end"]) for c in mine]
        week = [c for c, a in zip(mine, age) if a < pd.Timedelta(days=7)]
        prev = sum(pd.Timedelta(days=7) <= a < pd.Timedelta(days=14) for a in age)
        spots: dict[str, set] = defaultdict(set)
        for c in week:
            spots[c["place"]].add(_ist_day(_t(c["start"])))
        top = sorted(((p, len(d)) for p, d in spots.items() if len(d) > 1), key=lambda x: (-x[1], x[0]))
        out.append({"agency": agency, "week": len(week), "previous_week": prev if prev_ok else None,
                    "repeat_places": [{"place": p, "days": n} for p, n in top[:3]]})
    return sorted(out, key=lambda a: -a["week"])


def build(records: list[dict], queue: list[dict], obs: pd.DataFrame, now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(timezone.utc)
    since = pd.Timestamp(now) - timedelta(days=WINDOW_DAYS)
    cards = [spike_card(r) for r in records if eligible(r)]
    cards += [c for c in map(citizen_card, queue) if c]
    cards = [c for c in cards if _t(c["end"]) >= since]
    last_seen = (obs.dropna(subset=["pm25"]).groupby("station_id")["hour"].max().to_dict()
                 if not obs.empty and "pm25" in obs else {})
    set_status(cards, last_seen)
    cards.sort(key=lambda c: (c["end"], c["id"]), reverse=True)
    # Weeks run back from the newest data, so an outage does not read as a clean week.
    as_of = min(pd.Timestamp(now), max(last_seen.values())) if last_seen else pd.Timestamp(now)
    return {
        "generated_at": now.isoformat(), "as_of": as_of.isoformat(), "window_days": WINDOW_DAYS,
        "agencies": weekly(cards, as_of, covered(obs, as_of)),
        "sources": {k: {"en": LABELS_EN[k], "hi": LABELS_HI[k], "look_en": LOOK_FOR_EN[k],
                        "look_hi": LOOK_FOR_HI[k]} for k in LOOK_FOR_EN},
        "cards": cards,
    }
