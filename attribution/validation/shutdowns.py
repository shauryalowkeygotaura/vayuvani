"""Did the air change when a suspected source was switched off? Rules: SHUTDOWN_RULES.md.

    python -m attribution.validation.shutdowns

Needs external/rai2020/station_hour.csv.gz and season/meta.json in KAUN_STATE_DIR (free public data).
"""

import json
import os

import numpy as np
import pandas as pd

from .. import http
from ..config import STATE_DIR

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(STATE_DIR, "external", "rai2020")
OUT = os.path.join(os.getenv("SHUTDOWN_DIR") or os.path.join(STATE_DIR, "external", "shutdowns"))
GASES = ["NO2", "SO2", "CO", "O3", "PM2.5", "PM10"]
FIRST, FROZEN = pd.Timestamp("2018-03-01"), pd.Timestamp("2020-03-16")   # nothing from FROZEN on is fitted or a placebo
PLANT = (28.5063, 77.3073)
LOCKDOWN = {"start": "2020-03-23", "before": 28, "gap": 7, "after": 21}
BADARPUR = {"start": "2018-10-16", "before": 28, "gap": 1, "after": 16}


def windows(start, before, gap, after):
    s = pd.Timestamp(start)
    d = pd.Timedelta(days=1)
    pre = pd.date_range(s - (gap + before) * d, s - (gap + 1) * d)
    return pre, pd.date_range(s, periods=after)


def design(w: pd.DataFrame) -> pd.DataFrame:
    t = 2 * np.pi * w.index.day_of_year / 365.25
    ls = np.log(w.speed.clip(lower=0.3))
    x = pd.DataFrame({"one": 1.0, "temp": w.temp, "temp2": w.temp ** 2, "rh": w.rh, "ls": ls, "u": w.u, "v": w.v,
                      "rain": np.log1p(w.rain), "ls1": ls.shift(1)}, index=w.index)
    for k in (1, 2):
        x[f"s{k}"], x[f"c{k}"] = np.sin(k * t), np.cos(k * t)
    return x


def effect(y: pd.Series, x: pd.DataFrame, start, before, gap, after):
    """Weather-adjusted log change, or None when under 75% of the days in either window have data."""
    pre, post = windows(start, before, gap, after)
    d = x.join(y.rename("y"), how="inner").replace([np.inf, -np.inf], np.nan).dropna()
    a, b = d.index.isin(pre), d.index.isin(post)
    if a.sum() < 0.75 * before or b.sum() < 0.75 * after:
        return None
    fit = ~a & ~b & (d.index < FROZEN)
    xs = d.drop(columns="y").to_numpy()
    sd = xs[fit].std(axis=0)
    xs = xs / np.where(sd > 0, sd, 1)
    beta = np.linalg.lstsq(xs[fit], d.y.to_numpy()[fit], rcond=None)[0]
    r = d.y.to_numpy() - xs @ beta
    return r[b].mean() - r[a].mean()


def placebo(y, x, ev):
    real = windows(**ev)[1]
    out = {}
    for s in pd.date_range(FIRST + pd.Timedelta(days=ev["before"] + ev["gap"]), FROZEN):
        pre, post = windows(s, ev["before"], ev["gap"], ev["after"])
        if post[-1] >= FROZEN or (pre[0] <= real[-1] and post[-1] >= real[0]):
            continue
        e = effect(y, x, s, ev["before"], ev["gap"], ev["after"])
        if e is not None:
            out[s] = e
    return pd.Series(out)


def separate(dates, ev) -> int:
    """How many placebo dates have windows that do not overlap each other."""
    span, last, n = pd.Timedelta(days=ev["before"] + ev["gap"] + ev["after"]), None, 0
    for s in sorted(dates):
        if last is None or s - last >= span:
            last, n = s, n + 1
    return n


def judge(y, x, ev) -> dict:
    e, p = effect(y, x, **ev), placebo(y, x, ev)
    if e is None or len(p) < 30:
        raise SystemExit("too little data for this series")
    q = np.percentile(p, [2.5, 97.5])
    pct = lambda v: 100 * (np.exp(v) - 1)
    return {"effect_%": pct(e), "low_%": pct(e - q[1]), "high_%": pct(e - q[0]), "rank": int((p <= e).sum()) + 1,
            "of": len(p) + 1, "p": (1 + (p <= e).sum()) / (1 + len(p)), "separate": separate(p.index, ev),
            "smallest_visible_drop_%": pct(q[0])}


def km(a, b):
    la, lo, lb, lp = map(np.radians, (*a, *b))
    h = np.sin((lb - la) / 2) ** 2 + np.cos(la) * np.cos(lb) * np.sin((lp - lo) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(h))


def daily() -> tuple[pd.DataFrame, dict]:
    """Daily station means (18+ hours) and station distance to the plant."""
    os.makedirs(OUT, exist_ok=True)
    s = pd.read_csv(os.path.join(SRC, "stations.csv"))
    s = s[s.City == "Delhi"]
    path = os.path.join(OUT, "daily.pkl")
    if not os.path.exists(path):
        parts = []
        for c in pd.read_csv(os.path.join(SRC, "station_hour.csv.gz"), usecols=["StationId", "Datetime", *GASES],
                             chunksize=300_000):
            parts.append(c[c.StationId.isin(s.StationId) & (c.Datetime >= "2018-03-01")])
        o = pd.concat(parts)
        # stamps mark the end of the hour, as delhi_rai.fetch_obs treats them
        o["day"] = (pd.to_datetime(o.Datetime) - pd.Timedelta(hours=1)).dt.normalize()
        g = o.groupby(["day", "StationId"])[GASES]
        g.mean().where(g.count() >= 18).to_pickle(path)
    key = lambda n: n.lower().replace("new delhi", "delhi").replace(" ", "")
    with open(os.path.join(STATE_DIR, "season", "meta.json"), encoding="utf-8") as f:
        pos = {key(m["name"]): (m["latitude"], m["longitude"]) for m in json.load(f)["stations"]}
    dist = {i: km(PLANT, pos[key(n)]) for i, n in zip(s.StationId, s.StationName) if key(n) in pos}
    return pd.read_pickle(path), dist


def weather() -> pd.DataFrame:
    path = os.path.join(OUT, "weather.json")
    if not os.path.exists(path):
        got = http.get_json("https://archive-api.open-meteo.com/v1/archive", params={
            "latitude": 28.61, "longitude": 77.21, "start_date": "2018-02-28", "end_date": "2020-04-30",
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
            "wind_speed_unit": "ms", "timezone": "Asia/Kolkata"})
        if len(got.get("hourly", {}).get("time", [])) < 15_000:
            raise http.BadResponse("Open-Meteo: short answer")
        with open(path, "w") as f:
            json.dump(got, f)
    with open(path) as f:
        h = pd.DataFrame(json.load(f)["hourly"])
    a = np.radians(h.wind_direction_10m)
    d = pd.DataFrame({"temp": h.temperature_2m, "rh": h.relative_humidity_2m, "speed": h.wind_speed_10m,
                      "u": -h.wind_speed_10m * np.sin(a), "v": -h.wind_speed_10m * np.cos(a), "rain": h.precipitation})
    g = d.groupby(pd.to_datetime(h.time).dt.normalize())
    return g.mean().assign(rain=g.rain.sum())


def near_far(o, gas, near, far) -> pd.Series:
    y = np.log(o[gas].where(o[gas] > 0)).unstack()
    y = y - y[y.index < FROZEN].mean()      # so a station dropping out does not look like a change
    return y[near].mean(axis=1) - y[far].mean(axis=1)


def main():
    o, dist = daily()
    x = design(weather())
    names = dict(pd.read_csv(os.path.join(SRC, "stations.csv"))[["StationId", "StationName"]].values)
    rows = []
    for gas in GASES:
        rows.append({"test": "A lockdown", "series": gas, **judge(np.log(o[gas].unstack().median(axis=1)), x, LOCKDOWN)})
    has = o["SO2"].unstack().loc["2018-09-17":"2018-10-31"].notna().mean() >= 0.75
    use = [i for i in has.index[has] if i in dist]
    near, far = [i for i in use if dist[i] <= 10], [i for i in use if dist[i] >= 18]
    print("near", [(names[i], round(dist[i], 1)) for i in near], "\nfar", [(names[i], round(dist[i], 1)) for i in far])
    for gas in ("SO2", "CO", "NO2", "PM2.5"):
        rows.append({"test": "B Badarpur", "series": gas, **judge(near_far(o, gas, near, far), x, BADARPUR)})
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    pct = lambda v: round(100 * (np.exp(v) - 1), 1)
    print("B SO2 without", {names[i]: pct(effect(near_far(o, "SO2", [n for n in near if n != i], [f for f in far if f != i]),
                                                 x, **BADARPUR)) for i in near + far})
    w = o["NO2"].unstack()
    loo = [pct(effect(np.log(w.drop(columns=i).median(axis=1)), x, **LOCKDOWN)) for i in w]
    print("A NO2 leaving one out:", min(loo), "to", max(loo))


if __name__ == "__main__":
    main()
