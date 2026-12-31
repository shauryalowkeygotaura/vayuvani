"""Score DSS's daily "Delhi share" against city-minus-upwind PM2.5. Rules: DSS_SHARE_RULES.md.

Run: python -m attribution.validation.dss_share fetch path/to/season/meta.json   (resumable)
     python -m attribution.validation.dss_share
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .. import http
from ..config import STATE_DIR
from ..ingest import archive

HERE = Path(__file__).parent
DIR = Path(STATE_DIR) / "dss_share"
LAT, LON = 28.6315, 77.2167
START, END = date(2021, 10, 2), date(2022, 2, 26)
WINTER = pd.Timestamp("2021-12-01")
CORE_KM, EDGE_KM, FAR_KM, SECTOR, MIN_WIND, MIN_STEADY = 10, 20, 70, 45, 2.0, 0.5
OUTSIDE = [                # round 2: stations beyond Delhi's border that the repo does not otherwise use
    ("sonipat", "Murthal, Sonipat - HSPCB", 29.0272, 77.0621, 10906),
    ("baghpat", "New Collectorate, Baghpat - UPPCB", 28.9748, 77.2134, 6979),
    ("manesar", "Sector-2 IMT, Manesar - HSPCB", 28.3607, 76.9361, 6953),
    ("dharuhera", "Municipal Corporation Office, Dharuhera - HSPCB", 28.2068, 76.7997, 6949),
    ("meerut", "Jai Bhim Nagar, Meerut - UPPCB", 28.9536, 77.7623, 6976),
]
HOURS = (18, 12)          # hours a station-day needs; the second only if the first leaves under 60 days


def fetch(meta: str) -> None:
    st = json.loads(Path(meta).read_text(encoding="utf-8"))["stations"]
    st += [dict(zip(("id", "name", "latitude", "longitude", "openaq_location_id"), s)) for s in OUTSIDE]
    DIR.mkdir(parents=True, exist_ok=True)
    archive.MIN_SAMPLES = 1        # amendment 1: these months hold about two samples an hour, not four
    obs, _, stats = archive.fetch(st, START, END, cache=str(DIR / "files"))
    print(stats)
    if stats["failed"]:
        raise SystemExit("some downloads failed: run again")
    o = pd.DataFrame(obs)
    o["day"] = pd.to_datetime(o.hour, utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None).dt.normalize()
    g = o.groupby(["day", "station_id"]).pm25
    for hours in HOURS:
        g.mean().where(g.count() >= hours).unstack().to_pickle(DIR / f"pm25_{hours}h.pkl")
    pd.DataFrame(st)[["id", "name", "latitude", "longitude"]].to_pickle(DIR / "stations.pkl")
    got = http.get_json("https://archive-api.open-meteo.com/v1/archive", params={
        "latitude": LAT, "longitude": LON, "start_date": START.isoformat(), "end_date": END.isoformat(),
        "hourly": "wind_speed_100m,wind_direction_100m,boundary_layer_height",
        "wind_speed_unit": "ms", "timezone": "Asia/Kolkata"})
    h = pd.DataFrame(got["hourly"])
    if len(h) != 24 * ((END - START).days + 1) or h.isna().mean().max() > 0.02:
        raise http.BadResponse(f"Open-Meteo: {len(h)} hours, missing {h.isna().mean().to_dict()}")
    h.to_pickle(DIR / "weather.pkl")


def weather(h: pd.DataFrame) -> pd.DataFrame:
    a = np.radians(h.wind_direction_100m)
    d = pd.DataFrame({"speed": h.wind_speed_100m, "x": h.wind_speed_100m * np.sin(a),
                      "y": h.wind_speed_100m * np.cos(a), "blh": h.boundary_layer_height})
    g = d.groupby(pd.to_datetime(h.time).dt.normalize()).mean()
    g["from_deg"] = np.degrees(np.arctan2(g.x, g.y)) % 360
    g["steady"] = np.hypot(g.x, g.y) / g.speed
    return g


def place(st: pd.DataFrame) -> pd.DataFrame:
    dy, dx = (st.latitude - LAT) * 111.0, (st.longitude - LON) * 111.0 * np.cos(np.radians(LAT))
    return pd.DataFrame({"km": np.hypot(dx, dy).values, "deg": (np.degrees(np.arctan2(dx, dy)) % 360).values,
                         "noida": st.name_.str.contains("Noida").values,
                         "delhi": st.name_.str.contains("Delhi").values}, index=st.id.values)


def table(pm: pd.DataFrame, w: pd.DataFrame, pos: pd.DataFrame, dss: pd.Series) -> pd.DataFrame:
    """One row per usable day."""
    pos = pos.reindex(pm.columns)
    rows = []
    for day, r in pm.iterrows():
        if day not in w.index or day not in dss.index:
            continue
        m = w.loc[day]
        off = np.abs((pos.deg - m.from_deg + 180) % 360 - 180)
        core, up = r[pos.km <= CORE_KM].dropna(), r[pos.km.between(EDGE_KM, FAR_KM) & ~pos.delhi & (off <= SECTOR)].dropna()
        if m.speed < MIN_WIND or m.steady < MIN_STEADY or len(core) < 5 or len(up) < 1:
            continue
        c, u = core.median(), up.median()
        rows.append({"day": day, "dss": dss[day], "inc": (c - u) / c, "ug": c - u, "core": c, "up": u,
                     "noida": r[pos.noida].median(), "from_deg": m.from_deg, "speed": m.speed, "blh": m.blh,
                     "winter": float(day >= WINTER)})
    cols = ["day", "dss", "inc", "ug", "core", "up", "noida", "from_deg", "speed", "blh", "winter"]
    return pd.DataFrame(rows, columns=cols).set_index("day")


def partial(d: pd.DataFrame, y: str = "inc", controls=("speed", "blh", "winter")) -> float:
    r = d[["dss", y, *controls]].rank().to_numpy()
    z = np.column_stack([np.ones(len(r)), r[:, 2:]])
    e = r[:, :2] - z @ np.linalg.lstsq(z, r[:, :2], rcond=None)[0]
    return float(np.corrcoef(e.T)[0, 1])


def blocks(d: pd.DataFrame, stat, n: int = 5000, seed: int = 0) -> tuple[float, float]:
    """95% interval from resampling calendar weeks."""
    rng = np.random.default_rng(seed)
    parts = [g for _, g in d.groupby((d.index - d.index.min()).days // 7)]
    v = [stat(pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(n)]
    return tuple(np.nanpercentile(v, [2.5, 97.5]))


def slide(dss: pd.Series, k: int) -> pd.Series:
    """The DSS value of k days earlier, wrapping inside each panel."""
    out = dss.copy()
    for m in (dss.index < WINTER, dss.index >= WINTER):
        out[m] = np.roll(dss[m].to_numpy(), k)
    return out


def main() -> None:
    h, st = (pd.read_pickle(DIR / f"{n}.pkl") for n in ("weather", "stations"))
    s = pd.read_csv(HERE / "reference" / "dss_delhi_share.csv", parse_dates=["date"]).set_index("date").delhi_share_pct
    for hours in HOURS:
        d = table(pd.read_pickle(DIR / f"pm25_{hours}h.pkl"), weather(h), place(st.rename(columns={"name": "name_"})), s)
        print(f"{hours} h a day: usable days {len(d)} of {len(s)} "
              f"(autumn {int((d.winter == 0).sum())}, winter {int(d.winter.sum())})")
        if len(d) >= 60:
            break
    if len(d) < 60:
        raise SystemExit("under 60 usable days: not scored")
    c = d[(d.from_deg >= 270) & d.noida.notna()]
    win = lambda x: float((x.noida > x.up).mean())
    lo, hi = blocks(c, win)
    print(f"control: Noida above upwind on {win(c):.0%} of {len(c)} days, 95% {lo:.0%} to {hi:.0%}; "
          f"median excess {(c.noida - c.up).median():.1f} ug/m3")
    if not (win(c) > .5 and lo > .5):
        raise SystemExit("positive control failed: DSS not tested")
    r = partial(d)
    lo, hi = blocks(d, partial)
    fake = [partial(d.assign(dss=slide(s, k).reindex(d.index))) for k in range(5, 56)]
    each = [partial(d[d.winter == v], controls=("speed", "blh")) for v in (0, 1)]
    beat = float(np.mean(r > np.array(fake)))
    print(f"main: {r:.2f}, 95% {lo:.2f} to {hi:.2f}, beats {beat:.0%} of {len(fake)} placebos, "
          f"autumn {each[0]:.2f}, winter {each[1]:.2f}")
    ok = r >= .3 and lo > 0 and beat >= .95 and min(each) > 0
    print("verdict:", "PASS" if ok else "FAIL" if hi < .3 else "INCONCLUSIVE")
    print(f"beside it: also controlling for PM2.5 {partial(d, controls=('speed', 'blh', 'winter', 'core')):.2f}; "
          f"increment in ug/m3 {partial(d, 'ug'):.2f}; no controls {d.dss.corr(d.inc, method='spearman'):.2f}")
    print("DSS slid by days:", {k: round(partial(d.assign(dss=slide(s, k).reindex(d.index))), 2) for k in range(-3, 4)})
    print(f"increment: median {d.inc.median():.0%}, above 0 on {(d.inc > 0).mean():.0%} of days")


if __name__ == "__main__":
    fetch(sys.argv[2]) if sys.argv[1:2] == ["fetch"] else main()
