"""Figure 1: precision vs coverage for the abstaining logistic model, per answer key and source.

    python paper/make_figure.py     (from the repo root; writes paper/fig_coverage.pdf and .csv)

Same protocol as attribution/validation/benchmark.py: trained on Rai 2020 only; Rai scored on held-out weeks.
Each point is one confidence cutoff (0.50 to 0.99); calls below the cutoff are "unsure".
"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from attribution.validation import benchmark as B  # noqa: E402
from attribution.validation import ncr as N  # noqa: E402

HERE = os.path.dirname(__file__)
CUTS = np.round(np.arange(0.50, 0.995, 0.01), 2)
# Validated categorical order (dataviz reference palette, light); line style is the secondary encoding.
STYLE = {"Rai 2020 IITD (held-out weeks)": ("#257de0", "-", "Rai IITD (held-out)"),
         "Wang 2020 IITD (unseen)": ("#f47230", "--", "Wang IITD"),
         "ASAP-Delhi IITD (unseen)": ("#00b894", ":", "ASAP IITD"),
         "Wang 2020 MRIU Faridabad (unseen)": ("#f2a600", "-.", "Wang MRIU")}


def curves(df):
    make = B.models()["Logistic regression"]
    rows = []
    for src in N.SRC:
        d = df[df.src == src]
        rai = d[(d.key == "rai") & (d.site == "iitd")]
        for key, site, label in B.KEYS:
            test = d[(d.key == key) & (d.site == site)]
            if test.empty or test.y.nunique() < 2:
                continue
            if key == "rai":
                p, y = B.oof(rai, make)
            else:
                p, y = make().fit(rai[N.F], rai.y).predict_proba(test[N.F])[:, 1], test.y.to_numpy()
            conf, ok = np.maximum(p, 1 - p), (p >= 0.5).astype(int) == y
            w = np.where(y == 1, 1 / (y == 1).sum(), 1 / (y == 0).sum())   # class-balanced, as in ncr.score
            for c in CUTS:
                m = conf >= c
                if m.sum() < 10:      # too few calls to quote a precision
                    continue
                rows.append({"source": src, "key": label, "cutoff": c,
                             "coverage": w[m].sum() / w.sum(), "precision": (w * ok)[m].sum() / w[m].sum(),
                             "calls": int(m.sum())})
    return pd.DataFrame(rows)


def plot(cv):
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#9c9c9c", "xtick.color": "#555555", "ytick.color": "#555555"})
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7), sharey=True)
    for ax, src, title in zip(axes, N.SRC, ("Biomass burning", "Traffic")):
        for key, (color, ls, short) in STYLE.items():
            s = cv[(cv.source == src) & (cv.key == key)].sort_values("coverage")
            if s.empty:
                continue
            ax.plot(s.coverage * 100, s.precision * 100, color=color, ls=ls, lw=2, label=short)
            at = s[s.cutoff == 0.95]
            if not at.empty:
                ax.plot(at.coverage * 100, at.precision * 100, "o", ms=5, color=color,
                        markeredgecolor="white", markeredgewidth=1.2, zorder=3)
            end = s.iloc[-1]
            ax.annotate(short, (end.coverage * 100, end.precision * 100), xytext=(3, 0),
                        textcoords="offset points", fontsize=7, color="#333333", va="center")
        ax.set_title(title, fontsize=9, loc="left", color="#222222")
        ax.set_xlabel("Coverage (% of hours called)")
        ax.set_xlim(0, 118)
        ax.set_ylim(60, 101)
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
    axes[0].set_ylabel("Precision of calls (%)")
    axes[1].legend(frameon=False, fontsize=7, loc="lower left")
    fig.text(0.01, -0.02, "Dots: the 0.95 cutoff used in production. Logistic regression trained on Rai 2020 only.",
             fontsize=6.5, color="#555555")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_coverage.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(HERE, "fig_coverage.png"), dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    cv = curves(N.data())
    cv.to_csv(os.path.join(HERE, "fig_coverage.csv"), index=False)
    plot(cv)
    print(cv[cv.cutoff.isin([0.5, 0.95])].round(3).to_string(index=False))
