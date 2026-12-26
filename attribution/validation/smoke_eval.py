"""
Score the farm smoke detector against the rule in SITE_RULES.md, part A.

    python -m attribution.validation.smoke_eval
"""

import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from ..engine import smoke
from .site_data import DIR

HERE = Path(__file__).parent
ROTATE = [(d, 0) for d in range(30, 360, 30)]
SHIFT = [(0, 24 * d) for d in (-25, -20, -15, -12, -9, -7, -5, 5, 7, 9, 12, 15, 20, 25)]


def daily(arrive, ugm3) -> pd.Series:
    t = pd.to_datetime(arrive * 3600, unit="s") + pd.Timedelta(hours=5.5)
    return pd.Series(ugm3, index=t).groupby(t.strftime("%Y-%m-%d")).mean()


def _run(args):
    paths, fires, rot, shift = args
    return daily(paths[0], smoke.arriving(paths, fires, rot, shift))


def score(est: pd.Series, dss: pd.Series) -> float:
    j = pd.concat([est, dss], axis=1).dropna()
    return float(spearmanr(j.iloc[:, 0], j.iloc[:, 1]).statistic)


def main():
    dss = pd.read_csv(HERE / "reference/dss_daily.csv").set_index("date")["share_pct"]
    every = pickle.loads((DIR / "fires.pkl").read_bytes())["farm"]
    L = ["# Farm smoke detector: results", "", "Rule: SITE_RULES.md part A, fixed before scoring. 2025 decides.", "",
         "| Year | Days with a DSS figure | Correlation | Best placebo | Placebos beaten | Fire power alone | Flagged days right | DSS smoke days found |",
         "|---|---|---|---|---|---|---|---|"]
    with ProcessPoolExecutor(4) as ex:
        for y in (2024, 2025):
            w = pickle.loads((DIR / f"aloft_{y}.pkl").read_bytes())
            mine = [f for f in every if f["acq_time"].year == y]
            fires, paths = smoke.fire_arrays(mine), smoke.back_paths(w)
            runs = list(ex.map(_run, [(paths, fires, r, s) for r, s in [(0, 0)] + ROTATE + SHIFT]))
            real, truth = runs[0], dss[dss.index.str.startswith(str(y))]
            rho, fake = score(real, truth), [score(r, truth) for r in runs[1:]]
            frp = pd.Series({d: g for d, g in pd.Series([f["frp"] or 0 for f in mine]).groupby(
                [str((pd.Timestamp(f["acq_time"]) + pd.Timedelta(hours=5.5)).date()) for f in mine]).sum().items()})
            j = pd.concat([real.rename("est"), truth.rename("dss")], axis=1).dropna()
            flag, pos = j.est >= smoke.SMOKE_DAY_UGM3, j.dss >= 10
            hit = int((flag & pos).sum())
            L.append(f"| {y} | {len(j)} | {rho:.2f} | {np.nanmax(fake):.2f} | {np.mean([rho > f for f in fake]):.0%} of {len(fake)} "
                     f"| {score(frp, truth):.2f} | {hit} of {int(flag.sum())} | {hit} of {int(pos.sum())} |")
            j.round(2).to_csv(DIR / f"smoke_{y}.csv")
            print(j.round(1).T.to_string())
            print("season mean ug/m3", round(real.mean(), 1), "days flagged", int((real >= 10).sum()), "of", len(real))
    (HERE / "SMOKE_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
