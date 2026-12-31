"""
City-wide "why is the air like this" -> public/data/today.json, plus the
health of the data behind the whole site.

Health looks at the newest MEASURED hour, not at when this file was written: on
25 Dec 2026 every CPCB station in OpenAQ stopped at 05:00 UTC, the hourly run
kept passing, and the site said nothing. A run with no data is not a healthy run.

The summary is measured facts first (PM2.5 against the usual, wind, mixing
height, fires), then one reading of them. It never names a share.
"""

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import pandas as pd

from ..config import DATA_SUBDIR, PUBLIC_DIR
from .now import STALE_HOURS

DOWN_HOURS = 8           # past the normal 2 to 3.5 h lag and one skipped cron slot
MIN_STATIONS = 10        # fewer reporting stations is not a city figure
CALM_MS = 1.5
LOW_MIXING = 0.8


def health(obs: pd.DataFrame, n_stations: int, now: Optional[datetime] = None) -> dict:
    """status: ok | delayed | down, from the hour the typical station last reported PM2.5."""
    now = now or datetime.now(timezone.utc)
    last = (obs.dropna(subset=["pm25"]).groupby("station_id")["hour"].max()
            if not obs.empty and "pm25" in obs else pd.Series(dtype="datetime64[ns, UTC]"))
    fresh = int((last > pd.Timestamp(now) - pd.Timedelta(hours=STALE_HOURS)).sum())
    if last.empty:
        return {"status": "down", "latest_measured": None, "age_hours": None,
                "stations_fresh": 0, "stations_total": n_stations}
    # The median station, so two stragglers cannot make a dead feed look alive.
    typical = last.sort_values().iloc[len(last) // 2]
    age = (pd.Timestamp(now) - typical).total_seconds() / 3600
    status = "ok" if age <= STALE_HOURS else "delayed" if age <= DOWN_HOURS else "down"
    return {"status": status, "latest_measured": typical.isoformat(), "age_hours": round(age, 1),
            "stations_fresh": fresh, "stations_total": n_stations}


def _ratio(a, b) -> Optional[float]:
    return None if a is None or not b or a != a or b != b else float(a) / float(b)


def summary(obs: pd.DataFrame, wind: pd.DataFrame, records: list[dict]) -> Optional[dict]:
    """The newest 24 measured hours against the same stations over the 7 days before."""
    if obs.empty or "pm25" not in obs:
        return None
    pm = obs.dropna(subset=["pm25"])
    if pm.empty:
        return None
    per_hour = pm.groupby("hour")["station_id"].nunique()
    solid = per_hour[per_hour >= MIN_STATIONS]
    if solid.empty:
        return None
    end = solid.index.max()
    day0, week0 = end - pd.Timedelta(hours=23), end - pd.Timedelta(hours=23 + 168)
    day = pm.loc[(pm["hour"] >= day0) & (pm["hour"] <= end)]
    week = pm.loc[(pm["hour"] >= week0) & (pm["hour"] < day0)]
    both = pd.concat([day.groupby("station_id")["pm25"].mean(), week.groupby("station_id")["pm25"].mean()],
                     axis=1, keys=["day", "week"]).dropna()
    if len(both) < MIN_STATIONS:
        return None
    pm_day, pm_week = float(both["day"].median()), float(both["week"].median())

    speed = mixing = None
    if not wind.empty and "wind_speed" in wind:
        w = wind.loc[(wind["hour"] >= day0) & (wind["hour"] <= end)]
        if len(w):
            speed = float(w["wind_speed"].mean())
            if "pbl_height" in wind:
                prev = wind.loc[(wind["hour"] >= week0) & (wind["hour"] < day0)]
                mixing = _ratio(w["pbl_height"].mean(), prev["pbl_height"].mean())

    recent = [r for r in records if pd.Timestamp(r["window_end"]) > day0]
    counts = []          # only spikes whose fires were really counted
    transported = 0
    for r in recent:
        cause = r.get("cause")
        cause = json.loads(cause) if isinstance(cause, str) else cause or {}
        reg = cause.get("regional") or {}
        if reg.get("upwind_fires") is not None:
            counts.append(int(reg["upwind_fires"]))
        transported += bool(reg.get("transported"))
    ratio = pm_day / pm_week if pm_week else None
    trapped = (speed is not None and speed < CALM_MS) or (mixing is not None and mixing < LOW_MIXING)
    windy = speed is not None and speed >= 2.5
    if recent and transported >= len(recent) / 2:
        why = "transport"
    elif trapped:
        why = "trapped"
    elif windy and ratio is not None and ratio < 0.9:
        why = "flushed"
    else:
        why = "unclear"
    return {
        "from": day0.isoformat(), "to": (end + pd.Timedelta(hours=1)).isoformat(),
        "pm25": round(pm_day), "pm25_usual": round(pm_week),
        "ratio": None if ratio is None else round(ratio, 2),
        "stations": int(len(both)), "stations_with_spike": len({r["station_id"] for r in recent}),
        "wind_ms": None if speed is None else round(speed, 1),
        "mixing_ratio": None if mixing is None else round(mixing, 2),
        "upwind_fires": max(counts, default=None), "why": why,
    }


def build(obs: pd.DataFrame, wind: pd.DataFrame, records: list[dict], stations: dict,
          now: Optional[datetime] = None) -> dict:
    now = now or datetime.now(timezone.utc)
    return {"generated_at": now.isoformat(), "health": health(obs, len(stations), now),
            "city": summary(obs, wind, records)}


def write(payload: dict, name: str = "today.json", root: Optional[str] = None) -> str:
    d = os.path.join(root or PUBLIC_DIR, DATA_SUBDIR)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"), default=str, allow_nan=False)
    os.replace(p + ".tmp", p)
    return p
