"""
Score the published PM2.5 forecast on Oct-Nov 2025 with the shipped code
(publish/forecast.predict), against two baselines.

    python -m attribution.validation.season fetch       # once, for the measurements
    python -m attribution.validation.forecast_eval      # -> FORECAST_REPORT.md
"""

import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from ..ingest import cams
from ..publish import forecast
from .season import DATA_START, END, START, _p

HERE = os.path.dirname(__file__)
LEADS = (1, 2, 3, 4)
BANDS = [30, 60, 90, 120, 250]   # NAQI PM2.5 category edges


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    obs = pd.read_pickle(_p("obs.pkl"))
    obs["hour"] = pd.to_datetime(obs["hour"], utc=True)
    path = _p("cams.pkl")
    if not os.path.exists(path):
        with open(_p("meta.json"), encoding="utf-8") as f:
            stations = json.load(f)["stations"]
        pd.DataFrame(cams.fetch(stations, start=DATA_START.isoformat(), end=END.isoformat())).to_pickle(path)
    model = pd.read_pickle(path)
    model["hour"] = pd.to_datetime(model["hour"], utc=True)
    return forecast.daily(obs, model)


def evaluate(meas: pd.DataFrame, mod: pd.DataFrame) -> dict[int, dict]:
    out = {}
    for lead in LEADS:
        parts = []
        for target in meas.index[meas.index >= pd.Timestamp(START)]:
            last = target - pd.Timedelta(days=lead)
            if last not in meas.index:
                continue
            parts.append(pd.DataFrame({"truth": meas.loc[target], "ours": forecast.predict(meas, mod, last, target),
                                       "same": meas.loc[last], "raw": mod.loc[target], "day": target}))
        d = pd.concat(parts).dropna()
        r = {"n": len(d), "days": d["day"].nunique()}
        for k in ("ours", "same", "raw"):
            r[k] = {"mae": float((d[k] - d["truth"]).abs().mean()), "bias": float((d[k] - d["truth"]).mean()),
                    "band": float(np.mean(np.digitize(d[k], BANDS) == np.digitize(d["truth"], BANDS)))}
        # Stations share weather, so days (not station-days) are the independent unit.
        gain = d.assign(g=(d["same"] - d["truth"]).abs() - (d["ours"] - d["truth"]).abs()).groupby("day")["g"].mean()
        rng = np.random.default_rng(7)
        boot = [rng.choice(gain.to_numpy(), len(gain)).mean() for _ in range(2000)]
        r["gain"], r["gain_ci"] = float(gain.mean()), tuple(np.percentile(boot, [2.5, 97.5]))
        r["spread"] = tuple(np.percentile(d["truth"] / d["ours"], [10, 90]))
        out[lead] = r
    return out


def main() -> None:
    res = evaluate(*load())
    L = ["# PM2.5 forecast, scored on Oct-Nov 2025", "",
         f"Generated {datetime.now(timezone.utc):%Y-%m-%d} by `python -m attribution.validation.forecast_eval`, using the "
         "shipped `publish/forecast.predict`. Daily station means (IST days with 16+ measured hours), ug/m3.", "",
         "| Days ahead | Station-days (days) | Our error | Same as last day | Raw CAMS | Raw CAMS bias | Our category right | "
         "Same as last day right | Gain over last day (95% CI) |", "|---|---|---|---|---|---|---|---|---|"]
    for lead, r in res.items():
        L.append(f"| {lead} | {r['n']:,} ({r['days']}) | **{r['ours']['mae']:.1f}** | {r['same']['mae']:.1f} | "
                 f"{r['raw']['mae']:.1f} | {r['raw']['bias']:+.1f} | {r['ours']['band']:.0%} | {r['same']['band']:.0%} | "
                 f"{r['gain']:.1f} ({r['gain_ci'][0]:.1f} to {r['gain_ci'][1]:.1f}) |")
    L += ["", "Error is the mean absolute error. The interval resamples whole days, because stations share weather.", "",
          "Published range (10th to 90th percentile of measured / forecast): "
          + "; ".join(f"{k} days {r['spread'][0]:.2f} to {r['spread'][1]:.2f}" for k, r in res.items())
          + ". Copied into `SPREAD` in `publish/forecast.py`.", "",
          "## Read this before quoting it", "",
          "- **" + ("No gain is proven: every interval includes zero." if all(r["gain_ci"][0] <= 0 for r in res.values())
                    else "Some gains exclude zero, others do not: see the table.") +
          "** The average error is lower at each lead, but one season is too short to show it is not luck.",
          "- The CAMS values are the archived past series, which is closer to the truth than a forecast issued days ahead. "
          "Live errors will be larger. The live record is `live_score` in `public/data/forecast.json`.",
          "- One season, Oct-Nov 2025, including Diwali. Half-and-half weights were chosen among six simple recipes on "
          "this same season, so the gain is slightly flattered."]
    with open(os.path.join(HERE, "FORECAST_REPORT.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    print({k: tuple(round(float(x), 2) for x in r["spread"]) for k, r in res.items()})


if __name__ == "__main__":
    main()
