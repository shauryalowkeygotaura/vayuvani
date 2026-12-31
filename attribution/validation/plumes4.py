"""
Plume test, round 4: a fixed list of large sites within 200 km of Delhi, with placebos.
Rules in PLUME_RULES_4.md. Places in reference/plume_places.csv; the scorer sees only codes.

    python -m attribution.validation.plumes4 plan
    python -m attribution.validation.plumes4 wind ROOT NEW          (round 2's winds are reused)
    python -m attribution.validation.plumes4 days ROOT NEW          (counts usable days, shows no NO2 value)
    python -m attribution.validation.plumes4 score ROOT NEW OUT.json
    python -m attribution.validation.plumes4 follow ROOT NEW GENERATION.csv OUT.json CODE ...  (round 3 test)

ROOT holds the map folders of rounds 2 and 3 (read only). NEW holds the new winds.
"""

import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy.stats import norm

from .. import http
from . import plumes as p
from . import plumes2 as q
from . import plumes3 as t

PLACES = Path(__file__).parent / "reference" / "plume_places.csv"
FIRST, HELD = (2021, 2025, 2026), (2023, 2024)  # winters by first year
# Cities of 500,000 or more (Census 2011). Radius of the built-up area in km: Delhi 15, others 6.
CITIES = {"Delhi": (28.61, 77.23), "Ghaziabad": (28.67, 77.42), "Faridabad": (28.4211, 77.3078),
          "Gurugram": (28.456, 77.029), "Noida": (28.57, 77.32), "Meerut": (28.98, 77.71),
          "Agra": (27.18, 78.02), "Aligarh": (27.8883, 78.0731), "Moradabad": (28.8319, 78.7764),
          "Saharanpur": (29.9639, 77.5458), "Firozabad": (27.1566, 78.3961),
          "Dehradun": (30.3245, 78.0339)}
# Other large sources outside the list, kept clear of decoys and placebos only.
OTHER = [(29.924, 75.237), (27.7914, 75.3329), (28.2283, 79.2427)]
SITE_R, CORNER, MERGE = 2.0, 36.4, 10.0  # km; CORNER: far corner of the boxes
MIN_DECOYS, SHUFFLES, FAMILY = 99, 1000, 0.05


def dist(a, b):
    return math.hypot(*map(float, p.km(*a, *b)))


def places():
    with open(PLACES, newline="", encoding="utf8") as f:
        return [{**r, "at": (float(r["lat"]), float(r["lon"]))} for r in csv.DictReader(f)]


def radius(name):
    return 15.0 if name == "Delhi" else 6.0


def bands(at, rows):
    """Wind lines to leave out for a place: [(line bearing, half width)]; None if one source is too close."""
    out = []
    near = [(c, radius(n), 10.0) for n, c in CITIES.items()]
    near += [(r["at"], SITE_R, 0.0) for r in rows if r["source"] == "1" and r["at"] != at]
    for c, r, _ in near:
        d = dist(c, at)
        if d > CORNER + 10 + r:
            continue
        if d <= p.HALF + r:
            return None
        e, n = map(float, p.km(*c, *at))
        out.append((math.degrees(math.atan2(e, n)) % 180,
                    max(q.OFF_AXIS, math.degrees(math.asin((p.HALF + r) / d)))))
    return out


def keeps(cut, wind_from):
    """True when no listed neighbour is upwind or downwind."""
    return all(abs((wind_from - line + 90) % 180 - 90) > half for line, half in cut)


def decoys(rows):
    grid = q.decoys() + [(30.15, 75.25 + 0.25 * i) for i in range(9)] + [(27.4 + 0.25 * i, 78.67) for i in range(8)]
    grid = [(round(a, 2), round(o, 2)) for a, o in grid]
    clear = [r["at"] for r in rows if r["source"] == "1"] + list(CITIES.values()) + OTHER
    return [g for g in grid if all(dist(g, k) >= p.MIN_KM for k in p.KNOWN)
            and all(dist(g, c) >= 20 for c in clear)]


def inside(at):
    """True when both boxes stay on the held maps for every wind."""
    return (26.936 + CORNER / 110.57 <= at[0] <= 30.506 - CORNER / 110.57
            and all(74.503 <= at[1] + s * CORNER / (111.32 * math.cos(math.radians(at[0]))) <= 79.053 for s in (1, -1)))


def judged(rows):
    """Places that can get a verdict at all: no source too close, boxes on the maps."""
    return [r for r in rows if inside(r["at"]) and bands(r["at"], rows) is not None]


def key(pt):
    return f"{pt[0]},{pt[1]}"


def fetch_wind(old, root, chunk=30):
    """Round 2's wind (same service, hour and height), resumable; places first."""
    rows = places()
    pts = [r["at"] for r in judged(rows)] + decoys(rows)
    for y in (2026, 2025, 2024, 2023, 2021):
        out = root / f"wind4_{y}.json"
        have = json.loads(out.read_text()) if out.exists() else {}
        prior = t.folder(old, y) / "wind2.json"
        if prior.exists():
            have = {**{k: v for k, v in json.loads(prior.read_text()).items() if k in map(key, pts)}, **have}
        todo, (a, b) = [x for x in pts if key(x) not in have], t.span(y)
        for i in range(0, len(todo), chunk):
            part = todo[i:i + chunk]
            data = http.get_json(p.ARCHIVE, params={
                "latitude": ",".join(str(x[0]) for x in part),
                "longitude": ",".join(str(x[1]) for x in part),
                "start_date": str(a), "end_date": str(b), "timezone": "UTC",
                "hourly": "wind_speed_100m,wind_direction_100m", "wind_speed_unit": "ms"}, timeout=90)
            data = data if isinstance(data, list) else [data]
            if len(data) != len(part):
                raise http.BadResponse("wind: wrong number of points")
            for x, item in zip(part, data):
                h = item["hourly"]
                have[key(x)] = {d[:10]: [s, w] for d, s, w in
                                zip(h["time"], h["wind_speed_100m"], h["wind_direction_100m"])
                                if d[11:13] == "08" and s is not None and w is not None}
            out.write_text(json.dumps(have))
            print("wind", y, len(have), flush=True)
            time.sleep(62)
        out.write_text(json.dumps(have))


def load(folders):
    maps = []
    for folder in folders:
        for f in sorted(folder.glob("NO2_*.npz")):
            with np.load(f) as z:
                maps += [(f.stem[4:], z["v" + k[1:]], z["a" + k[1:]], z["o" + k[1:]])
                         for k in z.files if k[0] == "v"]
    return maps


def shuffles(mine, at, winds, used, seed=1):
    """Means with the site's own winds dealt out to the wrong days (each map and wind pair worked out once)."""
    maps = [m for m in mine if m[0] in set(used)]
    pair = {(i, d): p.contrast(g, la, lo, *at, winds[d][1]) for i, (_, g, la, lo) in enumerate(maps) for d in used}
    by, rng, out = {d: [i for i, m in enumerate(maps) if m[0] == d] for d in used}, np.random.default_rng(seed), []
    for _ in range(SHUFFLES):
        vals = []
        for d, e in zip(used, rng.permutation(used)):
            v = [pair[i, e] for i in by[d] if pair[i, e] is not None]
            if v:
                vals.append(np.mean(v))
        out.append(float(np.mean(vals)))
    return out


def judge(site, others, shuffled, tests, seed=0):
    """Round 2's four points for one period, with the interval and the shuffles corrected for the whole list."""
    v = np.asarray(site, float)
    out = {"days": len(v), "decoys": len(others)}
    if len(v) < p.MIN_DAYS or len(others) < MIN_DECOYS:
        return {**out, "pass": None}
    a, m = FAMILY / tests, v.mean()
    low = np.percentile(np.random.default_rng(seed).choice(v, (20000, len(v))).mean(1), 100 * a / 2)
    pd = (1 + sum(o >= m for o in others)) / (1 + len(others))
    ps = (1 + sum(s >= m for s in shuffled)) / (1 + len(shuffled))
    out.update(mean=float(m), low=float(low), decoy_max=float(max(others)), p_decoys=pd, p_shuffles=ps)
    return {**out, "pass": bool(low > 0 and pd <= 0.01 and ps <= a)}


def both(total, sums, tests):
    """Whole-list check: the two period means added, in spreads of the same sum over decoys."""
    s = np.asarray(sums)
    mid = np.median(s)
    spread = max(s.std(ddof=1), 1.4826 * np.median(np.abs(s - mid)))
    z = float((total - mid) / spread)
    return {"z": z, "z_needed": float(norm.isf(FAMILY / tests)), "ok": bool(z >= norm.isf(FAMILY / tests))}


def verdict(first, held, whole):
    if first["pass"] is None or held["pass"] is None:
        return "NOT ENOUGH DAYS"
    return "PASS" if first["pass"] and held["pass"] and whole["ok"] else "FAIL"


def usable(root, new, years, rows):
    """Daily values and winds of every judged place and decoy, no direction filter yet."""
    maps, wind = load([t.folder(root, y) for y in years]), {}
    for y in years:
        for k, days in json.loads((new / f"wind4_{y}.json").read_text()).items():
            wind.setdefault(k, {}).update(days)
    pts = {r["code"]: r["at"] for r in judged(rows)}
    pts.update({f"D{i:03d}": d for i, d in enumerate(decoys(rows))})
    out = {}
    for c, at in pts.items():
        mine = q.near(maps, at)
        out[c] = (q.daily(mine, at, wind[key(at)]), wind[key(at)], mine if c[0] != "D" else None)
    return out


def score(root, new):
    rows = places()
    todo = [r for r in judged(rows) if not r["started"]]
    n, per = len(todo), {}
    for name, years in (("first", FIRST), ("held", HELD)):
        per[name] = usable(root, new, years, rows)
    ds, out = [c for c in per["first"] if c[0] == "D"], {"tests": n, "places": {}}

    def means(which, cut, least=p.MIN_DAYS):
        got = {}
        for c in ds:
            days, winds, _ = per[which][c]
            v = [x for d, x in days.items() if keeps(cut, winds[d][1])]
            if len(v) >= least:
                got[c] = float(np.mean(v))
        return got

    def one(at, code, cut):
        res, dec, tot = {}, {}, 0.0
        for which in ("first", "held"):
            days, winds, mine = per[which][code]
            use = {d: x for d, x in days.items() if keeps(cut, winds[d][1])}
            dec[which] = {c: m for c, m in means(which, cut).items() if c != code}
            shuf = shuffles(mine, at, winds, sorted(use)) if mine and len(use) >= p.MIN_DAYS else []
            res[which] = judge(list(use.values()), list(dec[which].values()), shuf, n)
            tot += res[which].get("mean", math.nan)
        common = set(dec["first"]) & set(dec["held"])
        res["whole"] = both(tot, [dec["first"][c] + dec["held"][c] for c in common], n) if tot == tot else {"ok": False}
        return {**res, "verdict": verdict(res["first"], res["held"], res["whole"])}

    for r in todo:
        cut = bands(r["at"], rows)
        got = one(r["at"], r["code"], cut)
        if got["verdict"] == "NOT ENOUGH DAYS" and cut:
            got["verdict"] = "CANNOT SEPARATE"
        got["filter"] = [[round(a), round(b)] for a, b in cut]
        got["unfiltered"] = {w: [len(per[w][r["code"]][0]), float(np.mean(list(per[w][r["code"]][0].values())))]
                             for w in per if per[w][r["code"]][0]}
        got["daily"] = {w: {d: round(x * 1e5, 3) for d, x in per[w][r["code"]][0].items()} for w in per}
        out["places"][r["code"]] = got
        print(r["code"], got["verdict"], flush=True)

    # Every decoy through the rank and whole-list points: how often does a place with nothing listed pass?
    a, b = means("first", []), means("held", [])
    common, lucky = sorted(set(a) & set(b)), []
    for c in common:
        rest = [x for x in common if x != c]
        ok = all(1 + sum(m[x] >= m[c] for x in rest) <= 0.01 * (1 + len(rest)) for m in (a, b))
        if ok and both(a[c] + b[c], [a[x] + b[x] for x in rest], n)["ok"]:
            lucky.append(c)
    grid = dict(zip(ds, decoys(rows)))
    out["decoys"] = {"n": len(common), "passing": [grid[c] for c in lucky],
                     "r_between_periods": float(np.corrcoef([a[c] for c in common], [b[c] for c in common])[0, 1]),
                     "means": {c: [grid[c], a[c], b[c]] for c in common}}

    # Plants that started: change from 2023-24 (off) to 2025-26 and 2026-27 (on), against the same change at decoys.
    out["started"] = {}
    for r in (r for r in judged(rows) if r["started"]):
        def split(c):
            v = {**per["held"][c][0], **per["first"][c][0]}
            return [np.array([x for d, x in v.items() if t.winter(d) in years]) for years in ((2023,), (2025, 2026))]
        off, on = split(r["code"])
        if min(len(off), len(on)) < p.MIN_DAYS:
            out["started"][r["code"]] = {"days_off": len(off), "days_on": len(on), "verdict": "NOT ENOUGH DAYS"}
            continue
        change = float(on.mean() - off.mean())
        others = [float(b_.mean() - a_.mean()) for a_, b_ in map(split, ds) if min(len(a_), len(b_)) >= p.MIN_DAYS]
        rng = np.random.default_rng(0)
        low = float(np.percentile(rng.choice(on, (20000, len(on))).mean(1)
                                  - rng.choice(off, (20000, len(off))).mean(1), 1.25))
        pd = (1 + sum(o >= change for o in others)) / (1 + len(others))
        enough = min(len(on), len(off)) >= p.MIN_DAYS and len(others) >= MIN_DECOYS
        out["started"][r["code"]] = {
            "days_off": len(off), "days_on": len(on), "mean_off": float(off.mean()), "mean_on": float(on.mean()),
            "change": change, "low": low, "decoys": len(others), "decoy_max": max(others), "p_decoys": pd,
            "verdict": ("PASS" if low > 0 and pd <= 0.01 else "FAIL") if enough else "NOT ENOUGH DAYS"}
    return out


STATION = {"Rajiv Gandhi station, Khedar (Hisar)": "RAJIV GANDHI TPS",
           "Yamunanagar power station and paper mill": "YAMUNA NAGAR TPS"}


def follow(root, new, generation, code):
    """Round 3's test for one passing place: does its plume follow its published output? Nine winters."""
    rows = places()
    r = next(x for x in rows if x["code"] == code)
    cut, days = bands(r["at"], rows), {}
    t.PLANTS = {code: [STATION[r["name"]]]}
    for y in t.YEARS:
        store = new / f"wind_{code}_{y}.json"
        if not store.exists():
            a, b = t.span(y)
            h = http.get_json(p.ARCHIVE, params={
                "latitude": r["at"][0], "longitude": r["at"][1], "start_date": str(a), "end_date": str(b),
                "timezone": "UTC", "hourly": "wind_speed_100m,wind_direction_100m",
                "wind_speed_unit": "ms"}, timeout=90)["hourly"]
            store.write_text(json.dumps({d[:10]: [s, w] for d, s, w in zip(
                h["time"], h["wind_speed_100m"], h["wind_direction_100m"])
                if d[11:13] == "08" and s is not None and w is not None}))
        wind = json.loads(store.read_text())
        got = q.daily(q.near(load([t.folder(root, y)]), r["at"]), r["at"], wind, lambda w: keeps(cut, w))
        days.update({d: (c, wind[d][0]) for d, c in got.items()})
    out = t.output(generation)
    use = sorted(d for d in days if d in out[code])
    c, wind = (np.array([days[d][k] for d in use]) for k in (0, 1))
    res = t.judge(use, c, wind, code, out)
    res["size"] = t.size(use, c, wind, np.array([out[code][d] for d in use]))
    return res


def count(root, new):
    """Usable days left for each judged place after its filter, before any NO2 value is printed."""
    rows = places()
    for name, years in (("first", FIRST), ("held", HELD)):
        got = usable(root, new, years, rows)
        for r in rows:
            if r["code"] in got:
                cut, (days, winds, _) = bands(r["at"], rows), got[r["code"]]
                dec = [sum(keeps(cut, w[d][1]) for d in v) for c, (v, w, _) in got.items() if c[0] == "D"]
                print(name, r["code"], len(days), sum(keeps(cut, winds[d][1]) for d in days),
                      "decoys", sum(x >= p.MIN_DAYS for x in dec), flush=True)


if __name__ == "__main__":
    verb = sys.argv[1]
    if verb == "plan":
        rows_ = places()
        for r_ in rows_:
            print(r_["code"], r_["at"], None if (b_ := bands(r_["at"], rows_)) is None
                  else [(round(x), round(y)) for x, y in b_])
        print("decoys", len(decoys(rows_)))
    elif verb == "wind":
        fetch_wind(Path(sys.argv[2]), Path(sys.argv[3]))
    elif verb == "days":
        count(Path(sys.argv[2]), Path(sys.argv[3]))
    elif verb == "follow":
        got_ = [follow(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], c_) for c_ in sys.argv[6:]]
        print(json.dumps(got_, indent=1))
        Path(sys.argv[5]).write_text(json.dumps(got_, indent=0))
    else:
        Path(sys.argv[4]).write_text(json.dumps(score(Path(sys.argv[2]), Path(sys.argv[3])), indent=0))
