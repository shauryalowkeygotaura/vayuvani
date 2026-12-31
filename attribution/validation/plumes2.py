"""
Plume test, round 2: more sites, more winters, one correction for all tests.
Rules in PLUME_RULES_2.md. Maps, wind turning and boxes come from plumes.py.

    python -m attribution.validation.plumes2 fetch ROOT WINTER [NO2|SO2]
    python -m attribution.validation.plumes2 wind ROOT WINTER
    python -m attribution.validation.plumes2 score ROOT OUT.json [SO2]
"""

import json
import math
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
from scipy import stats

from .. import http
from . import plumes as p

WINTERS = {"2021-22": (date(2021, 10, 1), date(2022, 2, 28)),
           "2025-26": (date(2025, 10, 1), date(2026, 2, 28)),
           "2026-27": (date(2026, 10, 1), date(2026, 12, 22))}  # last settled day
SITES = {"Jharli": (28.49, 76.36), "Panipat": (29.40, 76.88), "Dadri": (28.60, 77.61)}
DELHI, OFF_AXIS = (28.61, 77.23), 40.0
TESTS = [("Jharli", ["2026-27"], "NO2"), ("Panipat", ["2021-22"], "NO2"),
         ("Panipat", ["2026-27"], "NO2"), ("Dadri", ["2021-22", "2025-26", "2026-27"], "NO2"),
         ("Jharli", ["2021-22"], "SO2")]
ALPHA = 0.05 / len(TESTS)
MIN_DECOYS, SHUFFLES = 99, 1000  # fewer than 99 decoys cannot reach ALPHA = 0.01


def decoys(step=0.25):
    return [(round(float(a), 2), round(float(o), 2))
            for a in np.arange(27.4, 30.01, step) for o in np.arange(75.0, 78.61, step)
            if all(math.hypot(*map(float, p.km(a, o, *k))) >= p.MIN_KM for k in p.KNOWN)]


def ring():
    """Points as far from Delhi as Dadri, 20 km or more from every other listed source."""
    r = math.hypot(*map(float, p.km(*SITES["Dadri"], *DELHI)))
    out = []
    for b in range(0, 360, 30):
        lat = DELHI[0] + r * math.cos(math.radians(b)) / 110.57
        lon = DELHI[1] + r * math.sin(math.radians(b)) / (111.32 * math.cos(math.radians(DELHI[0])))
        if all(math.hypot(*map(float, p.km(lat, lon, *k))) >= 20 for k in p.KNOWN if k != (28.63, 77.21)):
            out.append((round(lat, 3), round(lon, 3)))
    return out


def points():
    return list(SITES.values()) + ring() + decoys()


def off_axis(point, wind_from):
    """True when Delhi is neither upwind nor downwind of the point."""
    e, n = map(float, p.km(*DELHI, *point))
    gap = abs((wind_from - math.degrees(math.atan2(e, n)) + 90) % 180 - 90)
    return gap > OFF_AXIS


def fetch_wind(cache, winter, chunk=30):
    """Wind for every point, saved after each chunk so a stopped run resumes."""
    out = cache / "wind2.json"
    rows = json.loads(out.read_text()) if out.exists() else {}
    pts, (start, end) = [q for q in points() if f"{q[0]},{q[1]}" not in rows], WINTERS[winter]
    for i in range(0, len(pts), chunk):
        part = pts[i:i + chunk]
        data = http.get_json(p.ARCHIVE, params={
            "latitude": ",".join(str(q[0]) for q in part),
            "longitude": ",".join(str(q[1]) for q in part),
            "start_date": str(start), "end_date": str(end), "timezone": "UTC",
            "hourly": "wind_speed_100m,wind_direction_100m", "wind_speed_unit": "ms"}, timeout=90)
        if not isinstance(data, list) or len(data) != len(part):
            raise http.BadResponse("wind: wrong number of points")
        for q, item in zip(part, data):
            h = item["hourly"]
            rows[f"{q[0]},{q[1]}"] = {
                t[:10]: [s, d] for t, s, d in
                zip(h["time"], h["wind_speed_100m"], h["wind_direction_100m"])
                if t[11:13] == "08" and s is not None and d is not None}
        out.write_text(json.dumps(rows))
        print("wind", winter, len(rows), flush=True)
        if i + chunk < len(pts):
            time.sleep(62)  # the free service counts points times days, per minute


def load(root, winters, gas):
    maps, wind = [], {}
    for w in winters:
        for f in sorted((root / f"plumes_{w}").glob(f"{gas}_*.npz")):
            with np.load(f) as z:
                maps += [(f.stem[4:], z["v" + k[1:]], z["a" + k[1:]], z["o" + k[1:]])
                         for k in z.files if k[0] == "v"]
        for k, days in json.loads((root / f"plumes_{w}" / "wind2.json").read_text()).items():
            wind.setdefault(k, {}).update(days)
    return maps, wind


def near(maps, point, reach=0.45):
    """Cut each map to the cells the boxes can touch: same score, far less work."""
    out = []
    for day, g, la, lo in maps:
        a, o = np.abs(la - point[0]) < reach, np.abs(lo - point[1]) < reach
        out.append((day, g[np.ix_(a, o)], la[a], lo[o]))
    return out


def daily(maps, point, winds, keep=None):
    by_day = {}
    for day, g, la, lo in maps:
        if day in winds and winds[day][0] >= p.MIN_WIND and (keep is None or keep(winds[day][1])):
            c = p.contrast(g, la, lo, *point, winds[day][1])
            if c is not None:
                by_day.setdefault(day, []).append(c)
    return {d: float(np.mean(v)) for d, v in by_day.items()}


def judge(site, others, shuffled, seed=0):
    site, rng = np.asarray(site, float), np.random.default_rng(seed)
    out = {"days": len(site), "decoys": len(others)}
    if len(site) < p.MIN_DAYS or len(others) < MIN_DECOYS:
        return {**out, "verdict": "NOT ENOUGH DATA"}
    m = site.mean()
    low = np.percentile(rng.choice(site, (10000, len(site))).mean(1), 100 * ALPHA / 2)
    pd = (1 + sum(o >= m for o in others)) / (1 + len(others))
    ps = (1 + sum(s >= m for s in shuffled)) / (1 + len(shuffled))
    out.update(mean=float(m), low=float(low), decoy_median=float(np.median(others)),
               decoy_max=float(max(others)), p_decoys=pd, p_shuffles=ps)
    return {**out, "verdict": "PASS" if low > 0 and pd <= ALPHA and ps <= ALPHA else "FAIL"}


def run_test(root, name, winters, gas):
    maps, wind = load(root, winters, gas)
    key = lambda q: f"{q[0]},{q[1]}"
    point = SITES[name]
    keep = (lambda d: off_axis(point, d)) if name == "Dadri" else None
    mine = near(maps, point)
    site = daily(mine, point, wind[key(point)], keep)
    every = [daily(near(maps, q), q, wind[key(q)], keep) for q in decoys()]
    every = [d for d in every if len(d) >= p.MIN_DAYS]
    rng, used, shuffled = np.random.default_rng(1), sorted(site), []
    for _ in range(SHUFFLES if len(used) >= p.MIN_DAYS else 0):
        mixed = {d: wind[key(point)][e] for d, e in zip(used, rng.permutation(used))}
        got = daily(mine, point, mixed)
        shuffled.append(float(np.mean(list(got.values()))))
    out = {"site": name, "winters": winters, "gas": gas, "maps": len(maps),
           **judge(list(site.values()), [np.mean(list(d.values())) for d in every], shuffled)}
    if name == "Dadri":
        out["unfiltered"] = summary(daily(mine, point, wind[key(point)]))
        out["ring"] = [{"point": q, **summary(daily(near(maps, q), q, wind[key(q)],
                                                    lambda d, q=q: off_axis(q, d)))} for q in ring()]
    return out, site, every


def summary(days):
    v = list(days.values())
    return {"days": len(v), "mean": float(np.mean(v)) if v else None}


def seen(x, bar):
    """The monthly check on rows of daily values: mean over the decoy bar, and clearly above zero."""
    m, se = x.mean(-1), x.std(-1, ddof=1) / math.sqrt(x.shape[-1])
    return (m > bar) & (m - stats.t.ppf(0.975, x.shape[-1] - 1) * se > 0)


def days_needed(site, every, draws=2000, seed=2):
    """How often n random days are enough to see the site, and how often a decoy is 'seen'."""
    rng, v, rows = np.random.default_rng(seed), np.array(list(site.values())), []
    pools = [np.array(list(d.values())) for d in every]
    for n in range(4, min(40, len(v)) + 1):
        picks = [rng.choice(q, (200, n)) for q in pools]
        bar = np.percentile(np.concatenate([x.mean(1) for x in picks]), 95)
        half = np.percentile(np.concatenate([x.mean(1) for x in picks[::2]]), 95)
        rows.append({"n": n, "seen": float(seen(rng.choice(v, (draws, n)), bar).mean()), "bar": float(bar),
                     "false_alarm": float(np.mean([seen(x, half).mean() for x in picks[1::2]]))})
    # First n from which every larger n also holds, so one lucky n cannot win.
    need = {f"{q:.0%}": next((r["n"] for i, r in enumerate(rows)
                              if all(s["seen"] >= q for s in rows[i:])), None) for q in (0.8, 0.9)}
    return {"need": need, "rows": rows}


def months(site, every, need):
    """The same check on real calendar months."""
    out = []
    for m in sorted({d[:7] for d in site}):
        v = np.array([x for d, x in site.items() if d[:7] == m])
        others = [[x for d, x in q.items() if d[:7] == m] for q in every]
        others = [np.mean(o) for o in others if len(o) >= max(4, len(v) // 2)]
        ok = len(v) >= 4 and len(others) >= 20
        out.append({"month": m, "days": len(v), "enough": need is not None and len(v) >= need,
                    "seen": bool(seen(v, np.percentile(others, 95))) if ok else None})
    return out


def score(root, gas):
    out = {"alpha": ALPHA, "tests": [], "monthly": []}
    for name, winters, g in TESTS:
        if g != gas:
            continue
        res, site, every = run_test(root, name, winters, g)
        out["tests"].append(res)
        print(json.dumps(res), flush=True)
    if gas == "NO2":
        for name in ("Jharli", "Panipat"):
            for w in WINTERS:
                _, site, every = run_test(root, name, [w], gas)
                d = days_needed(site, every)
                d.update(site=name, winter=w, months=months(site, every, d["need"]["90%"]))
                out["monthly"].append(d)
                print(name, w, len(site), d["need"], d["months"], flush=True)
    return out


if __name__ == "__main__":
    verb, base = sys.argv[1], Path(sys.argv[2])
    gas_name = sys.argv[4] if len(sys.argv) > 4 else "NO2"
    if verb == "score":
        Path(sys.argv[3]).write_text(json.dumps(score(base, gas_name), indent=1))
    else:
        folder = base / f"plumes_{sys.argv[3]}"
        folder.mkdir(parents=True, exist_ok=True)
        if verb == "wind":
            fetch_wind(folder, sys.argv[3])
        else:
            p.START, p.END = WINTERS[sys.argv[3]]
            (folder / "wind.json").touch()  # round 1 wind is not used here
            p.fetch(folder, gas_name)
