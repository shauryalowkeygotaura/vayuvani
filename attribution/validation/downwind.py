"""
Does Delhi's ground-level air get worse when the Jharli stations produce more AND the wind
carries their air to Delhi? Rules in OUTPUT_TO_DELHI_RULES.md. Daily output: generation.py.

    python -m attribution.validation.downwind fetch ROOT META      (META: season/meta.json, for positions)
    python -m attribution.validation.downwind power ROOT           (never uses output on its true dates)
    python -m attribution.validation.downwind score ROOT OUT.json

Ground readings: CPCB 24-hour means, collected at github.com/Vonter/india-cpcb-aqi (ODbL).
"""

import json
import re
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .. import http
from . import plumes3 as q

HERE = Path(__file__).parent
OUTPUT = HERE / "reference" / "npp_generation_winters.csv.gz"
OUTPUT_REST = HERE / "reference" / "npp_generation_mar_sep.csv.gz"
GROUND = "https://github.com/Vonter/india-cpcb-aqi/releases/download/dataset/cpcb-daily-air-quality.csv.zip"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
SITE, CENTRE = (28.49, 76.36), (28.62, 77.17)
LINE = [SITE, (28.555, 76.765), CENTRE]          # wind points, from the site to the middle of the stations
FIELDS = ["wind_speed_100m", "wind_direction_100m", "temperature_2m", "relative_humidity_2m",
          "precipitation", "boundary_layer_height"]
GASES = ["SO2", "NO2", "PM2.5", "CO"]
LAST = date(2026, 12, 16)                        # last day of the ground file
YEARS = list(range(2018, 2027))                  # October to September
HOURS_BACK, NEAR_KM = 12, 15.0
TURN, FASTER = 0.0, 1.25                         # plume height against 100 m: see the rules
KM = 111.2


def span(year):
    return date(year, 10, 1), min(date(year + 1, 9, 30), LAST)


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("new delhi", "delhi").replace("imd", "iitm"))


def fetch(root, meta):
    root.mkdir(parents=True, exist_ok=True)
    if not (root / "ground.zip").exists():
        (root / "ground.zip").write_bytes(http.get(GROUND, timeout=100).content)
    if not (root / "ground.pkl").exists():
        pos = {key(s["name"]): (s["latitude"], s["longitude"])
               for s in json.loads(Path(meta).read_text(encoding="utf-8"))["stations"]}
        z, parts = zipfile.ZipFile(root / "ground.zip"), []
        for c in pd.read_csv(z.open(z.namelist()[0]), chunksize=200_000):
            c = c[(c.City == "Delhi") & (c.Timestamp >= "2018-10-01")]
            parts.append(c)
        d = pd.concat(parts)
        d.columns = [x.split(" (")[0] for x in d.columns]
        d["day"] = d.Timestamp.str[:10]          # checked against the hourly file: these are Delhi days
        d["pos"] = d["Station Name"].map(lambda n: pos.get(key(n)))
        d = d[d.pos.notna()]
        d["lat"], d["lon"] = d.pos.str[0], d.pos.str[1]
        d[["day", "Station ID", "Station Name", "lat", "lon", *GASES]].to_pickle(root / "ground.pkl")
    for y in YEARS:
        out = root / f"weather_{y}.json"
        if out.exists():
            continue
        a, b = span(y)
        got = http.get_json(ARCHIVE, params={
            "latitude": ",".join(str(p[0]) for p in LINE), "longitude": ",".join(str(p[1]) for p in LINE),
            "start_date": str(a - timedelta(1)), "end_date": str(b), "hourly": ",".join(FIELDS),
            "models": "era5", "wind_speed_unit": "ms", "timezone": "Asia/Kolkata"}, timeout=90)
        if not isinstance(got, list) or len(got) != len(LINE):
            raise http.BadResponse("weather: wrong number of points")
        out.write_text(json.dumps([g["hourly"] for g in got]))


def passes(wind, days, stations, sites):
    """Part of each day's 24 hours whose air came within NEAR_KM of a site in the last HOURS_BACK hours.

    wind: {"x", "y"} (hour, point) in km/h towards east and north, starting 24 h before days[0].
    Result (site, day, station). Each hour's air is walked back in steps of one hour.
    """
    lons = np.array([p[1] for p in LINE])
    east = KM * np.cos(np.radians(CENTRE[0]))
    st, si = np.array(stations, float), np.array(sites, float)
    hours = 24 + np.arange(24 * len(days))
    px = np.repeat(st[None, :, 1] * east, len(hours), 0)
    py = np.repeat(st[None, :, 0] * KM, len(hours), 0)
    hit = np.zeros((len(si), len(hours), len(st)), bool)
    for back in range(HOURS_BACK):
        row = hours - back
        at = np.clip(px / east, lons[0], lons[-1])
        i = np.clip(np.searchsorted(lons, at) - 1, 0, len(lons) - 2)
        f = (at - lons[i]) / (lons[i + 1] - lons[i])
        u, v = (wind[k][row[:, None], i] * (1 - f) + wind[k][row[:, None], i + 1] * f for k in "xy")
        for n, (la, lo) in enumerate(si):        # nearest point of this step's path to the site
            dx, dy = lo * east - px, la * KM - py
            along = np.clip(-(dx * u + dy * v) / np.maximum(u * u + v * v, 1e-9), 0, 1)
            hit[n] |= np.hypot(dx + along * u, dy + along * v) <= NEAR_KM
        px, py = px - u, py - v
    return hit.reshape(len(si), len(days), 24, len(st)).mean(2)


def around(site, turn):
    """The same distance from the middle of Delhi, turned clockwise by `turn` degrees."""
    c = np.cos(np.radians(CENTRE[0]))
    dx, dy, a = (site[1] - CENTRE[1]) * c, site[0] - CENTRE[0], np.radians(turn)
    return (CENTRE[0] + dy * np.cos(a) - dx * np.sin(a), CENTRE[1] + (dx * np.cos(a) + dy * np.sin(a)) / c)


def load(root, sites):
    """Day table with weather, {gas: (day, station)}, station list, exposure (site, day, station)."""
    g = pd.read_pickle(root / "ground.pkl")
    want = sum((b - a).days + 1 for a, b in map(span, YEARS))
    n = g[g.SO2.notna() & g["PM2.5"].notna()].groupby("Station ID").day.nunique()
    keep = sorted(n.index[n >= 0.9 * want])
    st = g.drop_duplicates("Station ID").set_index("Station ID").loc[keep]
    days, tabs, exps = [], [], []
    for y in YEARS:
        a, b = span(y)
        ds = [str(a + timedelta(i)) for i in range((b - a).days + 1)]
        w = json.loads((root / f"weather_{y}.json").read_text())
        get = lambda f: np.array([p[f] for p in w], float).T[:24 * (len(ds) + 1)]
        if w[0]["time"][24] != ds[0] + "T00:00" or len(get(FIELDS[0])) != 24 * (len(ds) + 1):
            raise http.BadResponse("weather: hours are not the ones expected")
        s, d = get(FIELDS[0]) * FASTER, np.radians(get(FIELDS[1]) + TURN)
        wind = {"x": -s * np.sin(d) * 3.6, "y": -s * np.cos(d) * 3.6}
        exps.append(passes(wind, ds, st[["lat", "lon"]].values, sites))
        h = pd.DataFrame({"speed": s[:, 2], "u": wind["x"][:, 2] / 3.6, "v": wind["y"][:, 2] / 3.6,
                          "temp": get(FIELDS[2])[:, 2], "rh": get(FIELDS[3])[:, 2], "rain": get(FIELDS[4])[:, 2],
                          "mix": np.log(np.maximum(get(FIELDS[5])[:, 2], 20))})
        tabs.append(h.iloc[24:].groupby(np.repeat(ds, 24)).mean())
        days += ds
    tab = pd.concat(tabs)
    ys = {k: g.pivot_table(index="day", columns="Station ID", values=k).reindex(index=days, columns=keep).to_numpy()
          for k in GASES}
    return days, tab, ys, st, np.concatenate(exps, 1)


def year_of(day):
    return int(day[:4]) - (day[5:7] < "10")


class Within:
    """Takes out, from a (day, station) table: each day's mean over stations, each station's mean in each
    calendar month, and each station's mean for each of 8 wind directions."""

    def __init__(self, ok, days, tab, rounds=12):
        month = pd.factorize(np.array([d[:7] for d in days]))[0]
        octant = (np.degrees(np.arctan2(-tab.u, -tab.v)).to_numpy() % 360 // 45).astype(int)
        self.ok, self.w, self.rounds = ok, ok.astype(float), rounds
        self.groups = [np.eye(k.max() + 1)[k] for k in (month, octant)]
        self.per = [np.maximum(g.T @ self.w, 1) for g in self.groups]
        self.width = np.maximum(self.w.sum(1, keepdims=True), 1)

    def __call__(self, z):
        z = np.where(self.ok, z, 0.0)
        for _ in range(self.rounds):
            for g, n in zip(self.groups, self.per):
                z = (z - g @ ((g.T @ z) / n)) * self.w
            z = (z - z.sum(1, keepdims=True) / self.width) * self.w
        return z


class City:
    """The same job for one city value a day: takes out weather, calendar month, weekday and wind direction."""

    def __init__(self, days, tab):
        self.ok = tab.mix.notna().to_numpy()
        t = tab.fillna(0)
        cols = [np.ones(len(days)), np.log(t.speed), t.u, t.v, t.temp, t.temp ** 2, t.rh, t.rain, t.mix]
        for k in (np.array([d[:7] for d in days]), np.array([date.fromisoformat(d).weekday() for d in days])):
            cols += [(k == v).astype(float) for v in sorted(set(k))[1:]]
        self.x = np.column_stack(cols)

    def fit(self, ok):
        self.ok = self.ok & ok
        self.inv = np.linalg.pinv(self.x[self.ok])
        return self

    def __call__(self, z):
        out = np.zeros(len(z))
        out[self.ok] = z[self.ok] - self.x[self.ok] @ (self.inv @ z[self.ok])
        return out[:, None]


class Test:
    """One ground series against output x exposure. Slope: ug/m3 for a whole day in the site's air at usual
    output, against the same day with the stations off (if the plume grows in step with output)."""

    def __init__(self, kind, y, expo, days, tab):
        self.days, self.tab, self.kind = days, tab, kind
        self.year = np.array([year_of(d) for d in days])
        if kind == "within":
            # one broken reading in 2,000 is capped; a lower cap would cut real plume peaks
            y = np.minimum(y, np.nanpercentile(y, 99.95))
            ok = np.isfinite(y)
            self.sweep, self.expo = Within(ok, days, tab), expo
        else:
            y = np.nanmedian(y, 1)
            self.sweep, self.expo = City(days, tab).fit(np.isfinite(y)), expo.mean(1)
        self.y = self.sweep(np.nan_to_num(y))
        self.base = self.fixed(self.expo)

    def times(self, e, g):
        return e * (g[:, None] if e.ndim == 2 else g)

    def fixed(self, e):
        """Exposure by itself, and exposure x (temperature, wind speed, year): not output's doing."""
        t = self.tab
        cs = [np.ones(len(self.days)), (t.temp - t.temp.mean()).to_numpy(), np.log(t.speed / t.speed.mean()).to_numpy()]
        cs += [(self.year == v).astype(float) for v in sorted(set(self.year))[1:]]
        return [self.sweep(self.times(e, c)) for c in cs]

    def columns(self, *gs, expo=None):
        e, base = (self.expo, self.base) if expo is None else (expo, self.fixed(expo))
        more = [self.sweep(self.times(e, g)) for g in gs]
        if self.kind == "city":
            base = base + [self.sweep(g) for g in gs]
        return base + more

    def slope(self, xs):
        return float(slopes(self.y, xs)[-1])

    def r(self, xs):
        """Partial correlation of the last column with the ground series."""
        a, b = np.stack([x.ravel() for x in xs[:-1]]).T, xs[-1].ravel()
        q_, _ = np.linalg.qr(a)
        y, b = (v - q_ @ (q_.T @ v) for v in (self.y.ravel(), b))
        return float(y @ b / np.sqrt((y @ y) * (b @ b)))

    def interval(self, xs, n=2000, seed=0):
        """95% interval from drawing 14-day blocks; day sums are made once, so this is quick."""
        block = pd.factorize(np.array([f"{y}-{(date.fromisoformat(d) - date(y, 10, 1)).days // 14}"
                                       for y, d in zip(self.year, self.days)]))[0]
        a = np.stack(xs)
        k = block.max() + 1
        xx, xy = np.zeros((k, len(xs), len(xs))), np.zeros((k, len(xs)))
        for b in range(k):
            m = a[:, block == b].reshape(len(xs), -1)
            xx[b], xy[b] = m @ m.T, m @ self.y[block == b].ravel()
        rng, out = np.random.default_rng(seed), []
        for _ in range(n):
            c = np.bincount(rng.integers(0, k, k), minlength=k)
            out.append(np.linalg.lstsq(np.tensordot(c, xx, 1), c @ xy, rcond=None)[0][-1])
        return [float(v) for v in np.percentile(out, [2.5, 97.5])]


def slopes(y, xs):
    a, b = np.stack([x.ravel() for x in xs]), y.ravel()
    return np.linalg.lstsq(a @ a.T, a @ b, rcond=None)[0]


def relative(series, days):
    """Output as a part of its own mean, minus 1; None where the day has no report."""
    g = np.array([series.get(d, np.nan) for d in days], float)
    return g / np.nanmean(g) - 1


def slid(g, days, rng, least=20):
    """Each year's output moved round by its own random number of days (at least `least`)."""
    out, year = np.full(len(g), np.nan), np.array([year_of(d) for d in days])
    for y in set(year):
        i = np.where((year == y) & np.isfinite(g))[0]
        if len(i) > 2 * least:
            out[i] = np.roll(g[i], int(rng.integers(least, len(i) - least)))
    return out


def outputs():
    """{station: {day: million units}} for all months, with the Jharli pair summed."""
    out = q.output(OUTPUT)
    for name, v in q.output(OUTPUT_REST).items():
        out.setdefault(name, {}).update(v)
    return out


def ready(root, sites):
    """load(), cut to the days with a Jharli output figure."""
    days, tab, ys, st, ex = load(root, sites)
    out = outputs()
    g = relative(out["Jharli"], days)
    k = np.isfinite(g)
    return [d for d, t in zip(days, k) if t], tab[k], {n: y[k] for n, y in ys.items()}, st, ex[:, k], g[k], out


def wrong_wind(wind, rng, degrees=18.0, hours=12.0):
    """The wind turned by a slowly changing error, as large as ERA5 against Delhi's balloons."""
    e, k = np.zeros(len(wind["x"])), np.exp(-1 / hours)
    for i in range(1, len(e)):
        e[i] = e[i - 1] * k + rng.normal(0, degrees * np.sqrt(1 - k * k))
    c, s = np.cos(np.radians(e))[:, None], np.sin(np.radians(e))[:, None]
    return {"x": wind["x"] * c - wind["y"] * s, "y": wind["x"] * s + wind["y"] * c}


def power(root, runs=300):
    """What could be seen. Output is only ever used on wrong dates here."""
    global passes
    days, tab, ys, st, ex, g, _ = ready(root, [SITE])
    right, rng = passes, np.random.default_rng(5)
    passes = lambda wind, *a: right(wrong_wind(wind, rng), *a)
    true = ready(root, [SITE])[4][0]
    passes = right
    fakes, res = [np.nan_to_num(slid(g, days, rng)) for _ in range(runs)], {}
    for gas in GASES[:3]:
        for kind in ("city", "within"):
            t = Test(kind, ys[gas], ex[0], days, tab)
            v = [t.slope(t.columns(f)) for f in fakes]
            real, got = t.y, []
            for f in fakes[:20]:
                made = true * (1 + f[:, None])
                t.y = t.sweep(made if kind == "within" else np.median(made, 1))
                got.append(t.slope(t.columns(f)))
            t.y = real
            res[f"{gas} {kind}"] = r = {"days": int(t.sweep.ok.sum() if kind == "city" else len(days)),
                                        "mean": float(np.nanmean(ys[gas])), "se": float(np.std(v)),
                                        "recovered": float(np.mean(got)), "exposure": float(ex[0].mean())}
            r["detectable"] = 2.8 * r["se"] / r["recovered"]
            r["detectable_average"] = r["detectable"] * r["exposure"]
            print(gas, kind, {k: round(x, 3) for k, x in r.items()}, flush=True)
    return res


def judge(t, g, ghosts, out, own, shifts=1000, seed=0):
    """Everything in OUTPUT_TO_DELHI_RULES.md for one series."""
    xs, rng = t.columns(g), np.random.default_rng(seed)
    r, slope = t.r(xs), t.slope(xs)
    fake = np.array([t.slope(t.columns(np.nan_to_num(slid(g, t.days, rng)))) for _ in range(shifts)])
    others = {}
    for name, series in out.items():
        o = relative(series, t.days) if name not in own else np.array([np.nan])
        if np.isfinite(o).mean() >= 0.9:
            others[name] = t.r(t.columns(np.nan_to_num(o)))
    rings = {30 * (n + 1): t.r(t.columns(g, expo=e if t.expo.ndim == 2 else e.mean(1))) for n, e in enumerate(ghosts)}
    year = t.year
    later = np.array([g[i + 3] if i + 3 < len(g) and year[i + 3] == year[i] else 0.0 for i in range(len(g))])
    follow = t.columns(g, later)
    low, high = t.interval(xs)
    return {"slope": slope, "low": low, "high": high, "r": r, "shifted_se": float(fake.std()),
            "beats_shifts": float(np.mean(slope > fake)),
            "beats_plants": float(np.mean([r > v for v in others.values()])), "plants": len(others),
            "beats_rings": int(sum(r > v for v in rings.values())),
            "following": [t.slope(follow), *t.interval(follow)],
            "others": {k: round(v, 4) for k, v in others.items()}, "rings": {k: round(v, 4) for k, v in rings.items()}}


def passed(r):
    return bool(r["low"] > 0 and r["beats_shifts"] >= 0.95 and r["beats_plants"] >= 0.95 and r["plants"] >= 19
                and r["beats_rings"] >= 10 and r["following"][1] <= 0)


def score(root, shifts=1000):
    days, tab, ys, st, ex, g, out = ready(root, [SITE] + [around(SITE, k) for k in range(30, 360, 30)])
    own, res = {"Jharli", "Panipat", *q.PLANTS["Jharli"]}, {"days": len(days), "stations": len(st)}
    month = np.array([int(d[5:7]) for d in days])
    res["exposure"] = {"mean": float(ex[0].mean()), "by_month": [float(ex[0][month == m].mean()) for m in range(1, 13)]}
    for gas in GASES[:3]:
        for kind in ("city", "within"):
            t = Test(kind, ys[gas], ex[0], days, tab)
            r = judge(t, g, ex[1:], out, own, shifts)
            r["pass"] = passed(r)
            res[f"{gas} {kind}"] = r
            print(gas, kind, json.dumps(r), flush=True)
    for name in q.PLANTS["Jharli"]:              # described, not judged: one station has scrubbers
        t = Test("city", ys["SO2"], ex[0], days, tab)
        xs = t.columns(np.nan_to_num(relative(out[name], days)))
        res["SO2 city " + name] = [t.slope(xs), *t.interval(xs)]
    for y in YEARS:                              # described: without each year
        k = np.array([year_of(d) != y for d in days])
        t = Test("city", ys["SO2"][k], ex[0][k], [d for d, a in zip(days, k) if a], tab[k])
        res[f"SO2 city without {y}"] = t.slope(t.columns(g[k]))
    return res


if __name__ == "__main__":
    verb, base = sys.argv[1], Path(sys.argv[2])
    if verb == "fetch":
        fetch(base, sys.argv[3])
    elif verb == "power":
        power(base)
    else:
        Path(sys.argv[3]).write_text(json.dumps(score(base), indent=1))
