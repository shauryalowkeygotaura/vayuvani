"""Is the burning or traffic SHARE predictable once a model is trained at the same site? (EXPLORATORY)

    python -m attribution.validation.share_local

Post hoc: written 2026-12-20 AFTER seeing KANPUR_REPORT.md, where models trained inside a key beat the average mix
on some shares although Rai-trained models do not. Not a confirmatory test. It asks whether that skill is only
the daily cycle, by giving the same ridge model the clock (hour sin/cos) instead of chemistry.
Same labels, blocks, errors and day bootstrap as kanpur.py part 1b.
"""

import os

import numpy as np
import pandas as pd

from . import delhi_rai as R
from . import kanpur as K
from . import ncr as N
from . import signal as G


def clock(idx):
    h = pd.DatetimeIndex(idx).tz_convert("Asia/Kolkata")
    a = 2 * np.pi * (h.hour + h.minute / 60) / 24
    return pd.DataFrame({"hs": np.sin(a), "hc": np.cos(a)}, index=idx)


def compare(name, src, x, y, groups):
    c = clock(x.index)
    both = pd.concat([x, c], axis=1)
    p = {"mean": K.oof(x, y, groups, lambda a, b, t: np.full(len(t), b.mean())),
         "clock": K.oof(c, y, groups, K.ridge), "chem": K.oof(x, y, groups, K.ridge),
         "both": K.oof(both, y, groups, K.ridge)}
    ok = np.all([np.isfinite(v) for v in p.values()], axis=0)
    e = {k: np.abs(v[ok] - y[ok]) for k, v in p.items()}
    ci = lambda a, b: K.day_boot(x.index[ok], lambda i: (e[a] - e[b])[i].mean())
    return {"key": name, "source": src, "hours": int(ok.sum()), "blocks": len(np.unique(groups[ok])),
            **{k: v.mean() for k, v in e.items()}, "chem_vs_clock": ci("clock", "chem"), "both_vs_clock": ci("clock", "both")}


def run():
    nets, _ = G.networks()
    out = []
    for src in G.FAM:
        for key, site, sh, name in G.KEYS:
            cols = G.FAM[src].get(key)
            if not cols:
                continue
            f = G.all_factors(key, sh)
            y = (f[cols].sum(axis=1, min_count=1) / f.sum(axis=1, min_count=1).replace(0, np.nan)).rename("y")
            j = nets[site][N.F].join(y.dropna(), how="inner")
            out.append(compare(name, src, j[N.F], j.y.to_numpy(), K.week_groups(j.index)))
        for key in K.FAM:
            x, f = K.hourly(K.workbook(key))
            y = (f[K.FAM[key][src]].sum(axis=1) / f.sum(axis=1)).to_numpy()
            out.append(compare(f"Kanpur {key}", src, x[K.WITHIN["PM2.5 + gases"]], y, K.day_groups(x.index)))
    return out


def report(rows):
    L = ["# Share prediction with local training (EXPLORATORY, post hoc, see share_local.py)", "",
         "Mean absolute error, lower is better. Trained and tested inside each key with blocked folds. "
         "Intervals: day bootstrap of (clock error - other error); above 0 means better than the clock alone.", "",
         "| Source | Key | Hours | Blocks | Average mix | Clock only | Chemistry | Chemistry + clock | Clock minus chemistry (95% CI) | "
         "Clock minus both (95% CI) |", "|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda a, b, ci: f"{a - b:+.4f} ({ci[0]:+.4f} to {ci[1]:+.4f})"
    for r in rows:
        L.append(f"| {r['source']} | {r['key']} | {r['hours']} | {r['blocks']} | {r['mean']:.4f} | {r['clock']:.4f} | {r['chem']:.4f} | "
                 f"{r['both']:.4f} | {f(r['clock'], r['chem'], r['chem_vs_clock'])} | {f(r['clock'], r['both'], r['both_vs_clock'])} |")
    return "\n".join(L) + "\n"


def main():
    t = report(run())
    with open(os.path.join(R.HERE, "SHARE_LOCAL_REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(t)
    print(t)


if __name__ == "__main__":
    main()
