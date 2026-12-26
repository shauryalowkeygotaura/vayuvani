"""
Factory chimney readings that the Delhi and Haryana boards publish.

Large and highly polluting units must run monitors on their own chimneys and send the readings to the
state board. Both boards show them, with each unit's limit, on a page open to anyone:
    https://dpcccems.nic.in/public      https://hspcbcems.nic.in/public
This reads the same addresses those pages read: one request an hour for Delhi, and for Haryana one list
plus a small, slow rotation. Only the fields in `_unit` are kept. The boards' answers also carry staff
names, phone numbers and camera details: never store or print a raw answer.
"""

import json
import logging
import math
import os
import time
from datetime import datetime, timedelta, timezone

from .. import http

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))
BOARDS = {
    "DPCC": {"api": "https://dpcccems.nic.in/dlcpcb-api/api/", "page": "https://dpcccems.nic.in/public", "state": "Delhi"},
    "HSPCB": {"api": "https://hspcbcems.nic.in/hrcpcb-api/api/", "page": "https://hspcbcems.nic.in/public", "state": "Haryana"},
}
NCR_REGIONS = {"Sonipat", "Faridabad", "Ballabhgarh", "Bahadurgarh", "Gurgaon North", "Gurgaon South", "Palwal"}
CHIMNEY = {"pm": "PM", "spm": "PM", "dust": "PM", "so2": "SO2", "sox": "SO2", "nox": "NOx", "co": "CO", "hcl": "HCl", "hf": "HF"}
OUTDOOR = {"pm 10", "pm10", "pm 2.5", "pm2.5"}     # a unit's outdoor monitor reads the city's air, not its chimney
KEEP_DAYS = 7
PAUSE_S = 0.4
QUERY = {"search_fields": {k: "" for k in ("status", "indCategory", "district", "address", "vendorName", "industryId",
                                           "industryName", "emmisionType", "region", "categoryType", "parameter")}, "type": "public"}


def _post(board: str, path: str, body: dict, timeout: float = 30, retries: int = 2):
    d = http.post_json(BOARDS[board]["api"] + path, json_body=body, timeout=timeout, retries=retries)
    if not isinstance(d, dict) or "data" not in d:
        raise http.BadResponse(f"{board} answered in a new format")
    return d["data"]


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _when(v):
    """'2026-12-26 18:34:37' in Indian time -> UTC text, or None."""
    try:
        return datetime.strptime(str(v)[:16], "%Y-%m-%d %H:%M").replace(tzinfo=IST).astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


def _unit(board: str, x: dict) -> dict:
    text = lambda k: " ".join(str(x.get(k) or "").replace("_x000D_", " ").split())[:160]
    return {"board": board, "name": text("name"), "address": text("address"), "type": text("industry_type"),
            "region": text("region_name"), "last": _when(x.get("last_update_date"))}


def _add(unit: dict, series: str, param: str, at, value, limit) -> None:
    name = CHIMNEY.get(str(param).strip().lower())
    value, limit = _num(value), _num(limit)
    if not (name and at) or value is None:
        return
    rows = unit.setdefault("readings", {}).setdefault(f"{series}|{name}", [])
    if not rows or rows[-1][0] < at:
        rows.append([at, value, limit if limit and limit > 0 else None])


def _delhi(units: dict) -> None:
    for x in _post("DPCC", "get-all-industry-details-public", QUERY):
        try:
            vals = x.get("parameter_values") or []
            vals = json.loads(vals) if isinstance(vals, str) else vals
            names = {str(v["name"]).strip().lower() for v in vals}
        except (ValueError, KeyError, TypeError):
            continue
        if not names & set(CHIMNEY) or names & OUTDOOR:
            continue
        u = units.setdefault(f"DPCC-{int(x['id'])}", {})
        u.update(_unit("DPCC", x))
        for i, v in enumerate(vals):
            _add(u, str(i), v["name"], u["last"], v.get("current"), v.get("max"))


def _rank(u: dict, now: datetime) -> tuple:
    """Over its limit last time first, then the longest unchecked. Units that list no limit wait a week."""
    last = [r[-1] for r in u.get("readings", {}).values() if r]
    if any(r[2] and r[1] > r[2] for r in last):
        return 0, u["checked"]
    no_limit = u.get("checked", "") > (now - timedelta(days=7)).isoformat() and not any(r[2] for r in last)
    return (2 if no_limit else 1), u.get("checked", "")


def _haryana(units: dict, now: datetime, seconds: float) -> None:
    began, turn = time.monotonic(), []
    for x in _post("HSPCB", "get-all-industry-details-public", QUERY):
        names = {p.strip().lower() for p in str(x.get("parameter") or "").split(",")}
        if x.get("region_name") not in NCR_REGIONS or x.get("industry_status_id") != 1 or not names & set(CHIMNEY):
            continue
        key = f"HSPCB-{int(x['id'])}"
        u = units.setdefault(key, {})
        u.update(_unit("HSPCB", x))
        if u["last"] and u["last"] >= (now - timedelta(days=1)).isoformat():
            turn.append((*_rank(u, now), key, int(x["id"])))
    for _, _, key, uid in sorted(turn):
        if time.monotonic() - began > seconds:
            break
        u = units[key]
        if "stations" not in u:
            got = _post("HSPCB", "get-industry-station-device-details-public", {"industry_id": str(uid)}, 10, 1)
            u["stations"] = [[int(s["station_id"]), str(s["station_name"])[:60]] for v in (got or {}).values() for s in v.values()]
            time.sleep(PAUSE_S)
        for sid, label in u["stations"]:
            if time.monotonic() - began > seconds:
                return                             # not marked checked, so it goes first next hour
            got = _post("HSPCB", "get-station-device-latest-result-public", {"industry_id": str(uid), "station_id": sid}, 10, 1)
            time.sleep(PAUSE_S)
            devs = (got or {}).get(f"stat_{sid}") or {}
            if isinstance(devs, dict) and not {k.lower() for k in devs} & OUTDOOR:
                for p, d in devs.items():
                    _add(u, label, p, _when(d.get("date_time")), d.get("value"), d.get("max"))
        u["checked"] = now.isoformat()


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return dict(json.load(f))
    except (OSError, ValueError, TypeError):
        return {}


def refresh(path: str, now: datetime, seconds: float = 60) -> dict:
    """Add the newest readings to the history on disk. One board being down does not cost the other."""
    units, ok = load(path), []
    for board, step in (("DPCC", lambda: _delhi(units)), ("HSPCB", lambda: _haryana(units, now, seconds))):
        try:
            step()
            ok.append(board)
        except (http.ExternalError, KeyError, TypeError, ValueError, AttributeError) as e:
            logger.warning(f"{board} chimney readings stopped: {type(e).__name__}")
    floor = (now - timedelta(days=KEEP_DAYS)).isoformat()
    for u in units.values():
        u["readings"] = {k: [r for r in v if r[0] >= floor] for k, v in u.get("readings", {}).items()}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(units, f)
    os.replace(path + ".tmp", path)
    return {"units": units, "boards": ok}
