"""Stress tests asked for by the first outside critique (2026-12-14).

    python -m attribution.validation.stress

Answers, with counts rather than percentages:
1. Does chemistry carry source information, or does the model just learn "how polluted is it"?
   Same logistic model, same splits, different inputs: PM2.5 only, PM only, time only,
   chemistry without PM levels, all 12 features.
2. Raw numbers behind the headline: "elevated" calls (what a card shows) and "not elevated" calls
   counted separately, each with a Wilson 95% interval and the number of separate episodes the
   "elevated" calls fall in (runs of called hours with gaps under 6 h count as one episode).
3. Wang IITD and ASAP scored again on only the hours that are NOT in Rai's training rows.
4. Train on 2018 rows of every key, test on Rai 2019, as code (the earlier run was not committed).
5. Calibration: Brier score and expected calibration error, plus isotonic-calibrated boosting.

Labels and features are exactly those of benchmark.py (ncr.data). Training is Rai only unless said.
"""

import os

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import delhi_rai as R
from . import ncr as N

T = N.T
F = N.F
PM_LEVEL = ["l_pm25", "l_coarse"]
FEATURE_SETS = {
    "PM2.5 level only": ["l_pm25"],
    "PM only (levels + fine fractions)": ["l_pm25", "l_coarse", "fine", "d_fine"],
    "Time only (hour of day, day of season)": ["hsin", "hcos", "doy"],
    "Chemistry, no PM levels": [f for f in F if f not in PM_LEVEL],
    "All 12 features (shipped)": F,
}
GAP_H = 6


def with_time(d):
    d = d.copy()
    h = d.index.hour + d.index.minute / 60
    d["hsin"], d["hcos"] = np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)
    d["doy"] = d.index.dayofyear
    return d


def lr():
    return make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (c - h, c + h)


def n_episodes(idx):
    if len(idx) == 0:
        return 0
    t = pd.DatetimeIndex(sorted(idx))
    gaps_h = np.diff(t.values).astype("timedelta64[s]").astype(float) / 3600
    return int(1 + (gaps_h >= GAP_H).sum())


def counts(idx, p, y, cut=T):
    """Raw counts for the two kinds of confident call."""
    p, y, idx = np.asarray(p), np.asarray(y), pd.DatetimeIndex(idx)
    up, down = p >= cut, p <= 1 - cut
    ku, nu, kd, nd = int((y[up] == 1).sum()), int(up.sum()), int((y[down] == 0).sum()), int(down.sum())
    return {"hours": len(y), "up_hours": int(y.sum()),
            "up_calls": nu, "up_right": ku, "up_ci": wilson(ku, nu), "up_episodes": n_episodes(idx[up]),
            "up_recall": ku / max(int(y.sum()), 1),
            "down_calls": nd, "down_right": kd, "down_ci": wilson(kd, nd),
            "auc": roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan,
            "brier": brier_score_loss(y, p), "ece": ece(p, y)}


def ece(p, y, bins=10):
    p, y = np.asarray(p), np.asarray(y)
    e, edges = 0.0, np.linspace(0, 1, bins + 1)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi) if hi < 1 else (p >= lo)
        if m.any():
            e += m.mean() * abs(p[m].mean() - y[m].mean())
    return e


def oof(d, cols, make=lr):
    """Blocked weekly CV (weeks w-1..w+1 dropped), as benchmark.oof."""
    w = N.wk(d.index)
    p = pd.Series(np.nan, index=d.index)
    for wi in np.unique(w):
        k = (w < wi - 1) | (w > wi + 1)
        if d[k].y.nunique() < 2:
            continue
        p[w == wi] = make().fit(d[k][cols], d[k].y).predict_proba(d[w == wi][cols])[:, 1]
    m = p.notna()
    return d.index[m], p[m].to_numpy(), d.y[m].to_numpy()


def evaluate(df, cols, make=lr):
    """Per source and key: Rai by OOF weeks, others by a model fit on all Rai rows."""
    out = []
    for src in N.SRC:
        d = df[df.src == src]
        rai = d[(d.key == "rai") & (d.site == "iitd")]
        for key, site, label in KEYS:
            test = d[(d.key == key) & (d.site == site)]
            if test.empty or test.y.nunique() < 2:
                continue
            if key == "rai":
                idx, p, y = oof(rai, cols, make)
            else:
                idx, p, y = test.index, make().fit(rai[cols], rai.y).predict_proba(test[cols])[:, 1], test.y.to_numpy()
            out.append({"source": src, "key": label, **counts(idx, p, y)})
    return out


KEYS = [("rai", "iitd", "Rai IITD (held-out weeks)"), ("wang", "iitd", "Wang IITD"),
        ("asap", "iitd", "ASAP IITD"), ("wang", "mriu", "Wang MRIU")]


def non_overlap(df):
    """Wang IITD and ASAP on hours absent from Rai's rows for that source."""
    out = []
    for src in N.SRC:
        d = df[df.src == src]
        rai = d[(d.key == "rai") & (d.site == "iitd")]
        m = lr().fit(rai[F], rai.y)
        for key, label in (("wang", "Wang IITD"), ("asap", "ASAP IITD")):
            t = d[(d.key == key) & (d.site == "iitd")]
            if t.empty:
                continue
            for name, sub in (("all hours", t), ("not in Rai rows", t[~t.index.isin(rai.index)]),
                              ("other days than Rai", t[~t.index.normalize().isin(rai.index.normalize())])):
                if sub.y.nunique() < 2:
                    out.append({"source": src, "key": f"{label}, {name}", "hours": len(sub), "note": "one class only"})
                    continue
                out.append({"source": src, "key": f"{label}, {name}",
                            **counts(sub.index, m.predict_proba(sub[F])[:, 1], sub.y.to_numpy())})
    return out


def temporal(df):
    """Train on every key's 2018 rows, test on Rai 2019 (no 2019 row in training or cutoff choice here)."""
    out = []
    for src in N.SRC:
        d = df[df.src == src]
        tr = d[d.index.year == 2018]
        te = d[(d.key == "rai") & (d.index.year == 2019)]
        tr_rai = tr[tr.key == "rai"]
        if te.y.nunique() < 2:
            continue
        for name, train in (("pooled 2018 keys", tr), ("Rai 2018 only", tr_rai)):
            p = lr().fit(train[F], train.y).predict_proba(te[F])[:, 1]
            for cut in (0.95, 0.85):
                out.append({"source": src, "key": f"Rai 2019, {name}, cutoff {cut}", **counts(te.index, p, te.y.to_numpy(), cut)})
    return out


def calibration(df):
    makes = {"Logistic regression": lr,
             "Gradient boosting": lambda: HistGradientBoostingClassifier(class_weight="balanced", random_state=0),
             "Gradient boosting + isotonic": lambda: CalibratedClassifierCV(
                 HistGradientBoostingClassifier(random_state=0), method="isotonic", cv=5)}
    out = []
    for name, make in makes.items():
        for r in evaluate(df, F, make):
            out.append({"model": name, **r})
    return out


def ci(r, side):
    lo, hi = r[f"{side}_ci"]
    return "n/a" if np.isnan(lo) else f"{lo:.0%}-{hi:.0%}"


def frac(k, n):
    return f"{k}/{n}" + (f" ({k / n:.0%})" if n else "")


def table(rows, first="Answer key", extra=None):
    h = f"| {first} | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |"
    L = [h, "|---" * 9 + "|"]
    for r in rows:
        if "auc" not in r:
            L.append(f"| {r['key']} | {r['hours']} | {r.get('note', '')} | | | | | | |")
            continue
        name = r[extra] if extra else r["key"]
        L.append(f"| {name} | {r['hours']} ({r['up_hours']}) | {r['auc']:.2f} | {frac(r['up_right'], r['up_calls'])} | "
                 f"{ci(r, 'up')} | {r['up_episodes']} | {r['up_recall']:.0%} | {frac(r['down_right'], r['down_calls'])} | {ci(r, 'down')} |")
    return L


def main():
    df = N.data()
    df = with_time(df)
    L = ["# Stress tests (2026-12-14)", "",
         "Every number below is a count. 'Elevated calls' are what a card shows (P >= cutoff); "
         "'not-elevated calls' are P <= 1 - cutoff. CI = Wilson 95% interval, which treats hours as independent, "
         "so it is too narrow: the episode column says how many separate events the elevated calls fall in "
         f"(a gap of {GAP_H} h or more starts a new episode). Training is Rai only unless the row says otherwise.", ""]
    for src in N.SRC:
        L += [f"## {src}", "", "### 1. Feature ablation (logistic regression, cutoff 0.95)", ""]
        for name, cols in FEATURE_SETS.items():
            rows = [r for r in evaluate(df, cols) if r["source"] == src]
            L += [f"**{name}**", ""] + table(rows) + [""]
    L += ["## 2. Unseen keys without Rai's hours", ""]
    for src in N.SRC:
        L += [f"### {src}", ""] + table([r for r in non_overlap(df) if r["source"] == src]) + [""]
    L += ["## 3. Train on 2018, test on Rai 2019", ""]
    for src in N.SRC:
        L += [f"### {src}", ""] + table([r for r in temporal(df) if r["source"] == src]) + [""]
    L += ["## 4. Calibration (cutoff 0.95)", "",
          "| Source | Answer key | Model | Brier (lower is better) | ECE | Elevated calls right | 95% CI |",
          "|---|---|---|---|---|---|---|"]
    for r in calibration(df):
        L.append(f"| {r['source']} | {r['key']} | {r['model']} | {r['brier']:.3f} | {r['ece']:.3f} | "
                 f"{frac(r['up_right'], r['up_calls'])} | {ci(r, 'up')} |")
    t = "\n".join(L) + "\n"
    with open(os.path.join(R.HERE, "STRESS_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(t)
    print(t)


if __name__ == "__main__":
    main()
