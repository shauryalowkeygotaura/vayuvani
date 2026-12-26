"""
Source -> owning agency, and who may actually receive email.

Routing (PLAN.md Phase 4): open burning -> MCD, industry -> DPCC, congestion ->
Delhi Traffic Police, construction/road dust -> DPCC. Each item has ONE
primary agency so a report is sent once, not duplicated across inboxes.

Those are Delhi bodies. For a place in another state the item goes to that
state's pollution control board (UPPCB, HSPCB), whatever the source.

Recipients come from reporting/contacts.json; only verified addresses are
returned. If the primary agency has none, the CPCB central air-complaint
intake is used (when verified) and the report names the intended agency.
KAUN_AGENCY_CONTACTS (JSON) can override contacts.json from a secret.
"""

import json
import os
import re
from typing import Optional

PRIMARY_AGENCY = {
    "biomass_burning": "MCD",
    "industry": "DPCC",
    "traffic": "Delhi Traffic Police",
    "dust": "DPCC",
}
NOT_ROUTABLE = ("regional_background", "transported_smoke", "secondary")
FALLBACK = "CPCB"
HERE = os.path.dirname(__file__)


MIN_LOCAL_SHARE_TO_ROUTE = 0.4


# Station names end in the board that runs them; CPCB, IMD and IITM run stations in every state.
_BOARD = re.compile(r"-\s*([A-Z]{2,4}PCB)\s*$")
_NCR_TOWNS = (("UPPCB", re.compile(r"\b(Noida|Ghaziabad|Loni|Meerut|Hapur|Bulandshahr|Baghpat)\b", re.I)),
              ("HSPCB", re.compile(r"\b(Faridabad|Gurugram|Gurgaon|Bahadurgarh|Ballabgarh|Manesar|Sonipat|Rohtak)\b", re.I)))


def state_board(place: Optional[str]) -> Optional[str]:
    """The state pollution board for a station outside Delhi, else None."""
    m = _BOARD.search(place or "")
    if m and m.group(1) != "CPCB":
        return m.group(1)
    return next((board for board, towns in _NCR_TOWNS if towns.search(place or "")), None)


def agencies_for(source: Optional[str], place: Optional[str] = None) -> tuple[str, ...]:
    """place: station name. Without it, Delhi is assumed."""
    a = PRIMARY_AGENCY.get(source or "")
    return (state_board(place) or a,) if a else ()


def routing_source(rec: dict) -> Optional[str]:
    """
    The source an agency can act on. Engine kaun-0.2 splits every spike into a
    local part (with a named sector and OSM candidates) and a region-wide part
    (stagnation, transport). Only the local part has an owner: use its top
    source when it carries at least MIN_LOCAL_SHARE_TO_ROUTE of the excess,
    else fall back to the overall top_source (older records have no cause).
    """
    cause = rec.get("cause")
    if isinstance(cause, str):
        try:
            cause = json.loads(cause)
        except ValueError:
            cause = None
    loc = (cause or {}).get("local") if isinstance(cause, dict) else None
    if isinstance(loc, dict) and loc.get("top") and (loc.get("share") or 0) >= MIN_LOCAL_SHARE_TO_ROUTE:
        return loc["top"]
    return rec.get("top_source")


def load_contacts(path: Optional[str] = None) -> dict:
    raw = os.getenv("KAUN_AGENCY_CONTACTS", "").strip()
    if raw:
        try:
            data = json.loads(raw)
        except ValueError:
            raise ValueError("KAUN_AGENCY_CONTACTS is not valid JSON")
    else:
        with open(path or os.path.join(HERE, "contacts.json"), encoding="utf-8") as f:
            data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("contacts must be a JSON object {agency: {...}}")
    return {k: v for k, v in data.items() if not k.startswith("_") and isinstance(v, dict)}


def recipients(agency: str, contacts: Optional[dict] = None) -> tuple[list[str], str]:
    """(verified emails, agency actually addressed). Empty list = nobody may be emailed."""
    contacts = contacts if contacts is not None else load_contacts()
    for target in (agency, FALLBACK):
        c = contacts.get(target) or {}
        emails = [e for e in c.get("emails") or [] if isinstance(e, str) and "@" in e]
        if c.get("verified") is True and emails:
            return emails, target
    return [], agency


def contacts() -> dict[str, str]:
    """Legacy helper: {agency: first verified email}."""
    out = {}
    for agency, c in load_contacts().items():
        if c.get("verified") is True and c.get("emails"):
            out[agency] = c["emails"][0]
    return out
