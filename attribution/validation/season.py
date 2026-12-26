"""
Oct-Nov 2025 backtest (NEXT.md step 4) from free archives, without touching the
live database:

    python -m attribution.validation.season fetch    # S3 + ERA5 + FIRMS -> .kaun_state/season
    python -m attribution.validation.season run      # engine week by week -> attributions
    python -m attribution.validation.season report   # -> SEASON_REPORT.md

Each week is attributed with only the 31 days before it plus the week itself,
which is what the hourly job sees. The engine runs as shipped: nothing here
tunes it to CSE's or anyone else's numbers.
"""

import argparse
import json
import logging
import os
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from ..config import NMF_WINDOW_DAYS, STATE_DIR
from ..store import LocalStore

HERE = os.path.dirname(__file__)
ROOT = os.path.join(STATE_DIR, "season")
DATA_START, START, END = date(2025, 9, 10), date(2025, 10, 1), date(2025, 11, 30)
DIWALI = date(2025, 10, 20)
STATIONS_URL = "https://shauryalowkeygotaura.github.io/vayuvani/data/latest.json"


def _p(name: str) -> str:
    os.makedirs(ROOT, exist_ok=True)
    return os.path.join(ROOT, name)


def fetch() -> None:
    from .. import http
    from ..ingest import archive, firms, wind
    from ..run import merge_wind

    stations = http.get_json(STATIONS_URL)["stations"]
    obs, st_wind, stats = archive.fetch(stations, DATA_START, END, cache=_p("files"))
    if stats["failed"] > 0.02 * sum(stats.values()):
        raise SystemExit(f"too many failed downloads: {stats}")
    model = wind.fetch_archive(stations, DATA_START.isoformat(), END.isoformat())
    fires, d = [], START - timedelta(days=5)
    while d <= END:
        fires += firms.fetch(day_range=5, date=d.isoformat(), sources=firms.ARCHIVE_SOURCES)
        d += timedelta(days=5)
    pd.DataFrame(obs).to_pickle(_p("obs.pkl"))
    pd.DataFrame(merge_wind(st_wind, model)).to_pickle(_p("wind.pkl"))
    pd.DataFrame(fires).to_pickle(_p("fires.pkl"))
    meta = {"stations": stations, "files": stats, "obs": len(obs), "station_wind": len(st_wind), "fires": len(fires)}
    with open(_p("meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f)
    print({k: v for k, v in meta.items() if k != "stations"})


def _week(start: pd.Timestamp) -> list[dict]:
    from ..engine import attribute as engine
    from ..ingest import landuse

    end = min(start + pd.Timedelta(days=7), pd.Timestamp(END, tz="UTC") + pd.Timedelta(days=1))
    lo = start - pd.Timedelta(days=NMF_WINDOW_DAYS + 1)
    obs, wind, fires = (pd.read_pickle(_p(f"{n}.pkl")) for n in ("obs", "wind", "fires"))
    for df in (obs, wind):
        df["hour"] = pd.to_datetime(df["hour"], utc=True)
    obs = obs.loc[(obs["hour"] >= lo) & (obs["hour"] < end)]
    wind = wind.loc[(wind["hour"] >= lo) & (wind["hour"] < end)]
    t = pd.to_datetime(fires["acq_time"], utc=True)
    fires = fires.loc[(t >= start - pd.Timedelta(days=3)) & (t < end)].to_dict("records")
    with open(_p("meta.json"), encoding="utf-8") as f:
        stations = {s["id"]: s for s in json.load(f)["stations"]}
    recs = engine.run(obs, wind, fires, stations, since=start, landuse=landuse.load(LocalStore(_p("db"))))
    # A window that straddles the week edge belongs to the week it starts in.
    return [r for r in recs if start <= pd.Timestamp(r["window_start"]) < end]


def run(workers: int = 4) -> None:
    weeks = list(pd.date_range(pd.Timestamp(START, tz="UTC"), pd.Timestamp(END, tz="UTC"), freq="7D"))
    LocalStore(_p("db"))
    with ProcessPoolExecutor(min(workers, os.cpu_count() or 1)) as ex:
        recs = [r for part in ex.map(_week, weeks) for r in part]
    with open(_p("attributions.json"), "w", encoding="utf-8") as f:
        json.dump(recs, f, ensure_ascii=False, default=str)
    print(f"{len(recs)} attributions over {len(weeks)} weeks")


def night(df: pd.DataFrame, day: date, col: str) -> pd.Series:
    """Station means for one evening-to-morning (19:00 to 08:00 IST)."""
    s = pd.Timestamp(day, tz="Asia/Kolkata") + pd.Timedelta(hours=19)
    w = df.loc[(df["hour"] >= s) & (df["hour"] < s + pd.Timedelta(hours=13))]
    return w.groupby("station_id")[col].mean().dropna()


def diwali(obs: pd.DataFrame, day: date = DIWALI) -> list[dict]:
    """The festival night against the median of the seven nights before it, station by station."""
    out = []
    for col in ("pm25", "pm10", "so2", "co", "no2"):
        if col not in obs:
            continue
        usual = pd.concat([night(obs, day - timedelta(days=i), col) for i in range(1, 8)], axis=1).median(axis=1)
        both = pd.concat([night(obs, day, col), usual], axis=1, keys=["fest", "usual"]).dropna()
        if len(both):
            out.append({"col": col, "n": len(both), "fest": both["fest"].median(), "usual": both["usual"].median(),
                        "up": int((both["fest"] > both["usual"]).sum())})
    return out


def report() -> str:
    from ..engine.regional import MIN_TRANSPORT_WIND_MS
    from . import backtest

    with open(_p("attributions.json"), encoding="utf-8") as f:
        recs = json.load(f)
    with open(_p("meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    obs = pd.read_pickle(_p("obs.pkl"))
    obs["hour"] = pd.to_datetime(obs["hour"], utc=True)
    a = pd.DataFrame(recs)
    a["window_start"] = pd.to_datetime(a["window_start"], utc=True, format="ISO8601")
    seen = set(obs["station_id"])
    stations = {s["id"]: s for s in meta["stations"] if s["id"] in seen}

    season = next(s for s in backtest.seasonal_vs_cse(a) if s["season"] == "2025")
    event = backtest.known_events(a, len(stations))[0]
    sub = backtest.subgrid_spikes(a, stations)
    conf = ", ".join(f"{k} {v:,}" for k, v in a["confidence"].value_counts().items())
    mix = pd.DataFrame(list(a["shares"])).fillna(0.0).mul(a["excess_pm25"].clip(lower=0), axis=0).sum()
    mix = (mix / mix.sum()).sort_values(ascending=False)
    named = int((~a["top_source"].isin(["regional_background", "transported_smoke", "secondary"])).sum())
    files = meta["files"]
    speed = a["evidence"].map(lambda e: (e.get("upwind_fires") or {}).get("mean_speed_ms")).astype(float)
    can_fire, p95 = float((speed >= MIN_TRANSPORT_WIND_MS).mean()), float(speed.quantile(0.95))
    tops = ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in event["top_sources"].items()) or "none"

    L = ["# Oct-Nov 2025 backtest", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d} by `python -m attribution.validation.season`. "
         f"Engine as shipped ({recs[0]['engine_version']}), not tuned to any number below.", "",
         f"- Data: {meta['obs']:,} station-hours from {len(stations)} stations (OpenAQ archive: {files['found']:,} "
         f"daily files, {files['missing']:,} absent, {files['failed']} failed), ERA5 wind with station wind where "
         f"measured, {meta['fires']:,} FIRMS fire detections.",
         f"- Spikes attributed: **{len(a):,}** ({conf} confidence).", "",
         "## 1. Stubble smoke against CSE", "",
         f"- CSE's 2025 season figure: {season['cse']:.1%} of Delhi PM2.5.",
         f"- Kaun's transported-smoke share of spike excess: **{season['ours']:.1%}** over {season['n']:,} spikes.",
         f"- **This 0% is a dead test, not agreement.** The rule needs a mean surface wind of {MIN_TRANSPORT_WIND_MS} m/s; "
         f"only {can_fire:.1%} of these spikes had one (95th percentile {p95:.1f} m/s). Smoke can arrive aloft while "
         "the ground is calm, so this rule can hardly ever fire in a Delhi winter. The threshold was not changed to get "
         "closer to CSE. The fix is wind at 100 m or higher, tested under rules set in advance.",
         "- Not like for like: CSE's is a share of all PM2.5 over the season. Ours is a share of the excess during "
         "spikes only, and it counts any upwind fire. It checks direction, not agreement.", "",
         "## 2. Diwali night (20 Oct 2025)", "",
         "Measured, no model: 19:00 to 08:00 IST against the median of the seven nights before, same stations "
         "(CO in mg/m3, the rest in ug/m3).", "",
         "| Pollutant | Stations | Usual night | Diwali night | Stations higher |", "|---|---|---|---|---|"]
    L += [f"| {d['col']} | {d['n']} | {d['usual']:.1f} | {d['fest']:.1f} | {d['up']} of {d['n']} |" for d in diwali(obs)]
    L += ["", f"Kaun flagged a spike at **{event['stations_with_spike']} of {event['stations_total']}** stations "
              f"that night. Top sources named: {tops}. The engine has no firecracker class, so the best answer "
              "available to it is burning.", "",
          "## 3. Where the engine puts the spike excess", "", "| Source | Share of spike excess |", "|---|---|"]
    L += [f"| {k.replace('_', ' ')} | {v:.1%} |" for k, v in mix.items()]
    L += ["", "The source split is not validated across Delhi (`BLIND_REPORT.md`, `STRESS_REPORT.md`). This table "
              "describes the engine; it is not evidence for it.", "",
          "## 4. Spikes a 10 km grid cannot place", "",
          f"{sub:,} of {len(a):,} spikes ({sub / len(a):.0%}) were mostly local and had no spike within two hours at "
          "any station inside 10 km. This does not show DSS missed them: there is no DSS data to check.", "",
          "## 5. Not run", "",
          "- Agreement with DSS: no public data, and the system was suspended in late 2025.",
          f"- Whether the named local source was right ({named:,} spikes name one): needs labelled spikes."]
    path = os.path.join(HERE, "SEASON_REPORT.md")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return path


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(description="Oct-Nov 2025 backtest")
    ap.add_argument("cmd", choices=["fetch", "run", "report"])
    {"fetch": fetch, "run": run, "report": report}[ap.parse_args().cmd]()
