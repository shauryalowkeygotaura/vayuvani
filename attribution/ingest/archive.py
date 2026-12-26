"""
Historical station data from OpenAQ's public S3 archive (no key, no rate limit).

One gzipped CSV per location per local day:
    records/csv.gz/locationid=<id>/year=YYYY/month=MM/location-<id>-YYYYMMDD.csv.gz
Rows are 15-minute samples stamped at the END of their averaging period, in
local time. They are averaged into the same IST clock hours, with the same hour
label and the same 75% completeness rule, as the live API ingest (openaq.py),
so a backtest sees what the hourly run would have seen.

Files land about three days late: good for backfills, useless for "now".
"""

import csv
import gzip
import io
import logging
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from typing import Optional

import requests

from ..config import EXTRA_VARS, POLLUTANTS
from ..http import USER_AGENT, BadResponse
from .openaq import EXTRA_PARAMS, WIND_PARAMS
from .units import to_standard

logger = logging.getLogger(__name__)

BASE = "https://openaq-data-archive.s3.amazonaws.com/records/csv.gz"
IST = timezone(timedelta(hours=5, minutes=30))
SAMPLE = timedelta(minutes=15)
MIN_SAMPLES = 3   # of 4 quarter-hours: the 75% rule in openaq.parse_hours
WORKERS = 12
COLUMNS = {"datetime", "parameter", "units", "value", "sensors_id"}


def url(location_id: int, day: date) -> str:
    loc = int(location_id)
    return f"{BASE}/locationid={loc}/year={day:%Y}/month={day:%m}/location-{loc}-{day:%Y%m%d}.csv.gz"


def hour_label(end: datetime) -> datetime:
    """UTC label of the IST clock hour holding a sample that ENDS at `end` (see openaq._label_hour)."""
    start = (end - SAMPLE).astimezone(IST).replace(minute=0, second=0, microsecond=0)
    return (start + timedelta(minutes=30)).astimezone(timezone.utc)


def parse(text: str, station_id: str) -> dict:
    """{(hour, param, sensor): samples}. Unknown units and sensor errors are dropped by to_standard."""
    out: dict = defaultdict(list)
    reader = csv.DictReader(io.StringIO(text))
    if not COLUMNS <= set(reader.fieldnames or []):
        raise BadResponse(f"OpenAQ archive {station_id}: unexpected columns {reader.fieldnames}")
    for r in reader:
        p = (r["parameter"] or "").lower()
        p = EXTRA_PARAMS.get(p, p)
        try:
            end, raw, sensor = datetime.fromisoformat(r["datetime"]), float(r["value"]), int(r["sensors_id"])
        except (TypeError, ValueError):
            continue
        if p in WIND_PARAMS:
            v = raw if 0 <= raw <= (360 if p == "wind_direction" else 60) else None
        elif p in POLLUTANTS or p in EXTRA_VARS:
            v = to_standard(p, raw, r["units"])
        else:
            continue
        if v is not None:
            out[(hour_label(end), p, sensor)].append(v)
    return out


def rows(samples: dict, station_id: str) -> tuple[list[dict], list[dict]]:
    """(hourly_obs rows, station wind rows). The newest sensor wins, as in the live ingest."""
    obs: dict[datetime, dict] = {}
    wind: dict[datetime, dict] = {}
    for (hour, p, _), vals in sorted(samples.items(), key=lambda kv: kv[0][2]):   # newest id written last
        if len(vals) < MIN_SAMPLES:
            continue
        if p in WIND_PARAMS:
            w = wind.setdefault(hour, {"station_id": station_id, "hour": hour, "source": "station"})
            if p == "wind_speed":
                w["wind_speed"] = sum(vals) / len(vals)
            else:   # a plain mean of directions is wrong across north: take a middle sample
                w["wind_dir"] = sorted(vals)[len(vals) // 2]
        else:
            o = obs.setdefault(hour, {"station_id": station_id, "hour": hour, "source": "openaq-archive"})
            o[p] = sum(vals) / len(vals)
    return list(obs.values()), [w for w in wind.values() if "wind_speed" in w and "wind_dir" in w]


def _get(session: requests.Session, u: str) -> Optional[str]:
    last: Optional[Exception] = None
    for _ in range(3):
        try:
            r = session.get(u, timeout=20, headers={"User-Agent": USER_AGENT})
            if r.status_code in (403, 404):   # the bucket answers either for a day that has no file
                return None
            if r.status_code == 200:
                return gzip.decompress(r.content).decode("utf-8")
            last = BadResponse(f"{r.status_code} from {u}")
        except (requests.RequestException, OSError, EOFError) as e:
            last = e
    raise BadResponse(f"archive {u}: {last}")


def _cached(session: requests.Session, u: str, cache: Optional[str]) -> Optional[str]:
    """_get, keeping each finished file on disk so an interrupted backfill resumes."""
    if not cache:
        return _get(session, u)
    path = os.path.join(cache, u.rsplit("/", 1)[1][:-3])
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    text = _get(session, u)
    if text is not None:
        with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(path + ".tmp", path)
    return text


def fetch(stations: list[dict], start: date, end: date,
          cache: Optional[str] = None) -> tuple[list[dict], list[dict], dict]:
    """
    Hourly rows for [start, end] (local days). cache: directory for finished
    files. Third value: files found / missing / failed.
    """
    if cache:
        os.makedirs(cache, exist_ok=True)
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    todo = [(s, d) for s in stations if s.get("openaq_location_id") for d in days]
    session = requests.Session()
    session.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=WORKERS))
    stats = {"found": 0, "missing": 0, "failed": 0}

    def one(job):
        s, d = job
        try:
            text = _cached(session, url(s["openaq_location_id"], d), cache)
            return ("missing", None) if text is None else ("found", (s["id"], parse(text, s["id"])))
        except BadResponse as e:
            logger.warning(str(e))
            return "failed", None

    merged: dict = defaultdict(lambda: defaultdict(list))
    with ThreadPoolExecutor(WORKERS) as ex:
        for status, got in ex.map(one, todo):
            stats[status] += 1
            if got:
                for k, v in got[1].items():
                    merged[got[0]][k].extend(v)
    obs, wind = [], []
    for sid, samples in merged.items():
        o, w = rows(samples, sid)
        obs += o
        wind += w
    logger.info(f"Archive: {stats}, {len(obs)} station-hours, {len(wind)} wind hours")
    return obs, wind, stats
