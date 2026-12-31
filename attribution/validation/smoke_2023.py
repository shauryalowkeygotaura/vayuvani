"""
Farm smoke ranking on 2023, a year never used (SITE_RULES.md A3 and A3b).

    python -m attribution.validation.smoke_2023

Free public data, no key. Downloads are kept in the state folder and reused.
"""

import csv
import io
import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .. import http
from ..engine import smoke
from ..ingest import aloft, firms
from .site_data import DIR, FARM_BOX
from .smoke_eval import daily, score

HERE = Path(__file__).parent
FIRMS_YEARLY = "https://firms.modaps.eosdis.nasa.gov/data/country/viirs-{sat}/2023/viirs-{sat}_2023_India.csv"
FIRST, LAST = "2023-09-25", "2023-12-01"
WINDS = {"925 hPa": "925hPa", "100 m": "100m"}
TURNS = range(60, 301, 30)
SLIDES = [d for d in range(-25, 26) if abs(d) >= 5]
MIN_DAYS, MIN_RHO, MIN_BEATEN, MIN_GAIN = 12, 0.5, 0.95, 0.10


def in_box(text: str, source: str) -> list[dict]:
    """Yearly file -> fires in the farm box and season."""
    lines = io.StringIO(text)
    head = lines.readline()
    cols = next(csv.reader([head]))
    if not firms.REQUIRED_COLS.issubset(cols):
        raise http.BadResponse(f"FIRMS yearly {source}: unexpected header {head[:120]!r}")
    day = cols.index("acq_date")
    keep = head + "".join(x for x in lines if FIRST <= x.split(",")[day] <= "2023-11-30")
    west, south, east, north = FARM_BOX
    return [f for f in firms.parse_csv(keep, source, None)
            if west <= f["longitude"] <= east and south <= f["latitude"] <= north]


def fires() -> list[dict]:
    path = DIR / "fires_2023_india.pkl"
    if not path.exists():
        out = []
        for sat, name in (("snpp", "VIIRS_SNPP_SP"), ("jpss1", "VIIRS_NOAA20_SP")):
            raw = Path(os.environ.get("FIRMS_YEARLY_DIR", DIR)) / f"{sat}.csv"
            if not raw.exists():
                r = requests.get(FIRMS_YEARLY.format(sat=sat), timeout=600)
                r.raise_for_status()
                raw.write_bytes(r.content)
            out += in_box(raw.read_text(encoding="utf-8"), name)
        path.write_bytes(pickle.dumps(out))
    return pickle.loads(path.read_bytes())


def at_height(level: str) -> dict:
    """aloft's grid and parser at another height; the shipped 925 hPa request is unchanged."""
    path = DIR / f"aloft_2023_{level}.pkl"
    if not path.exists():
        fields = f"wind_speed_{level},wind_direction_{level}"
        payload = http.get_json(aloft.PAST, params={**aloft._params(), "hourly": fields,
                                                    "start_date": FIRST, "end_date": LAST}, timeout=120)
        path.write_bytes(pickle.dumps(aloft.parse(payload, fields)))
    return pickle.loads(path.read_bytes())


def verdict(days: int, rho: float, beaten: float) -> str:
    if days < MIN_DAYS:
        return "untested"
    return "pass" if rho >= MIN_RHO and beaten >= MIN_BEATEN else "fail"


def intervals(a: np.ndarray, b: np.ndarray, truth: np.ndarray, n: int = 5000):
    """95% intervals from resampled days: a's correlation, and b's minus a's."""
    rng, out = np.random.default_rng(0), []
    for _ in range(n):
        i = rng.integers(0, truth.size, truth.size)
        c = pd.DataFrame({"a": a[i], "b": b[i], "t": truth[i]}).rank().corr()["t"]
        out.append((c["a"], c["b"] - c["a"]))
    return np.nanpercentile(np.array(out), [2.5, 97.5], axis=0).T


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    truth = pd.read_csv(HERE / "reference/dss2023_daily.csv").set_index("date")["share_pct"]
    every = fires()
    burn = smoke.fire_arrays(every)
    est, rows = {}, []
    for name, level in WINDS.items():
        paths = smoke.back_paths(at_height(level))
        turned = [daily(paths[0], smoke.arriving(paths, burn, r)) for r in (0, *TURNS)]
        e = est[name] = turned[0].loc["2023-09-28":"2023-11-30"]
        rho = score(e, truth)
        fake = [score(t.loc[e.index], truth) for t in turned[1:]]
        fake += [score(pd.Series(np.roll(e.to_numpy(), d), index=e.index), truth) for d in SLIDES]
        n = int(truth.index.isin(e.index).sum())
        beaten = float(np.mean([rho > f for f in fake]))
        rows.append((name, n, rho, beaten, len(fake)))
    j = pd.concat([*(e.rename(k) for k, e in est.items()), truth], axis=1).dropna().sort_index()
    a, b, t = (j[c].to_numpy() for c in (*WINDS, "share_pct"))
    rng = np.random.default_rng(1)
    base = score(j["925 hPa"], j["share_pct"])
    p = (1 + sum(pd.Series(a).corr(pd.Series(rng.permutation(t)), method="spearman") >= base for _ in range(5000))) / 5001
    ci, gain = intervals(a, b, t)
    print(f"{len(every)} fires in the box")
    print(j.round(1).to_string())
    print("\n| Wind | Days | Correlation | Placebos beaten |\n|---|---|---|---|")
    for name, n, rho, beaten, k in rows:
        print(f"| {name} | {n} | {rho:.2f} | {beaten:.0%} of {k} |")
    print(f"\nA3: {verdict(*rows[0][1:4]).upper()}. Interval {ci[0]:.2f} to {ci[1]:.2f}, p = {p:.3f}")
    diff = rows[1][2] - rows[0][2]
    better = diff >= MIN_GAIN and gain[0] > 0
    print(f"A3b: 100 m minus 925 hPa = {diff:+.2f} ({gain[0]:.2f} to {gain[1]:.2f}): "
          f"{'100 m better' if better else 'no difference shown'}")


if __name__ == "__main__":
    main()
