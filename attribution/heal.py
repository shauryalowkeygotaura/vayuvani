"""
Refill holes in hourly_obs from the OpenAQ archive.

The hourly run gives up on anything older than MAX_BACKFILL_HOURS, and OpenAQ
sometimes delivers hours long after they were due. Both leave permanent gaps
(12 to 15 Dec 2026: no rows at all), which bend every baseline that uses those
days. The archive has the full day about three days later, so each run looks for
thin days that old, refills them once, and says how far back to re-attribute.
A day the archive mostly does not have yet is asked for again the next day.
"""

import logging
from datetime import date, datetime, timedelta
from typing import Optional

import pandas as pd

from .checkpoint import Checkpoint

logger = logging.getLogger(__name__)

NEWEST_DAYS = 4       # the archive is not complete before this
OLDEST_DAYS = 16
FULL_DAY = 18         # PM2.5 hours in an IST day that count as covered
MAX_DAYS = 6          # per run: about 300 small files
IST = "Asia/Kolkata"


def thin_days(obs: pd.DataFrame, stations: dict, now: datetime, done: list[str]) -> dict[date, list[str]]:
    """{IST day: stations below FULL_DAY hours}, for days not refilled before."""
    today = pd.Timestamp(now).tz_convert(IST).date()
    days = [today - timedelta(days=i) for i in range(OLDEST_DAYS, NEWEST_DAYS - 1, -1)]
    if obs.empty or "pm25" not in obs:
        have = {}
    else:
        pm = obs.dropna(subset=["pm25"])
        have = pm.groupby([pm["hour"].dt.tz_convert(IST).dt.date, "station_id"]).size().to_dict()
    ids = [s for s, m in stations.items() if m.get("openaq_location_id")]
    out = {}
    for d in days:
        short = [s for s in ids if have.get((d, s), 0) < FULL_DAY]
        if d.isoformat() not in done and len(short) >= 0.25 * max(1, len(ids)):
            out[d] = short
    return dict(list(out.items())[:MAX_DAYS])


def run(store, ckpt: Checkpoint, stations: dict, obs: pd.DataFrame, now: datetime) -> Optional[datetime]:
    """Refill thin days. Returns the first refilled hour (UTC), or None if nothing changed."""
    from .ingest import archive

    notes, today = ckpt.data.get("notes") or {}, now.date().isoformat()
    done = list(notes.get("healed_days") or [])
    tried = {d: at for d, at in (notes.get("heal_missing") or {}).items() if at == today}
    first = None
    for day, short in thin_days(obs, stations, now, done + list(tried)).items():
        rows, wind, stats = archive.fetch([{"id": s, **stations[s]} for s in short], day, day)
        if stats["failed"] > 0.1 * len(short):
            logger.warning(f"Heal {day}: {stats}, will retry next run")
            continue
        store.upsert("hourly_obs", rows)
        store.upsert("wind_obs", wind)
        if stats["missing"] > stats["found"]:
            tried[day.isoformat()] = today
            ckpt.note("heal_missing", tried)
        else:
            done.append(day.isoformat())
            ckpt.note("healed_days", done[-60:])
        logger.info(f"Heal {day}: {len(rows)} station-hours back for {len(short)} stations ({stats})")
        if rows and first is None:
            first = min(r["hour"] for r in rows)
    return first
