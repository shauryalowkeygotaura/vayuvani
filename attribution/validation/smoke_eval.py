"""
Score the farm smoke detector against the rules in SITE_RULES.md.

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


def daily(arrive, ugm3) -> pd.Series:
    t = pd.to_datetime(arrive * 3600, unit="s") + pd.Timedelta(hours=5.5)
    return pd.Series(ugm3, index=t).groupby(t.strftime("%Y-%m-%d")).mean()


def _run(args):
    paths, fires, rot, shift = args
    return daily(paths[0], smoke.arriving(paths, fires, rot, shift))


def score(est: pd.Series, dss: pd.Series) -> float:
    j = pd.concat([est, dss], axis=1).dropna()
    return float(spearmanr(j.iloc[:, 0], j.iloc[:, 1]).statistic)


def _year(ex, every, y, turns):
    w = pickle.loads((DIR / f"aloft_{y}.pkl").read_bytes())
    fires, paths = smoke.fire_arrays([f for f in every if f["acq_time"].year == y]), smoke.back_paths(w)
    return list(ex.map(_run, [(paths, fires, r, 0) for r in turns]))


def main():
    """Round 2 (SITE_RULES.md A2). Round 1 is reproduced by commit 0dc6763."""
    truth = {n: pd.read_csv(HERE / f"reference/{n}_daily.csv").set_index("date")["share_pct"] for n in ("safar", "dss")}
    every = pickle.loads((DIR / "fires.pkl").read_bytes())["farm"]
    turns = [0] + list(range(60, 301, 30))
    slides = [d for d in range(-25, 26) if abs(d) >= 5]
    with ProcessPoolExecutor(4) as ex:
        est = {y: _year(ex, every, y, turns) for y in (2021, 2022, 2024, 2025)}
    L = ["| Years | Judge | Days | Correlation | Placebos beaten | Flagged days right | Smoke days found | Days under 10% |",
         "|---|---|---|---|---|---|---|---|"]
    for years, name in (((2021, 2022), "safar"), ((2024, 2025), "dss")):
        t = {y: truth[name][truth[name].index.str.startswith(str(y))] for y in years}

        def both(i=0, slide=0):
            out = []
            for y in years:
                e = est[y][i]
                e = e if not slide else pd.Series(np.roll(e.to_numpy(), slide), index=e.index)
                out.append(score(e, t[y]))
            return float(np.nanmean(out))

        rho, fake = both(), [both(i) for i in range(1, len(turns))] + [both(0, d) for d in slides]
        j = pd.concat([pd.concat([est[y][0].rename("est"), t[y].rename("share")], axis=1).dropna() for y in years])
        print(j.round(1).T.to_string())
        flag, pos = j.est >= smoke.SMOKE_DAY_UGM3, j.share >= 10
        hit = int((flag & pos).sum())
        L.append(f"| {years[0]}, {years[1]} | {name.upper()} | {len(j)} | {rho:.2f} | {np.mean([rho > f for f in fake]):.0%} of {len(fake)} "
                 f"| {hit} of {int(flag.sum())} | {hit} of {int(pos.sum())} | {int((~pos).sum())} |")
        for y in years:
            print(y, "mean", round(est[y][0].mean(), 1), "flagged", int((est[y][0] >= 10).sum()), "of", len(est[y][0]))
    print("\n".join(L))


if __name__ == "__main__":
    main()
