"""One comparison table for the paper: every method, the same answer keys, all scores.

    python -m attribution.validation.benchmark

Protocol (fixed before any number was looked at):
- Train only on Rai 2020 (IIT Delhi Xact PMF, winters 2018-19).
- Rai itself is scored on held-out weeks (blocked weekly CV, weeks w-1..w+1 dropped from training).
- Wang 2020 (IITD and MRIU VOC PMF) and ASAP-Delhi are never seen in training: true transfer tests.
- Task per source and hour: is the measured source elevated (>= 1.5x key median) or not (<= 1.0x)?
  Middle hours are dropped (R.UP / R.DOWN), as in every other report here.

Metrics:
- AUC: threshold-free ranking quality (0.5 = chance).
- BalAcc: class-balanced accuracy when every clear hour gets a call (no abstention).
- Sel. precision / coverage: class-balanced precision of calls with confidence >= 0.95, and the
  class-weighted share of hours that get a call (ncr.score). This is the abstaining system.
"""

import os

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import delhi_rai as R
from . import ncr as N

F = N.F
# Classic diagnostic-ratio baseline: one chemical ratio per source, no learning beyond its sign.
RATIO = {"biomass_burning": "l_co_pm", "traffic": "l_no2_pm"}
KEYS = [("rai", "iitd", "Rai 2020 IITD (held-out weeks)"),
        ("wang", "iitd", "Wang 2020 IITD (unseen)"),
        ("asap", "iitd", "ASAP-Delhi IITD (unseen)"),
        ("wang", "mriu", "Wang 2020 MRIU Faridabad (unseen)")]


def models():
    return {
        "Logistic regression": lambda: make_pipeline(SimpleImputer(), StandardScaler(),
                                                     LogisticRegression(class_weight="balanced", max_iter=2000)),
        "Random forest": lambda: make_pipeline(SimpleImputer(), RandomForestClassifier(
            n_estimators=300, min_samples_leaf=5, class_weight="balanced", random_state=0, n_jobs=-1)),
        "Gradient boosting": lambda: HistGradientBoostingClassifier(class_weight="balanced", random_state=0),
    }


def ratio_scores(train, test, col):
    """Rank by one ratio; the sign comes from the training rows only."""
    sign = 1.0 if train[col].corr(train["y"]) >= 0 else -1.0
    med = train[col].median()
    x = test[col].fillna(med) * sign
    return x.to_numpy(), (x >= med * sign).astype(int).to_numpy()


def metrics(y, score, hard, p=None):
    y = np.asarray(y)
    out = {"n": len(y), "up": int(y.sum()),
           "auc": roc_auc_score(y, score) if 0 < y.sum() < len(y) else np.nan,
           "balacc": balanced_accuracy_score(y, hard)}
    if p is not None:
        s = N.score(np.asarray(p), y)
        out["sel_precision"], out["sel_coverage"] = s["precision"], s["coverage"]
    return out


def oof(d, make):
    """Blocked weekly CV on one key's rows (same rule as ncr.oof)."""
    w = N.wk(d.index)
    p = pd.Series(np.nan, index=d.index)
    for wi in np.unique(w):
        k = (w < wi - 1) | (w > wi + 1)
        if d[k].y.nunique() < 2:
            continue
        p[w == wi] = make().fit(d[k][F], d[k].y).predict_proba(d[w == wi][F])[:, 1]
    m = p.notna()
    return p[m].to_numpy(), d.y[m].to_numpy()


def oof_ratio(d, col):
    w = N.wk(d.index)
    sc, hd = pd.Series(np.nan, index=d.index), pd.Series(np.nan, index=d.index)
    for wi in np.unique(w):
        k = (w < wi - 1) | (w > wi + 1)
        if d[k].y.nunique() < 2:
            continue
        s, h = ratio_scores(d[k], d[w == wi], col)
        sc[w == wi], hd[w == wi] = s, h
    m = sc.notna()
    return sc[m].to_numpy(), hd[m].to_numpy().astype(int), d.y[m].to_numpy()


def run(df):
    rows = []
    for src in N.SRC:
        d = df[df.src == src]
        rai = d[(d.key == "rai") & (d.site == "iitd")]
        for key, site, label in KEYS:
            test = d[(d.key == key) & (d.site == site)]
            if test.empty or test.y.nunique() < 2:
                continue
            col = RATIO[src]
            if key == "rai":
                sc, hd, y = oof_ratio(rai, col)
            else:
                sc, hd = ratio_scores(rai, test, col)
                y = test.y.to_numpy()
            rows.append({"source": src, "key": label, "method": f"Ratio rule ({col})", **metrics(y, sc, hd)})
            for name, make in models().items():
                if key == "rai":
                    p, y = oof(rai, make)
                else:
                    p, y = make().fit(rai[F], rai.y).predict_proba(test[F])[:, 1], test.y.to_numpy()
                rows.append({"source": src, "key": label, "method": name,
                             **metrics(y, p, (p >= 0.5).astype(int), p)})
    return pd.DataFrame(rows)


def fmt(v, pct=True):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    return f"{v:.1%}" if pct else f"{v:.2f}"


def report(res):
    L = ["# Benchmark: every method, the same answer keys, all scores", "",
         "Trained on Rai 2020 only (IIT Delhi Xact PMF). Rai is scored on held-out weeks; the other keys were "
         "never seen in training. Inputs are routine CPCB hourly data at the nearest stations (no XRF, no VOC "
         "instrument). Sel. = abstaining system, calls only at confidence >= "
         f"{N.T}; precision is class-balanced; coverage is the class-weighted share of hours called.", ""]
    for src in N.SRC:
        L += [f"## {src}", "",
              "| Answer key | Method | Hours (up) | AUC | BalAcc (all hours) | Sel. precision | Sel. coverage |",
              "|---|---|---|---|---|---|---|"]
        for _, r in res[res.source == src].iterrows():
            L.append(f"| {r.key} | {r.method} | {r.n} ({r.up}) | {fmt(r.auc, False)} | {fmt(r.balacc)} | "
                     f"{fmt(r.get('sel_precision'))} | {fmt(r.get('sel_coverage'))} |")
        L.append("")
    L += ["Read it right: the ratio rule has no confidence, so it has no selective row. AUC and BalAcc score "
          "every clear hour; the selective columns score only the hours a method is willing to call. "
          "Unseen keys use different instruments (VOC PTR-MS, high-res PMF), so their factor definitions do not "
          "match Rai's exactly (ASAP puts waste burning in a chloride factor)."]
    return "\n".join(L)


def main():
    res = run(N.data())
    res.to_csv(os.path.join(R.HERE, "BENCHMARK.csv"), index=False)
    t = report(res)
    with open(os.path.join(R.HERE, "BENCHMARK_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(t)
    print(t)


if __name__ == "__main__":
    main()
