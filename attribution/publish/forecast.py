"""
Daily PM2.5 outlook per station -> public/data/forecast.json, and a modelled
"now" for hours when the station feed is down.

    forecast = half (CAMS model for that day x station's own obs/model ratio)
             + half (the last fully measured day)

CAMS alone reads far too low in Delhi, so each station scales it by its last
seven measured days. Weights are plain halves, not fitted. Scores against "same
as the last measured day" are in attribution/validation/FORECAST_REPORT.md; only
leads scored there are published, and SPREAD comes from the same run. The average
error is lower at every lead, but no interval excludes zero: call it an outlook.

Every live forecast is also logged and scored once the day is measured, because
the backtest used the model's past series, which flatters a true forecast.
"""

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import numpy as np
import pandas as pd

from pipeline.aqi_calc import calculate

HISTORY_DAYS = 14
FIT_DAYS = 7
MIN_FIT_DAYS = 3
MIN_DAY_HOURS = 16         # the NAQI rule for a valid 24 h mean
RATIO_CLIP = (0.4, 4.0)
# measured / forecast, 10th and 90th percentile, by days since the last measured day.
SPREAD = {1: (0.71, 1.47), 2: (0.65, 1.62), 3: (0.64, 1.66), 4: (0.62, 1.72)}
IST = "Asia/Kolkata"
LOG_DAYS = 45


def ist_day(hours: pd.Series) -> pd.Series:
    return hours.dt.tz_convert(IST).dt.normalize().dt.tz_localize(None)


def daily(obs: pd.DataFrame, model: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(measured, model) daily means, days x stations. A measured day needs MIN_DAY_HOURS hours."""
    o = obs.dropna(subset=["pm25"]).assign(day=lambda d: ist_day(d["hour"])).groupby(["day", "station_id"])["pm25"]
    meas = o.mean().where(o.count() >= MIN_DAY_HOURS).unstack()
    mod = model.assign(day=ist_day(model["hour"])).groupby(["day", "station_id"])["model"].mean().unstack()
    days = mod.index.union(meas.index)
    return meas.reindex(index=days, columns=mod.columns).astype(float), mod.reindex(days)


def fit_ratio(meas: pd.DataFrame, mod: pd.DataFrame, last: pd.Timestamp) -> pd.Series:
    """Per station: measured / model over the FIT_DAYS up to `last`, on days that have both."""
    m = meas.loc[(meas.index <= last) & (meas.index > last - pd.Timedelta(days=FIT_DAYS))]
    c = mod.reindex(m.index).where(m.notna())
    m = m.where(c.notna())
    return (m.sum(min_count=MIN_FIT_DAYS) / c.sum(min_count=MIN_FIT_DAYS)).clip(*RATIO_CLIP)


def predict(meas: pd.DataFrame, mod: pd.DataFrame, last: pd.Timestamp, target: pd.Timestamp) -> pd.Series:
    """Forecast for `target` knowing only measurements up to `last`."""
    return 0.5 * mod.loc[target] * fit_ratio(meas, mod, last) + 0.5 * meas.loc[last]


def category(pm25: float) -> str:
    return calculate(pm25=float(pm25)).category


def _row(value: float, lead: int) -> dict:
    lo, hi = SPREAD[lead]
    return {"pm25": round(value), "low": round(value * lo), "high": round(value * hi), "category": category(value)}


def last_measured_day(meas: pd.DataFrame, today: pd.Timestamp) -> Optional[pd.Timestamp]:
    """Newest finished day that at least half the usual stations measured."""
    n = meas.loc[meas.index < today].notna().sum(axis=1)
    ok = n[n >= max(1, n.max() / 2)] if len(n) and n.max() else n[:0]
    return None if ok.empty else ok.index.max()


def score(log: list[dict], meas: pd.DataFrame) -> Optional[dict]:
    """Live record: logged forecasts whose day has since been measured."""
    err, naive = [], []
    for e in log:
        t = pd.Timestamp(e["target"])
        if t not in meas.index or e["station"] not in meas.columns or np.isnan(meas.at[t, e["station"]]):
            if e.get("measured") is None:
                continue
        else:
            e["measured"] = round(float(meas.at[t, e["station"]]), 1)
        err.append(abs(e["pm25"] - e["measured"]))
        naive.append(abs(e["last"] - e["measured"]))
    if not err:
        return None
    return {"n": len(err), "mean_error": round(float(np.mean(err)), 1),
            "same_as_last_day_error": round(float(np.mean(naive)), 1)}


def build(stations: dict, model_rows: list[dict], obs: pd.DataFrame, now: Optional[datetime] = None,
          log: Optional[list[dict]] = None) -> dict:
    """log: earlier forecasts; appended to and scored in place."""
    now = now or datetime.now(timezone.utc)
    log = log if log is not None else []
    out = {"generated_at": now.isoformat(), "last_measured_day": None, "city": [], "stations": [], "live_score": None}
    model = pd.DataFrame(model_rows)
    if model.empty or obs.empty or "pm25" not in obs:
        return out
    today = pd.Timestamp(now).tz_convert(IST).normalize().tz_localize(None)
    recent = obs.loc[obs["hour"] >= pd.Timestamp(now) - pd.Timedelta(days=HISTORY_DAYS)]
    if recent.empty:
        return out
    meas, mod = daily(recent, model)
    last = last_measured_day(meas, today)
    if last is None:
        return out
    out["last_measured_day"] = f"{last:%Y-%m-%d}"
    ratio = fit_ratio(meas, mod, last)

    per_station: dict[str, list] = {s: [] for s in mod.columns}
    logged = {(e["made"], e["target"], e["station"]) for e in log}
    for d in range(3):
        target = today + timedelta(days=d)
        lead = (target - last).days
        if lead not in SPREAD or target not in mod.index:
            continue
        p = predict(meas, mod, last, target).dropna()
        if p.empty:
            continue
        day = f"{target:%Y-%m-%d}"
        out["city"].append({"day": day, "lead": lead, **_row(float(p.median()), lead)})
        for sid, v in p.items():
            per_station[sid].append({"day": day, **_row(float(v), lead)})
            key = (f"{today:%Y-%m-%d}", day, sid)
            if d and key not in logged:   # today is already partly measured: only later days are a real test
                log.append({"made": key[0], "target": day, "station": sid, "pm25": round(float(v), 1),
                            "last": round(float(meas.at[last, sid]), 1)})

    hour = pd.Timestamp(now).floor("h")
    current = model.loc[model["hour"] == hour].set_index("station_id")["model"]
    for sid in mod.columns:
        r, m = ratio.get(sid), current.get(sid)
        est = None if r is None or m is None or np.isnan(r) else round(float(m) * float(r))
        if est is None and not per_station[sid]:
            continue
        out["stations"].append({"id": sid, "name": stations[sid]["name"], "latitude": stations[sid]["latitude"],
                                "longitude": stations[sid]["longitude"], "modelled_now": est,
                                "days": per_station[sid]})
    out["live_score"] = score(log, meas)
    cut = f"{today - timedelta(days=LOG_DAYS):%Y-%m-%d}"
    log[:] = [e for e in log if e["target"] >= cut]
    return out


def load_log(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):   # first run or evicted cache: start a new record
        return []


def save_log(path: str, log: list[dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(log, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
