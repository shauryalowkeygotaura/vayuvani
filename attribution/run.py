"""
Kaun? runner: ingest -> attribute -> publish -> queue, with checkpoints.

    python -m attribution.run hourly              # what the cron runs
    python -m attribution.run backfill --start 2025-10-01 --end 2025-11-30
    python -m attribution.run demo                # synthetic, offline, never published

Exit codes: 0 ok, 1 auth/config failure (fix needed), 75 rate-limited
(temporary: the next run resumes from the checkpoint).
"""

import argparse
import json
import logging
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

import pandas as pd

from . import http, regions
from .checkpoint import Checkpoint
from .config import DEFAULT_LOOKBACK_HOURS, FARM_BBOX, FIRE_RADIUS_KM, MAX_BACKFILL_HOURS, NMF_WINDOW_DAYS, POLLUTANTS, REGION, STATE_DIR
from .store import LocalStore, get_store

logger = logging.getLogger("kaun")

EXIT_AUTH, EXIT_RATE = 1, 75
FIRES_FRESH_HOURS = 12   # each satellite passes about twice a day: past this, stored fires miss whole passes


def _floor_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def merge_sources(openaq_rows: list[dict], cpcb_rows: list[dict]) -> list[dict]:
    """OpenAQ values win; CPCB fills pollutants OpenAQ lacks for the same station-hour."""
    merged = {(r["station_id"], r["hour"]): dict(r) for r in openaq_rows}
    for r in cpcb_rows:
        key = (r["station_id"], r["hour"])
        if key not in merged:
            merged[key] = dict(r)
            continue
        m = merged[key]
        filled = False
        for k, v in r.items():
            if k not in ("station_id", "hour", "source") and m.get(k) is None and v is not None:
                m[k] = v
                filled = True
        if filled:
            m["source"] = "openaq+cpcb"
    return list(merged.values())


def merge_wind(station_rows: list[dict], model_rows: list[dict]) -> list[dict]:
    """
    Station-measured wind wins (it is the mast at the monitor); Open-Meteo fills
    hours and stations without it, and always supplies boundary-layer height.
    """
    merged = {(r["station_id"], r["hour"]): dict(r) for r in model_rows}
    for r in station_rows:
        key = (r["station_id"], r["hour"])
        m = merged.setdefault(key, {"station_id": r["station_id"], "hour": r["hour"], "pbl_height": None})
        m["wind_speed"], m["wind_dir"] = r["wind_speed"], r["wind_dir"]
        m["source"] = "station"
    return list(merged.values())


def ingest(store, ckpt: Checkpoint, since: datetime, until: datetime, archive: bool = False) -> dict:
    from .ingest import cpcb, firms, openaq, wind

    stations = openaq.fetch_locations()
    # OpenAQ delivers an outage's hours when it ends: ask each station from its own last hour.
    newest = {} if archive else dict((ckpt.data.get("notes") or {}).get("station_newest") or {})
    for s in stations:
        if s["id"] in newest and s["last"] > since:   # still silent stations are not asked at all
            s["since"] = max(datetime.fromisoformat(newest[s["id"]]), until - timedelta(hours=MAX_BACKFILL_HOURS))
    begin = min([since] + [s["since"] for s in stations if s.get("since")])
    oa_rows, station_wind = openaq.fetch_hourly(stations, since, until)

    try:
        cp_rows, cp_stations = ([], []) if archive else cpcb.fetch()
    except http.ExternalError as e:   # optional source: its key or host failing must not stop OpenAQ's hours
        logger.error(f"CPCB skipped: {e}")
        cp_rows, cp_stations = [], []
    if cp_rows:
        ratio = cpcb.cross_check(cp_rows, oa_rows)
        if ratio is None:   # OpenAQ is down: go by the last run that could compare
            ratio = (ckpt.data.get("notes") or {}).get("cpcb_pm25_ratio_vs_openaq")
        else:
            ckpt.note("cpcb_pm25_ratio_vs_openaq", ratio)
        if ratio is not None and not (0.7 <= ratio <= 1.4):
            logger.error(f"CPCB pm25/OpenAQ median ratio {ratio:.2f}: feed is not plain concentrations; "
                         f"CPCB rows dropped this run")
            cp_rows, cp_stations = [], []
        elif ratio is None:
            logger.error("CPCB: units never cross-checked against OpenAQ; CPCB rows dropped this run")
            cp_rows, cp_stations = [], []
    known = {s["id"] for s in stations}
    all_stations = stations + [s for s in cp_stations if s["id"] not in known]

    store.upsert("kaun_stations", [
        {"id": s["id"], "name": s["name"], "latitude": s["latitude"], "longitude": s["longitude"],
         "openaq_location_id": s.get("openaq_location_id"), "active": True, "region": REGION["id"]}
        for s in all_stations])
    obs = merge_sources(oa_rows, cp_rows)
    obs = [r for r in obs if begin <= r["hour"] < until]
    store.upsert("hourly_obs", obs)
    # Hours an outage held back: older than this run's window, newer than anything the station had sent.
    measured = [r for r in obs if any(r.get(p) is not None for p in POLLUTANTS)]
    late = [r["hour"] for r in measured if r["hour"] < since and r["hour"].isoformat() > newest.get(r["station_id"], "~")]

    if archive:
        w = wind.fetch_archive(all_stations, since.strftime("%Y-%m-%d"), (until - timedelta(hours=1)).strftime("%Y-%m-%d"))
    else:
        w = wind.fetch(all_stations, past_days=max(1, (until - begin).days + 1))
    # Older hours only for the stations just refetched: elsewhere they would replace stored mast wind.
    own = {s["id"]: min(since, s.get("since") or since) for s in stations}
    w = merge_wind(station_wind, [r for r in w if own.get(r["station_id"], since) <= r["hour"] < until])
    store.upsert("wind_obs", w)

    if archive:
        fires = firms.fetch(day_range=min(5, max(1, (until - since).days)), date=since.strftime("%Y-%m-%d"),
                            sources=firms.ARCHIVE_SOURCES)
    else:
        try:
            fires = firms.fetch(box=FARM_BBOX, radius_km=None)
            ckpt.note("fires_checked", until.isoformat())
        except (http.AuthError, http.RateLimited):
            raise
        except http.ExternalError as e:   # the measured feeds must not wait for the satellites
            logger.error(f"Fires skipped: {e}")
            fires = None
    store.upsert("fire_points", fires or [])
    if not archive:   # last, so a run that stops on wind or fires asks for the same late hours again
        for r in measured:
            newest[r["station_id"]] = max(newest.get(r["station_id"], ""), r["hour"].isoformat())
        ckpt.note("station_newest", newest)
    seen = (ckpt.data.get("notes") or {}).get("fires_checked")
    known = archive or bool(seen and until - datetime.fromisoformat(seen) <= timedelta(hours=FIRES_FRESH_HOURS))
    return {"stations": len(all_stations), "obs": len(obs), "wind": len(w),
            "fires": None if fires is None else len(fires), "fires_known": known,
            "late_from": min(late).isoformat() if late else None}


def _frame(rows: list[dict], col: str = "hour") -> pd.DataFrame:
    df = pd.DataFrame(rows)
    if not df.empty and col in df:
        df[col] = pd.to_datetime(df[col], utc=True, format="ISO8601")
    return df


def load_stations(store) -> dict[str, dict]:
    """This region's stations. Rows without a region are legacy Delhi rows."""
    out = {}
    for s in store.select("kaun_stations"):
        if str(s["id"]).startswith("_"):
            continue
        region = s.get("region") or regions.DEFAULT
        if region == REGION["id"]:
            out[s["id"]] = s
    return out


def _this_region(df: pd.DataFrame, stations: dict[str, dict]) -> pd.DataFrame:
    """Keep only rows of this region's stations: one Supabase project can hold several airsheds."""
    if df.empty or "station_id" not in df:
        return df
    return df.loc[df["station_id"].isin(set(stations))]


def load_frames(store, now: datetime) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """(stations, obs, wind) for the engine's window. Read once per run: this is most of the database traffic."""
    start = (now - timedelta(days=NMF_WINDOW_DAYS + 1)).isoformat()
    stations = load_stations(store)
    obs = _this_region(_frame(store.select("hourly_obs", {"hour": f"gte.{start}"})), stations)
    wind = _this_region(_frame(store.select("wind_obs", {"hour": f"gte.{start}"})), stations)
    return stations, obs, wind


def attribute(store, now: datetime, since: datetime, frames: tuple = None, fires_known: bool = True) -> list[dict]:
    from .engine import attribute as engine

    stations, obs, wind = frames or load_frames(store, now)
    fires = store.select("fire_points", {"acq_time": f"gte.{(min(now, since) - timedelta(days=3)).isoformat()}"})
    for f in fires:
        if "bearing_from_delhi" not in f or f["bearing_from_delhi"] is None:
            from .config import DELHI_LAT, DELHI_LON
            from .ingest.firms import bearing_deg
            f["bearing_from_delhi"] = bearing_deg(DELHI_LAT, DELHI_LON, float(f["latitude"]), float(f["longitude"]))
    # fire_points also holds west Punjab for the smoke estimate; the engine's rules were set on 300 km.
    fires = [f for f in fires if f.get("dist_km") is None or float(f["dist_km"]) <= FIRE_RADIUS_KM]
    from .ingest import landuse
    recs = engine.run(obs, wind, fires, stations, since=pd.Timestamp(since),
                      landuse=landuse.load(store), fires_known=fires_known)
    store.upsert("attributions", recs)
    return recs


def publish(store, now: datetime, run_meta: dict, root: str = None, frames: tuple = None) -> list[str]:
    from .publish import board, feed, share, today
    from .publish import now as now_feed

    stations, obs, wind = frames or load_frames(store, now)
    rows = feed.distinct(store.select("attributions", {"window_start": f"gte.{(now - timedelta(days=8)).isoformat()}"}))
    paths = feed.write(feed.build(rows, stations, now=now, run_meta=run_meta), root=root)
    paths.append(now_feed.write(now_feed.build(obs, stations, now=now), root=root))
    city = today.build(obs, wind, rows, stations, now=now)
    city["farm_smoke"] = _farm_smoke(store, now, (run_meta.get("ingest") or {}).get("fires_known", True))
    paths.append(today.write(city, root=root))
    if REGION["id"] == regions.DEFAULT:
        paths += _heat(store, now, run_meta, root)
        paths.append(_stacks(store, now, run_meta, root))
    paths += _forecast(stations, obs, now, root)

    month = f"gte.{(now - timedelta(days=board.WINDOW_DAYS + 1)).isoformat()}"
    known = [r for r in feed.distinct(store.select("attributions", {"window_start": month, "confidence": "neq.low"}))
             if r["station_id"] in stations]
    reports = board.build(known, store.select("complaint_queue", {"created_at": month, "kind": "eq.citizen"}),
                          obs, now=now)
    paths.append(today.write(reports, "reports.json", root=root))
    logger.info(f"Board: {len(reports['cards'])} cards, {share.write(reports['cards'], root=root)} share pages")
    return paths


def _farm_smoke(store, now: datetime, fires_known: bool = True):
    """Is more farm smoke arriving than usual? None when the upper wind or the fire feed is unavailable."""
    from .engine import smoke
    from .ingest import aloft

    if REGION["id"] != regions.DEFAULT or not fires_known:
        return None
    try:
        wind = aloft.fetch(past_days=smoke.USUAL_DAYS + 4)
    except http.ExternalError as e:
        logger.warning(f"Farm smoke skipped: {e}")
        return None
    since = (now - timedelta(days=smoke.USUAL_DAYS + 5)).isoformat()
    fires = [f for f in store.select("fire_points", {"acq_time": f"gte.{since}"})
             if str(f.get("source", "")).startswith(smoke.SATELLITES)]
    for f in fires:
        f["acq_time"] = pd.Timestamp(f["acq_time"]).tz_convert("UTC").to_pydatetime()
    return smoke.compared(wind, fires)


def _heat(store, now: datetime, run_meta: dict, root: str = None) -> list[str]:
    """Places that keep burning and exact fires, with queued reports for the fresh ones."""
    from .ingest import heat as source
    from .publish import heat, pins, today

    snap = source.snapshot()
    live = store.select("fire_points", {"acq_time": f"gte.{snap['built']}T00:00:00+00:00"})
    feed = heat.build(snap, live, now)
    run_meta["queued_heat"] = len(heat.enqueue(feed, store, now))

    names_path = os.path.join(STATE_DIR, "pin_names.json")
    names = {}
    if os.path.exists(names_path):
        with open(names_path, encoding="utf-8") as f:
            names = json.load(f)
    exact = pins.build(pins.refresh(now), snap, now, names)
    with open(names_path, "w", encoding="utf-8") as f:
        json.dump(names, f)
    run_meta["queued_pins"] = len(pins.enqueue(exact, store, now))
    return [today.write(pins.attach(feed, exact), "heat.json", root=root), today.write(exact, "pins.json", root=root)]


def _stacks(store, now: datetime, run_meta: dict, root: str = None) -> str:
    """Factories over their own chimney limit, from the boards' public pages."""
    from .publish import stacks, today

    feed = stacks.build(stacks.refresh(now), now)
    run_meta["queued_stacks"] = len(stacks.enqueue(feed, store, now))
    return today.write(feed, "stacks.json", root=root)


def _heal(store, ckpt: Checkpoint, frames: tuple, now: datetime):
    """Refill thin days; a failure here must not cost the live hours."""
    from . import heal

    try:
        return heal.run(store, ckpt, frames[0], frames[1], now)
    except http.ExternalError as e:
        logger.warning(f"Heal skipped: {e}")
        return None


def _forecast(stations: dict, obs: pd.DataFrame, now: datetime, root: str = None) -> list[str]:
    """Forecast and modelled 'now'. The model host being down must not cost the measured feeds."""
    from .ingest import cams
    from .publish import forecast, today

    try:
        rows = cams.fetch([{"id": k, **v} for k, v in stations.items()], past_days=forecast.HISTORY_DAYS)
        log_path = os.path.join(STATE_DIR, "forecast_log.json")
        log = forecast.load_log(log_path)
        payload = forecast.build(stations, rows, obs, now=now, log=log)
        forecast.save_log(log_path, log)
        return [today.write(payload, "forecast.json", root=root)]
    except http.ExternalError as e:
        logger.warning(f"Forecast skipped: {e}")
        return []


def hourly(args) -> int:
    from .preflight import check
    from reporting import citizen, queue

    now = datetime.now(timezone.utc)
    until = _floor_hour(now)
    ckpt = Checkpoint()
    if not args.skip_preflight:
        problems = check()
        if problems:
            print("Kaun pre-flight FAILED:\n" + "\n".join(problems), file=sys.stderr)
            return EXIT_AUTH
    store = get_store()

    last = ckpt.get("ingest")
    since = last if last else until - timedelta(hours=DEFAULT_LOOKBACK_HOURS)
    # Overlap 3 h: CPCB/OpenAQ backfill late hours, and upserts are idempotent.
    since = max(since - timedelta(hours=3), until - timedelta(hours=MAX_BACKFILL_HOURS))
    meta = {"started_at": now.isoformat(), "ingest_from": since.isoformat(), "ingest_to": until.isoformat()}
    try:
        meta["ingest"] = ingest(store, ckpt, since, until)
        ckpt.set("ingest", until)
        try:  # static OSM inventory; a few stations per run, never blocks attribution
            from .ingest import landuse
            meta["landuse_refreshed"] = landuse.refresh(store, list(load_stations(store).values()))
        except Exception as e:
            logger.warning(f"Land-use refresh skipped: {e}")

        a_last = ckpt.get("attribute") or since
        fresh = a_last - timedelta(hours=6)
        frames = load_frames(store, now)
        healed = _heal(store, ckpt, frames, now)
        if healed:
            frames = load_frames(store, now)
        late = meta["ingest"].get("late_from")
        recs = attribute(store, now, min(fresh, healed or fresh, datetime.fromisoformat(late) if late else fresh), frames,
                         fires_known=meta["ingest"].get("fires_known", True))
        # Spikes found in refilled or late hours belong on the board, not in an agency's inbox weeks late.
        recs = [r for r in recs if pd.Timestamp(r["window_end"]) >= pd.Timestamp(fresh)]
        meta["attributions_this_run"] = len(recs)
        ckpt.set("attribute", until)

        meta["queued"] = len(queue.enqueue(recs, store=store))
        meta["queued_citizen"] = len(citizen.enqueue_clusters(store=store, now=now))
        publish(store, now, meta, frames=frames)
        ckpt.set("publish", until)
    except http.RateLimited as e:
        logger.error(f"Rate limited, stopping; next run resumes from checkpoint: {e}")
        return EXIT_RATE
    except http.AuthError as e:
        logger.error(f"Auth/scope failure: {e}")
        return EXIT_AUTH
    logger.info(f"Run complete: {meta}")
    return 0


def backfill(args) -> int:
    ckpt = Checkpoint()
    store = get_store()
    start = datetime.strptime(args.start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    end = datetime.strptime(args.end, "%Y-%m-%d").replace(tzinfo=timezone.utc) + timedelta(days=1)
    cur = max(start, ckpt.get("backfill") or start)
    step = timedelta(days=args.chunk_days)
    try:
        while cur < end:
            nxt = min(cur + step, end)
            logger.info(f"Backfill {cur:%Y-%m-%d} -> {nxt:%Y-%m-%d}")
            ingest(store, ckpt, cur, nxt, archive=True)
            ckpt.set("backfill", nxt)
            cur = nxt
        recs = attribute(store, end, start)
        logger.info(f"Backfill attributed {len(recs)} windows")
    except http.RateLimited as e:
        logger.error(f"Rate limited at {cur:%Y-%m-%d}; rerun to resume: {e}")
        return EXIT_RATE
    except http.AuthError as e:
        logger.error(f"Auth/scope failure: {e}")
        return EXIT_AUTH
    return 0


def demo(args) -> int:
    """Synthetic end-to-end run in a temp dir. Output is marked synthetic and never published."""
    from . import synthetic
    from .engine import attribute as engine
    from .publish import voice
    from reporting import evidence

    root = args.out or tempfile.mkdtemp(prefix="kaun-demo-")
    store = LocalStore(os.path.join(root, "db"))
    obs, wind = synthetic.generate()
    store.upsert("kaun_stations", [{"id": k, **v, "active": True} for k, v in synthetic.STATIONS.items()])
    store.upsert("hourly_obs", obs.to_dict("records"))
    store.upsert("wind_obs", wind.to_dict("records"))
    recs = engine.run(obs, wind, [], synthetic.STATIONS)
    for r in recs:
        print(f"[{r['confidence']:>6}] {r['summary_en']}")
    best = next((r for r in recs if r["confidence"] == "high"), None)
    if best:
        print("\nEvidence pack:", evidence.build(best, root=root)["dir"])
        lat, lon = best["latitude"], best["longitude"]
        now = datetime.fromisoformat(best["window_end"])
        print("Voice (en):", voice.answer(lat, lon, "en", records=recs, now=now))
        print("Voice (hi):", voice.answer(lat, lon, "hi", records=recs, now=now))
    print(f"\nSYNTHETIC demo output in {root} (not real data, not published)")
    return 0


def main():
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    ap = argparse.ArgumentParser(description="Kaun? pollution attribution")
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hourly")
    h.add_argument("--skip-preflight", action="store_true")
    b = sub.add_parser("backfill")
    b.add_argument("--start", required=True)
    b.add_argument("--end", required=True)
    b.add_argument("--chunk-days", type=int, default=3)
    d = sub.add_parser("demo")
    d.add_argument("--out")
    args = ap.parse_args()
    sys.exit({"hourly": hourly, "backfill": backfill, "demo": demo}[args.cmd](args))


if __name__ == "__main__":
    main()
