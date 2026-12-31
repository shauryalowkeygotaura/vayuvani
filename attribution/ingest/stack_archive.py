"""
Keep every factory chimney reading, one CSV per UTC day.

stacks.py drops readings after KEEP_DAYS, and the boards' public pages show only the newest one, so a
reading not saved here is gone. Run daily by .github/workflows/chimney-archive.yml:
    python -m attribution.ingest.stack_archive STATE_JSON OUT_DIR
A missed run is caught up by the next one, up to five days back. A board with no new reading for
SILENT_DAYS fails the run, after saving: "none new" must not hide a collector that stopped.
"""

import csv
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone

from .stacks import KEEP_DAYS, load

logger = logging.getLogger(__name__)

SETTLE_DAYS = 2      # boards post some readings late: a day is written once, when it is this old
SILENT_DAYS = 2
FIELDS = ["unit", "chimney", "gas", "at", "value", "limit"]
ABOUT = ("board", "name", "address", "type", "region")


def _write(path: str, fill) -> None:
    """All of the file or none of it: a day already on disk is never written again."""
    with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
        fill(f)
    os.replace(path + ".tmp", path)


def archive(units: dict, out: str, now: datetime) -> list[str]:
    """Write each settled day that is still whole in `units` and not yet on disk. Returns the days written."""
    os.makedirs(out, exist_ok=True)
    today, written = now.astimezone(timezone.utc).date(), []
    for back in range(KEEP_DAYS - 1, SETTLE_DAYS - 1, -1):     # the day KEEP_DAYS back is already cut in part
        day = (today - timedelta(days=back)).isoformat()
        path = os.path.join(out, f"{day}.csv")
        rows = [[uid, *series.rsplit("|", 1), at, value, "" if limit is None else limit]
                for uid, u in units.items() for series, readings in u.get("readings", {}).items()
                for at, value, limit in readings if at[:10] == day]
        if not rows or os.path.exists(path):
            continue

        def fill(f):
            w = csv.writer(f, lineterminator="\n")
            w.writerow(FIELDS)
            w.writerows(sorted(rows, key=lambda r: r[:4]))
        _write(path, fill)
        written.append(day)
    if written:
        names = os.path.join(out, "units.json")
        known = load(names)              # a unit that leaves the boards' list keeps its name here
        known.update({uid: {k: u.get(k, "") for k in ABOUT} for uid, u in units.items() if u.get("readings")})
        _write(names, lambda f: json.dump(known, f, indent=0, sort_keys=True, ensure_ascii=False))
    return written


def silent(units: dict, now: datetime) -> list[str]:
    """Boards we know units of, whose newest reading is older than SILENT_DAYS."""
    newest: dict[str, str] = {}
    for u in units.values():
        at = [r[-1][0] for r in u.get("readings", {}).values() if r]
        newest[u.get("board", "?")] = max([newest.get(u.get("board", "?"), ""), *at])
    return sorted(b for b, at in newest.items() if at < (now - timedelta(days=SILENT_DAYS)).isoformat())


def main(state: str, folder: str, now: datetime) -> int:
    found = load(state)
    if not found:
        raise SystemExit(f"{state} is missing or empty: no chimney readings to keep")
    logger.info(f"days written: {archive(found, folder, now) or 'none new'}")
    quiet = silent(found, now)
    if quiet:
        logger.error(f"no chimney reading for {SILENT_DAYS} days from: {', '.join(quiet)}")
    return 1 if quiet else 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(main(*sys.argv[1:3], datetime.now(timezone.utc)))
