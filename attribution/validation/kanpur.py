"""Average-mix baseline, a first test outside Delhi NCR, and black carbon (protocol frozen 2026-12-20)

    python -m attribution.validation.kanpur

Data: Chakraborty et al. 2026 (AMT 19, 8077), Kanpur test set, Zenodo 24308604, CC BY 4.0. 13-24 Dec 2024,
30-min rows averaged to clock hours. Inputs come from a calibrated low-cost unit (CO, NO2, O3, SO2, PM2.5)
plus an AE-51 black carbon (BC) monitor, NOT from a CPCB station. Labels are PMF factors: elemental (Xact)
and organic (AMS).

PROTOCOL. Written before any model was scored. Seen beforehand: label counts, input ranges, the paper's
abstract-level results and its published per-source errors. Everything listed is reported, failures included.

Labels and thresholds as in signal.py: factor (absolute) or factor / sum of its own solution (share), over the
campaign median (Rai: per winter). UP = 1.25, 1.5 (primary), 2.0; DOWN = 1.0; middle dropped.
  burning: Rai SFC1+SFC2 | Kanpur elemental SFC-1+SFC-2 | Kanpur organic BBOA-1+BBOA-2
  traffic: Rai Non-exhaust | Kanpur elemental Non-Exhaust | Kanpur organic HOA

PART 1. Trivial baselines.
  1a. Calls: "always say elevated" is right at the base rate. Compared with the shipped model's elevated calls.
  1b. Shares (the paper's own baseline): predict the factor's fraction of its solution with ridge regression and
      with a constant (training mean; training median also shown, as it is the best constant for MAE).
      Blocked CV inside each key: weeks +-1 left out in Delhi, days +-1 left out in Kanpur.
      "Beats the average mix" only if the day-bootstrap 95% interval of (MAE mean - MAE model) is above 0.

PART 2. Rai-trained model on Kanpur. No PM10 or NO in Kanpur, so the 12-feature model cannot run. Reduced sets:
  PM2.5 only; Gas only (NO2, CO, SO2, O3); PM2.5 + gases. Logistic regression, cutoff 0.95.
  Primary: inputs as log ratio to the site's own campaign median (Rai: per winter), which cancels units and fixed
  sensor bias but uses the whole campaign. Secondary: levels, assuming Kanpur gases are ppm (CO) and ppb.
  Primary key elemental (same instrument type as Rai). Organic is a cross-instrument check.
  "Transfers" only if AUC >= 0.70 AND elevated calls are >= 80% right over >= 5 episodes, at 1.5x.

PART 3. Does black carbon add burning signal? Trained and tested inside Kanpur, leave-day-out (+-1 day dropped).
  PM2.5 + gases versus PM2.5 + gases + BC (also PM2.5 only and BC only).
  "BC adds burning-specific signal" only if, on the SHARE label, adding BC gains >= 0.05 AUC and reaches >= 0.70 on
  organic at 1.5x AND on elemental at 1.25x (1.5x has 7 positive hours there). Absolute labels and traffic are
  reported but cannot satisfy the rule. Intervals: bootstrap over days, 2000 draws, seed 0.
"""

import hashlib
import io
import os
import zipfile

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .. import http
from . import delhi_rai as R
from . import ncr as N
from . import signal as G
from . import stress as S

URL = "https://zenodo.org/api/records/24308604/files/AMT_E1_Zenodo_Release_FINAL.zip/content"
MD5 = "dae2d608d863c9bedb2d7aea725e76da"
CACHE = os.path.join(R.CACHE, "..", "kanpur")
INPUTS = ["CO", "NO2", "O3", "SO2", "PM2.5", "BC", "vocconc", "temp", "humidity"]
FAM = {"elemental": {"biomass_burning": ["SFC-1", "SFC-2"], "traffic": ["Non-Exhaust"]},
       "organic": {"biomass_burning": ["BBOA-1", "BBOA-2"], "traffic": ["HOA"]}}
GASES = ["g_no2", "g_co", "g_so2", "l_o3"]
REDUCED = {"PM2.5 only": ["l_pm25"], "Gas only": GASES, "PM2.5 + gases": ["l_pm25"] + GASES}
WITHIN = {"PM2.5 only": ["l_pm25"], "BC only": ["l_bc"], "PM2.5 + gases": ["l_pm25"] + GASES,
          "PM2.5 + gases + BC": ["l_pm25"] + GASES + ["l_bc"]}
# 25 C, 1 atm: mg/m3 per ppm (CO), ug/m3 per ppb (others)
TO_MASS = {"CO": 1.145, "NO2": 1.88, "SO2": 2.62, "O3": 1.96}
DRAWS = 2000


# ------------------------------------------------------------------ data
def workbook(key):
    path = os.path.join(CACHE, f"kanpur_{key}.xlsx")
    if not os.path.exists(path):
        raw = http.get(URL, timeout=300).content
        if hashlib.md5(raw).hexdigest() != MD5:
            raise http.BadResponse("Kanpur archive: checksum mismatch")
        os.makedirs(CACHE, exist_ok=True)
        # Read the workbook only; the archive's .joblib models are pickles and are never loaded.
        data = zipfile.ZipFile(io.BytesIO(raw)).read(f"data/Kanpur_E1_{key.capitalize()}_Test_Only.xlsx")
        with open(path, "wb") as fh:
            fh.write(data)
    return pd.read_excel(path, sheet_name="Test")


def hourly(d):
    """Clock-hour means. Stamps are local time and sit 1 ms before the half hour, so round first."""
    h = pd.to_datetime(d["dt_time"]).dt.round("min").dt.floor("h").dt.tz_localize("Asia/Kolkata")
    g = d.drop(columns="dt_time").groupby(h.rename("hour")).mean()
    log = lambda c, lo, k=1.0: np.log10((g[c] * k).clip(lower=lo))
    x = pd.DataFrame({"l_pm25": log("PM2.5", 1), "g_no2": log("NO2", 0.5, TO_MASS["NO2"]),
                      "g_co": log("CO", 0.01, TO_MASS["CO"]), "g_so2": log("SO2", 0.5, TO_MASS["SO2"]),
                      "l_o3": log("O3", 1, TO_MASS["O3"]), "l_bc": log("BC", 1)})
    return x, g[[c for c in g if c not in INPUTS]]


def label(f, cols, kind):
    s = f[cols].sum(axis=1)
    return G.over_median(s / f.sum(axis=1) if kind == "share" else s, per_winter=False)


def centred(x, per_winter):
    return x - (x.groupby(x.index.year).transform("median") if per_winter else x.median())


def local_day(idx):
    return pd.DatetimeIndex(idx).tz_convert("Asia/Kolkata").tz_localize(None).normalize()


# ------------------------------------------------------------------ out-of-fold predictions
def week_groups(idx):
    return N.wk(idx).to_numpy()


def day_groups(idx):
    d = local_day(idx)
    return ((d - d.min()).days).to_numpy()


def oof(x, y, groups, fit_predict):
    """Leave group g out, dropping g-1 and g+1 from training too."""
    p = np.full(len(y), np.nan)
    for g in np.unique(groups):
        tr, te = np.abs(groups - g) > 1, groups == g
        if tr.sum() >= 20 and len(np.unique(y[tr])) > 1:
            p[te] = fit_predict(x[tr], y[tr], x[te])
    return p


def logit(xtr, ytr, xte):
    return S.lr().fit(xtr, ytr).predict_proba(xte)[:, 1]


def ridge(xtr, ytr, xte):
    return np.clip(make_pipeline(SimpleImputer(), StandardScaler(), Ridge()).fit(xtr, ytr).predict(xte), 0, 1)


def day_boot(idx, stat):
    """95% interval of stat(row positions), resampling whole days."""
    day = pd.Series(np.arange(len(idx))).groupby(local_day(idx).to_numpy()).apply(np.array).tolist()
    rng = np.random.default_rng(0)
    v = [stat(np.concatenate([day[i] for i in rng.integers(0, len(day), len(day))])) for _ in range(DRAWS)]
    return tuple(np.nanquantile(v, [0.025, 0.975]))


def auc(y, p):
    return roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan


# ------------------------------------------------------------------ part 1
def call_baseline(nets, facs):
    out = []
    for src in G.FAM:
        d_rai = G.frame(nets["iitd"], G.labels("rai", facs["rai", None], src, "absolute"), 1.5)
        for key, site, sh, name in G.KEYS:
            lab = G.labels(key, facs[key, sh], src, "absolute")
            if lab is None:
                continue
            d = d_rai if key == "rai" else G.frame(nets[site], lab, 1.5)
            r = G.score(*G.predictions(d_rai, d, N.F, key == "rai"))
            out.append({"source": src, "key": name, **r})
    return out


def share_row(name, src, inputs, x, y, groups):
    preds = {"model": oof(x, y, groups, ridge),
             "mean": oof(x, y, groups, lambda a, b, c: np.full(len(c), b.mean())),
             "median": oof(x, y, groups, lambda a, b, c: np.full(len(c), np.median(b)))}
    ok = np.all([np.isfinite(p) for p in preds.values()], axis=0)
    err = {k: np.abs(p[ok] - y[ok]) for k, p in preds.items()}
    gain = err["mean"] - err["model"]
    return {"key": name, "source": src, "inputs": inputs, "hours": int(ok.sum()), "share": y[ok].mean(),
            **{k: e.mean() for k, e in err.items()}, "ci": day_boot(x.index[ok], lambda i: gain[i].mean())}


def share_baseline(nets, facs, kan):
    out = []
    for src in G.FAM:
        for key, site, sh, name in G.KEYS:
            cols = G.FAM[src].get(key)
            if not cols:
                continue
            f = facs[key, sh]
            y = (f[cols].sum(axis=1, min_count=1) / f.sum(axis=1, min_count=1).replace(0, np.nan)).rename("y")
            j = nets[site][N.F].join(y.dropna(), how="inner")
            out.append(share_row(name, src, "Full (12 shipped)", j[N.F], j.y.to_numpy(), week_groups(j.index)))
        for key, (x, f) in kan.items():
            y = (f[FAM[key][src]].sum(axis=1) / f.sum(axis=1)).to_numpy()
            for m in ("PM2.5 + gases", "PM2.5 + gases + BC"):
                out.append(share_row(f"Kanpur {key}", src, m, x[WITHIN[m]], y, day_groups(x.index)))
    return out


# ------------------------------------------------------------------ part 2
def transfer(nets, facs, kan):
    out = []
    for scale in ("relative", "levels"):
        rx = nets["iitd"][["l_pm25"] + GASES]
        for src in G.FAM:
            for kind in ("absolute", "share"):
                lab = G.labels("rai", facs["rai", None], src, kind)
                base = rx[rx.index.isin(lab.index)]
                base = centred(base, True) if scale == "relative" else base
                for key, (x, f) in kan.items():
                    tx = centred(x, False) if scale == "relative" else x
                    for up in G.UPS:
                        tr, te = G.frame(base, lab, up), G.frame(tx, label(f, FAM[key][src], kind), up)
                        if te.y.nunique() < 2:
                            continue
                        for m, cols in REDUCED.items():
                            out.append({"scale": scale, "source": src, "label": kind, "key": key, "up": up, "model": m,
                                        **G.score(te.index, logit(tr[cols], tr.y, te[cols]), te.y)})
    return pd.DataFrame(out)


def rai_reduced(nets, facs):
    """The same reduced model on Rai's own held-out weeks: what Kanpur should be compared with."""
    out = []
    for src in G.FAM:
        for kind in ("absolute", "share"):
            lab = G.labels("rai", facs["rai", None], src, kind)
            base = nets["iitd"][["l_pm25"] + GASES]
            d = G.frame(centred(base[base.index.isin(lab.index)], True), lab, 1.5)
            for m, cols in REDUCED.items():
                out.append({"source": src, "label": kind, "model": m, **G.score(*S.oof(d, cols))})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ part 3
def soot(kan):
    out = []
    for key, (x, f) in kan.items():
        for src in G.FAM:
            for kind in ("absolute", "share"):
                for up in G.UPS:
                    d = G.frame(x, label(f, FAM[key][src], kind), up)
                    if d.y.nunique() < 2:
                        continue
                    y, g = d.y.to_numpy(), day_groups(d.index)
                    p = {m: oof(d[c], y, g, logit) for m, c in WITHIN.items()}
                    ok = np.all([np.isfinite(v) for v in p.values()], axis=0)
                    y, p = y[ok], {m: v[ok] for m, v in p.items()}
                    a, b = p["PM2.5 + gases + BC"], p["PM2.5 + gases"]
                    ci = day_boot(d.index[ok], lambda i: auc(y[i], a[i]) - auc(y[i], b[i]))
                    out.append({"key": key, "source": src, "label": kind, "up": up, "hours": len(y), "pos": int(y.sum()),
                                "days": local_day(d.index[ok][y == 1]).nunique(), "auc": {m: auc(y, v) for m, v in p.items()},
                                "gain": auc(y, a) - auc(y, b), "ci": ci})
    return out


def bc_verdict(rows):
    def passes(key, up):
        r = next((r for r in rows if (r["key"], r["source"], r["label"], r["up"]) == (key, "biomass_burning", "share", up)), None)
        return bool(r and r["gain"] >= 0.05 and r["auc"]["PM2.5 + gases + BC"] >= 0.70)
    return passes("organic", 1.5), passes("elemental", 1.25)


def transfer_verdict(r):
    return bool(r["auc"] >= 0.70 and r["calls"] and r["right"] / r["calls"] >= 0.80 and r["eps"] >= 5)


# ------------------------------------------------------------------ report
def run():
    nets, _ = G.networks()
    facs = {(k, sh): G.all_factors(k, sh) for k, _, sh, _ in G.KEYS}
    kan = {k: hourly(workbook(k)) for k in FAM}
    return {"calls": call_baseline(nets, facs), "shares": share_baseline(nets, facs, kan),
            "rai": rai_reduced(nets, facs), "transfer": transfer(nets, facs, kan), "soot": soot(kan)}


def report(r):
    L = ["# Average-mix baseline, Kanpur, and black carbon (protocol frozen 2026-12-20, see kanpur.py)", "",
         "Kanpur data: Chakraborty et al. 2026, Zenodo 24308604, CC BY 4.0 (hourly means computed here). "
         "12 days of one winter at one site, so every Kanpur number is a small-sample result.", "",
         "## 1a. Elevated calls against \"always say elevated\" (1.5x, absolute label)", "",
         "| Source | Answer key | Always say elevated | Kaun's elevated calls | Episodes | Episode CI |", "|---|---|---|---|---|---|"]
    for x in r["calls"]:
        L.append(f"| {x['source']} | {x['key']} | {x['pos']}/{x['hours']} ({x['pos'] / x['hours']:.0%}) | {G.fmt_calls(x)} | "
                 f"{x['eps']} | {G.fmt_ci(x['ci'])} |")
    L += ["", "## 1b. Predicting the share, against the average mix (mean absolute error, lower is better)", "",
          "| Source | Key | Inputs | Hours | Mean share | Model | Average mix | Median mix | Average minus model (95% CI) | Beats average mix |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for x in r["shares"]:
        lo, hi = x["ci"]
        L.append(f"| {x['source']} | {x['key']} | {x['inputs']} | {x['hours']} | {x['share']:.3f} | {x['model']:.4f} | {x['mean']:.4f} | "
                 f"{x['median']:.4f} | {x['mean'] - x['model']:+.4f} ({lo:+.4f} to {hi:+.4f}) | {'yes' if lo > 0 else 'no'} |")
    L += ["", "## 2. Trained on Delhi (Rai), tested on Kanpur", "", "Reference: the same reduced model on Rai's held-out weeks, 1.5x.", "",
          "| Source | Label | Model | Hours (elevated) | AUC | Elevated calls right | Episodes |", "|---|---|---|---|---|---|---|"]
    for _, x in r["rai"].iterrows():
        L.append(f"| {x.source} | {x.label} | {x.model} | {x.hours} ({x.pos}) | {x.auc:.2f} | {G.fmt_calls(x)} | {x.eps} |")
    for scale in ("relative", "levels"):
        L += ["", f"### Kanpur, inputs as {scale}" + (" (primary)" if scale == "relative" else " (unit assumption)"), "",
              "| Source | Label | Key | Elevated >= | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Transfers |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for _, x in r["transfer"][r["transfer"].scale == scale].iterrows():
            v = ("yes" if transfer_verdict(x) else "no") if x.up == 1.5 else ""
            L.append(f"| {x.source} | {x.label} | {x.key} | {x.up}x | {x.model} | {x.hours} ({x.pos}) | {x.auc:.2f} | "
                     f"{G.fmt_calls(x)} | {x.eps} | {v} |")
    org, ele = bc_verdict(r["soot"])
    L += ["", "## 3. Does black carbon add burning signal? (inside Kanpur, leave-day-out)", "",
          f"Frozen rule: organic share at 1.5x {'passes' if org else 'fails'}; elemental share at 1.25x {'passes' if ele else 'fails'}. "
          f"**BC adds burning-specific signal: {'yes' if org and ele else 'no'}.**", "",
          "| Key | Source | Label | Elevated >= | Hours (elevated, days) | " + " | ".join(WITHIN) + " | Gain from BC (95% CI) |",
          "|---|---|---|---|---|" + "---|" * (len(WITHIN) + 1)]
    for x in r["soot"]:
        L.append(f"| {x['key']} | {x['source']} | {x['label']} | {x['up']}x | {x['hours']} ({x['pos']}, {x['days']}) | "
                 + " | ".join(f"{x['auc'][m]:.2f}" for m in WITHIN) + f" | {x['gain']:+.2f} ({x['ci'][0]:+.2f} to {x['ci'][1]:+.2f}) |")
    return "\n".join(L) + "\n"


def main():
    t = report(run())
    with open(os.path.join(R.HERE, "KANPUR_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(t)
    print(t)


if __name__ == "__main__":
    main()
