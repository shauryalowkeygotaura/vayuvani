"""
Plume test, round 3: does the plume shrink when the plant makes less power?
Rules in PLUME_RULES_3.md. Daily output comes from generation.py.

    python -m attribution.validation.plumes3 fetch ROOT 2022 2023 ...   (winters by first year)
    python -m attribution.validation.plumes3 wind ROOT 2022 2023 ...
    python -m attribution.validation.plumes3 power ROOT GENERATION.csv 2021 ...  (never joins the two)
    python -m attribution.validation.plumes3 score ROOT GENERATION.csv OUT.json
"""

import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

from .. import http
from . import plumes as p
from . import plumes2 as q

YEARS = list(range(2018, 2027))
PLANTS = {"Jharli": ["MAHATMA GANDHI TPS", "INDIRA GANDHI STPP"], "Panipat": ["PANIPAT TPS"]}
BLOCK, MIN_SHIFT, BOOT, SHIFTS = 14, 15, 2000, 1000


def span(year):
    last = date(2026, 12, 22) if year == 2026 else date(year + 1, 3, 1) - timedelta(1)
    return date(year, 10, 1), last


def folder(root, year):
    return root / f"plumes_{year}-{(year + 1) % 100:02d}"


def winter(day):
    return int(day[:4]) - (day[5:7] < "06")


def fetch_wind(root, year):
    out = folder(root, year) / "wind3.json"
    if out.exists():
        return
    a, b = span(year)
    data = http.get_json(p.ARCHIVE, params={
        "latitude": ",".join(str(q.SITES[s][0]) for s in PLANTS),
        "longitude": ",".join(str(q.SITES[s][1]) for s in PLANTS),
        "start_date": str(a), "end_date": str(b), "timezone": "UTC",
        "hourly": "wind_speed_100m,wind_direction_100m", "wind_speed_unit": "ms"}, timeout=90)
    if not isinstance(data, list) or len(data) != len(PLANTS):
        raise http.BadResponse("wind: wrong number of points")
    out.write_text(json.dumps({s: {
        t[:10]: [v, d] for t, v, d in zip(x["hourly"]["time"], x["hourly"]["wind_speed_100m"],
                                          x["hourly"]["wind_direction_100m"])
        if t[11:13] == "08" and v is not None and d is not None} for s, x in zip(PLANTS, data)}))


def plume_days(root, years):
    """{site: {day: (contrast, wind speed)}} for the usable days, one winter in memory at a time."""
    out = {s: {} for s in PLANTS}
    for y in years:
        wind, maps = json.loads((folder(root, y) / "wind3.json").read_text()), []
        for f in sorted(folder(root, y).glob("NO2_*.npz")):
            with np.load(f) as z:
                maps += [(f.stem[4:], z["v" + k[1:]], z["a" + k[1:]], z["o" + k[1:]])
                         for k in z.files if k[0] == "v"]
        for s in PLANTS:
            got = q.daily(q.near(maps, q.SITES[s]), q.SITES[s], wind[s])
            out[s].update({d: (c, wind[s][d][0]) for d, c in got.items()})
    return out


def output(path):
    """{station: {day: million units}}, with the Jharli pair summed under its site name."""
    rows = defaultdict(dict)
    with (gzip.open if str(path).endswith(".gz") else open)(path, "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["actual_mu"] != "":
                rows[r["station"]][r["date"]] = float(r["actual_mu"])
    for site, names in PLANTS.items():
        both = set.intersection(*(set(rows[n]) for n in names))
        rows[site] = {d: sum(rows[n][d] for n in names) for d in both}
    return dict(rows)


def design(days, wind):
    """Columns to control for: wind speed rank, calendar month, winter."""
    cols = [np.ones(len(days)), rankdata(wind)]
    for key in ([d[5:7] for d in days], [winter(d) for d in days]):
        cols += [np.array([k == v for k in key], float) for v in sorted(set(key))[1:]]
    return np.column_stack(cols)


def left(y, x):
    return y - x @ np.linalg.lstsq(x, y, rcond=None)[0]


def track(c, g, x):
    """Rank correlation of plume and output with the columns of x taken out of both."""
    a, b = left(rankdata(c), x), left(rankdata(g), x)
    size = math.sqrt((a @ a) * (b @ b))
    return float(a @ b / size) if size > 1e-9 else 0.0


def blocks(days):
    """Row numbers grouped in calendar blocks of BLOCK days, never across winters."""
    out = defaultdict(list)
    for i, d in enumerate(days):
        out[winter(d), (date.fromisoformat(d) - span(winter(d))[0]).days // BLOCK].append(i)
    return [np.array(v) for v in out.values()]


def draws(days, n, seed=0):
    rng, b = np.random.default_rng(seed), blocks(days)
    for _ in range(n):
        yield np.concatenate([b[i] for i in rng.integers(0, len(b), len(b))])


def moved(days, series, rng):
    """Output for `days` with each winter's series slid round by its own random number of days."""
    out = {}
    for y in {winter(d) for d in days}:
        a, b = span(y)
        have = [d for d in (str(a + timedelta(i)) for i in range((b - a).days + 1)) if d in series]
        k = int(rng.integers(MIN_SHIFT, len(have) - MIN_SHIFT + 1))
        out.update({d: series[have[(i + k) % len(have)]] for i, d in enumerate(have)})
    return np.array([out[d] for d in days])


def judge(days, c, wind, site, out, boot=BOOT, shifts=SHIFTS, seed=0):
    """The main test of PLUME_RULES_3.md."""
    g, x = np.array([out[site][d] for d in days]), design(days, wind)
    r = track(c, g, x)
    # Drawn blocks keep the full-sample design columns; lstsq copes with any that become empty.
    boots = [track(c[i], g[i], x[i]) for i in draws(days, boot, seed)]
    rng = np.random.default_rng(seed + 1)
    slid = [track(c, moved(days, out[site], rng), x) for _ in range(shifts)]
    others = {}
    for name, series in out.items():
        if name in PLANTS or name in PLANTS[site]:
            continue
        keep = np.array([d in series for d in days])
        if keep.mean() >= 0.9:
            sub = [d for d, k in zip(days, keep) if k]
            others[name] = track(c[keep], np.array([series[d] for d in sub]), design(sub, wind[keep]))
    low, high = np.percentile(boots, [2.5, 97.5])
    res = {"site": site, "days": len(days), "r": r, "low": float(low), "high": float(high),
           "beats_shifts": float(np.mean(r > np.array(slid))),
           "beats_plants": float(np.mean([r > v for v in others.values()])) if others else 0.0,
           "others": {k: round(v, 3) for k, v in sorted(others.items(), key=lambda t: -t[1])}}
    ok = low > 0 and res["beats_shifts"] >= 0.95 and res["beats_plants"] >= 0.95 and len(others) >= 19
    return {**res, "verdict": "PASS" if ok else "FAIL"}


def size(days, c, wind, g, boot=BOOT):
    """Low against high output days (thirds of each winter), and the share that moves with output."""
    x, fit, year = design(days, wind), {}, np.array([winter(d) for d in days])

    def one(i):
        xi, ci, gi, yi = x[i], c[i], g[i], year[i]
        low, high = np.zeros(len(i), bool), np.zeros(len(i), bool)
        for y in set(yi):
            lo, hi = np.percentile(gi[yi == y], [100 / 3, 200 / 3])
            if hi > lo:  # a winter with no change in output says nothing here
                low |= (yi == y) & (gi <= lo)
                high |= (yi == y) & (gi >= hi)
        flat = left(ci, xi) + ci.mean()  # the plume with wind, month and winter taken out
        a, b = flat[low].mean(), flat[high].mean()
        gr = left(gi, xi)
        slope = (gr @ ci) / (gr @ gr)
        return [a, b, 1 - a / b, gi[low].mean(), gi[high].mean(), slope * gi.mean() / ci.mean()]
    names = ["plume_low", "plume_high", "plume_drop", "output_low", "output_high", "share"]
    best, runs = one(np.arange(len(c))), np.array([one(i) for i in draws(days, boot, 5)])
    for k, name in enumerate(names):
        fit[name] = [float(best[k]), *map(float, np.percentile(runs[:, k], [2.5, 97.5]))]
    return fit


def smallest_cut(noise, share, n, draws_=4000, seed=3):
    """Smallest lasting cut in output (%) that a check on n usable days notices 80% / 90% of the time.

    The check: this month's mean is below the lowest 5% of ordinary n-day means.
    `noise` is each day's plume as a part of normal, minus 1, in date order; runs of n days
    in a row are drawn, so that alike neighbouring days are kept.
    """
    rng = np.random.default_rng(seed)
    means = np.array([noise[i:i + n].mean() for i in rng.integers(0, len(noise) - n + 1, draws_)])
    bar = np.percentile(means, 5)
    out = {}
    for want in (0.8, 0.9):
        out[f"{want:.0%}"] = next((cut for cut in range(1, 101)
                                   if np.mean(means - share * cut / 100 < bar) >= want), None)
    return out


def real_months(days, noise, share, g):
    """The same check on real months: output against the site's mean, plume index, alarm or not."""
    index, out, rng = noise + share * (g / g.mean() - 1), [], np.random.default_rng(4)
    for m in sorted({d[:7] for d in days}):
        i = np.array([d[:7] == m for d in days])
        n = int(i.sum())
        if n >= 6:
            means = [noise[k:k + n].mean() for k in rng.integers(0, len(noise) - n + 1, 4000)]
            out.append({"month": m, "days": n, "output": round(float(g[i].mean() / g.mean()), 2),
                        "plume": round(float(1 + index[i].mean()), 2),
                        "alarm": bool(index[i].mean() < np.percentile(means, 5))})
    return out


def power(root, out, years, share_list=(0.0, 0.25, 0.5, 0.75, 1.0), runs=60):
    """Made-up plumes: real output, real usable days, and plume noise taken from OTHER dates."""
    known = [y for y in (2021, 2025, 2026)]
    real = plume_days(root, known)
    rng = np.random.default_rng(7)
    for site in PLANTS:
        noise, wind = {}, {}
        for y in known:
            ds = sorted(d for d in real[site] if winter(d) == y)
            v = np.array([real[site][d][0] for d in ds])
            noise[y] = v / v.mean() - 1
            wind[y] = np.array([real[site][d][1] for d in ds])
        for share in share_list:
            hits = []
            for _ in range(runs):
                days, c, u = [], [], []
                for y in years:
                    src = y if y in known else known[int(rng.integers(3))]
                    a, b = span(y)
                    ds = [str(a + timedelta((date.fromisoformat(d) - span(src)[0]).days))
                          for d in sorted(d for d in real[site] if winter(d) == src)]
                    ds = [d if d <= str(b) else None for d in ds]
                    pool = np.concatenate([noise[k] for k in known if k != src])
                    wpool = np.concatenate([wind[k] for k in known if k != src])
                    s = int(rng.integers(len(pool)))
                    for i, d in enumerate(ds):
                        if d and d in out[site]:
                            days.append(d)
                            c.append(pool[(s + i) % len(pool)])
                            u.append(wpool[(s + i) % len(pool)])
                g = np.array([out[site][d] for d in days])
                y_ = 1 + np.array(c) + share * (g / g.mean() - 1)
                r = judge(days, y_, np.array(u), site, out, boot=150, shifts=100, seed=int(rng.integers(1e6)))
                hits.append((r["verdict"] == "PASS", r["r"], r["low"] > 0, len(days)))
            h = np.array(hits, float).mean(0)
            print(site, "winters", len(years), "days", round(h[3]), "share", share, "pass", round(h[0], 2),
                  "interval above 0", round(h[2], 2), "mean r", round(h[1], 2), flush=True)


def score(root, out):
    real, res = plume_days(root, YEARS), []
    for site in PLANTS:
        days = sorted(d for d in real[site] if d in out[site])
        c, wind = (np.array([real[site][d][k] for d in days]) for k in (0, 1))
        g = np.array([out[site][d] for d in days])
        r = judge(days, c, wind, site, out)
        r["plume_days_without_output"] = len(real[site]) - len(days)
        r["size"] = size(days, c, wind, g)
        x = np.column_stack([design(days, wind), g])
        noise = left(c, x) / c.mean()
        r["cut"] = {n: {name: smallest_cut(noise, max(0.0, s), n)
                        for name, s in zip(("best", "low", "high"), r["size"]["share"])}
                    for n in (6, 10, 15, 20)}
        r["months"] = real_months(days, noise, r["size"]["share"][0], g)
        r["daily"] = [[d, round(a * 1e5, 3), round(w, 2), round(o, 2)] for d, a, w, o in zip(days, c, wind, g)]
        res.append(r)
        print(json.dumps({k: v for k, v in r.items() if k != "daily"}), flush=True)
    return res


if __name__ == "__main__":
    verb, base = sys.argv[1], Path(sys.argv[2])
    if verb == "score":
        Path(sys.argv[4]).write_text(json.dumps(score(base, output(sys.argv[3])), indent=0))
    elif verb == "power":
        power(base, output(sys.argv[3]), [int(y) for y in sys.argv[4:]])
    else:
        for year in map(int, sys.argv[3:]):
            folder(base, year).mkdir(parents=True, exist_ok=True)
            if verb == "wind":
                fetch_wind(base, year)
            else:
                p.START, p.END = span(year)
                (folder(base, year) / "wind.json").touch()  # round 1 wind is not used here
                p.fetch(folder(base, year), "NO2")
