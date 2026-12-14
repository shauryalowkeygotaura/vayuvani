"""Is there a burning-specific signal, or only "the air is dirty"?  (protocol frozen 2026-12-14)

    python -m attribution.validation.signal

PROTOCOL. Written and committed before any of these numbers were computed. Every comparison listed
here is reported, including failures. No cutoff or threshold is changed after the run.

Labels (one per answer key and source; DOWN is always 1.0x, middle hours dropped):
  A. absolute: factor / its campaign median (Rai: per winter), as in every earlier report.
  B. share:    (factor / sum of ALL factors in the same PMF solution) / its campaign median.
     The denominator is the instrument's own apportioned total, NOT CPCB PM2.5, because
     (1) units differ: Rai factors are XRF element mass in PM10 (ug/m3, about a fifth of PM10 mass),
         Wang factors are VOC mixing ratios, ASAP factors are PM2.5 mass; only ASAP is comparable
         to a PM2.5 monitor;
     (2) dividing by CPCB PM2.5 would put a model input in the label's denominator, so a PM-only
         model could "predict" the label through the arithmetic alone.
     Secondary check, ASAP only (the one unit-compatible key): share of CPCB PM2.5, with the model
     trained on Rai share labels (B).
  Elevation thresholds UP = 1.25, 1.5 (primary), 2.0.

Models (logistic regression, class-balanced, imputed, scaled; trained on Rai only; cutoff 0.95 fixed):
  1. PM2.5 only:  log PM2.5.
  2. Gas only:    log NO2, log CO, log SO2, log O3, NO/(NO+NO2). No PM anywhere, not even as a ratio.
  3. Full:        the 12 shipped features.

Evaluation: Rai by blocked weekly CV (weeks w-1..w+1 left out); other keys predicted by a model fit on all
Rai rows. Wang IITD and ASAP share hours with Rai (see STRESS_REPORT.md section 2); not re-split here.

Matched PM: test hours split into PM2.5 terciles (cut points from each key's own test hours). Within each
tercile, AUC and elevated calls, so PM level cannot be what separates the classes.

Reported per key, source, label and model: hours (elevated), AUC, elevated calls right / made, call
rate (all confident calls / hours), and an episode-level 95% interval: Wilson on the number of separate
episodes the elevated calls fall in (gap >= 6 h starts a new one), with the observed precision applied
to that count. Hours inside one episode are not independent, so this is the honest width.
"""

import os

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from . import delhi_rai as R
from . import more_keys as M
from . import ncr as N
from . import stress as S

UPS = (1.25, 1.5, 2.0)
DOWN = 1.0
CUT = 0.95
GAS = ["g_no2", "g_co", "g_so2", "l_o3", "no_frac"]
MODELS = {"PM2.5 only": ["l_pm25"], "Gas only": GAS, "Full (12 shipped)": N.F}
FAM = {"biomass_burning": {"rai": ["SFC1", "SFC2"], "wang": ["SFC1", "SFC2"], "asap": ["Biomass burning"]},
       "traffic": {"rai": ["Non-exhaust"], "wang": ["Traffic1", "Traffic2"]}}


# ------------------------------------------------------------------ inputs
def gas_levels(obs, stations):
    x = R.increments(obs.loc[obs["station_id"].isin(stations)])
    pos = lambda s, lo: s.clip(lower=lo)
    g = pd.DataFrame({"hour": pd.to_datetime(x["hour"], utc=True),
                      "g_no2": np.log10(pos(x["v_no2"], 0.5)),
                      "g_co": np.log10(pos(x["v_co"], 0.01)),
                      "g_so2": np.log10(pos(x["v_so2"], 0.5))})
    return g.groupby("hour").median()


def networks():
    near = {k: R.STATIONS[k] for k in R.NEAREST}
    io = R.fetch_obs(os.path.join(R.CACHE, "cpcb_winters.csv"), near)
    mo = R.fetch_obs(os.path.join(M.CACHE, "cpcb_mriu_hours.csv"), M.MRIU_STATIONS, M.WINTER_2018)
    iitd = R.network_features(io).join(gas_levels(io, tuple(near)))
    mriu = R.network_features(mo, stations=tuple(M.MRIU_STATIONS)).join(gas_levels(mo, tuple(M.MRIU_STATIONS)))
    pm = {"iitd": io.assign(hour=pd.to_datetime(io["hour"], utc=True)).groupby("hour")["pm25"].median()}
    return {"iitd": iitd, "mriu": mriu}, pm


# ------------------------------------------------------------------ labels
def all_factors(key, sheet=None):
    if key == "rai":
        return R.load_factors()
    if key == "wang":
        raw = pd.read_excel(M._file("wang"), sheet_name=sheet, header=None)
        hdr = [str(h).strip() for h in raw.iloc[0]]
        i = hdr.index("time")
        b = raw.iloc[1:, i:i + 7]
        b.columns = hdr[i:i + 7]
        return M._hourly(b["time"], b.drop(columns="time"))
    raw = pd.read_excel(M._file("asap"), sheet_name="High-res PMF", header=None)
    hdr = [str(h).strip() for h in raw.iloc[1]]
    b = raw.iloc[2:].copy()
    b.columns = hdr
    b = b.loc[b["Sampling site"].astype(str).str.upper() == "IITD"]
    return M._hourly(b["Date and Time"], b.drop(columns=["Date and Time", "Sampling site"]))


def over_median(s, per_winter):
    med = s.groupby(s.index.year).transform("median") if per_winter else s.median()
    return s / (med.replace(0, np.nan) if per_winter else (med or np.nan))


def labels(key, f, src, kind, pm25=None):
    cols = FAM[src].get(key)
    if not cols:
        return None
    part = f[cols].sum(axis=1, min_count=1)
    if kind == "absolute":
        s = part
    elif kind == "share":
        s = part / f.sum(axis=1, min_count=1).replace(0, np.nan)
    else:                                   # share of CPCB PM2.5 (ASAP only)
        s = part / pm25.reindex(f.index).clip(lower=1)
    return over_median(s.dropna(), per_winter=(key == "rai"))


# ------------------------------------------------------------------ scoring
def episode_ci(idx_called, right):
    e = S.n_episodes(idx_called)
    if e == 0:
        return (np.nan, np.nan), 0
    prec = right / len(idx_called)
    return S.wilson(round(prec * e), e), e


def score(idx, p, y):
    p, y, idx = np.asarray(p), np.asarray(y), pd.DatetimeIndex(idx)
    up, down = p >= CUT, p <= 1 - CUT
    right = int((y[up] == 1).sum())
    ci, eps = episode_ci(idx[up], right)
    return {"hours": len(y), "pos": int(y.sum()),
            "auc": roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan,
            "calls": int(up.sum()), "right": right, "call_rate": (up | down).mean(), "ci": ci, "eps": eps}


def predictions(d_rai, d_test, cols, is_rai):
    if is_rai:
        idx, p, y = S.oof(d_rai.assign(y=d_rai.y), cols)
        return pd.DatetimeIndex(idx), p, y
    m = S.lr().fit(d_rai[cols], d_rai.y)
    return d_test.index, m.predict_proba(d_test[cols])[:, 1], d_test.y.to_numpy()


def frame(net, lab, up):
    j = net.join(lab.rename("e"), how="inner")
    j = j[(j.e >= up) | (j.e <= DOWN)].copy()
    j["y"] = (j.e >= up).astype(int)
    return j


KEYS = [("rai", "iitd", None, "Rai IITD (held-out weeks)"), ("wang", "iitd", "Figure 3", "Wang IITD"),
        ("asap", "iitd", None, "ASAP IITD"), ("wang", "mriu", "Figure 4", "Wang MRIU")]


def run():
    nets, pm = networks()
    facs = {(k, sh): all_factors(k, sh) for k, _, sh, _ in KEYS}
    rows, strata = [], []
    for src in FAM:
        kinds = ["absolute", "share"]
        for kind in kinds + (["share_cpcb_pm25"] if src == "biomass_burning" else []):
            for up in UPS:
                lab_rai = labels("rai", facs[("rai", None)], src, "share" if kind == "share_cpcb_pm25" else kind)
                d_rai = frame(nets["iitd"], lab_rai, up)
                for key, site, sh, name in KEYS:
                    if kind == "share_cpcb_pm25" and key != "asap":
                        continue
                    lab = labels(key, facs[(key, sh)], src, kind, pm.get(site))
                    if lab is None:
                        continue
                    d = d_rai if key == "rai" else frame(nets[site], lab, up)
                    if d.y.nunique() < 2:
                        continue
                    for mname, cols in MODELS.items():
                        idx, p, y = predictions(d_rai, d, cols, key == "rai")
                        r = score(idx, p, y)
                        rows.append({"source": src, "label": kind, "up": up, "key": name, "model": mname, **r})
                        if up == 1.5 and kind in ("absolute", "share"):
                            pm25 = d.loc[idx, "l_pm25"].to_numpy()
                            qs = np.nanquantile(pm25, [1 / 3, 2 / 3])
                            for t, (lo, hi) in enumerate(((-np.inf, qs[0]), (qs[0], qs[1]), (qs[1], np.inf))):
                                m = (pm25 > lo) & (pm25 <= hi)
                                if m.sum() < 20 or len(set(y[m])) < 2:
                                    continue
                                strata.append({"source": src, "label": kind, "key": name, "model": mname,
                                               "tercile": t + 1, **score(idx[m], p[m], y[m])})
    return pd.DataFrame(rows), pd.DataFrame(strata)


# ------------------------------------------------------------------ report
def fmt_ci(ci):
    return "n/a" if np.isnan(ci[0]) else f"{ci[0]:.0%}-{ci[1]:.0%}"


def fmt_calls(r):
    return f"{r['right']}/{r['calls']}" + (f" ({r['right'] / r['calls']:.0%})" if r["calls"] else "")


def report(res, st):
    L = ["# Burning signal or dirty air? (protocol frozen 2026-12-14, see signal.py)", "",
         "Logistic regression trained on Rai only, cutoff 0.95. Elevated calls = what a card would show. "
         "Episode CI = Wilson 95% on the number of separate episodes (gap >= 6 h), the honest width. "
         "Labels: absolute = factor over its median; share = factor's fraction of its own PMF solution over "
         "its median; share_cpcb_pm25 = ASAP factor over CPCB PM2.5 (secondary).", ""]
    for src in res.source.unique():
        for kind in res[res.source == src].label.unique():
            for up in UPS:
                sub = res[(res.source == src) & (res.label == kind) & (res.up == up)]
                if sub.empty:
                    continue
                L += [f"## {src}, {kind} label, elevated >= {up}x" + (" (primary)" if up == 1.5 else ""), "",
                      "| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |",
                      "|---|---|---|---|---|---|---|---|"]
                for _, r in sub.iterrows():
                    L.append(f"| {r.key} | {r.model} | {r.hours} ({r.pos}) | {r.auc:.2f} | {fmt_calls(r)} | "
                             f"{r.eps} | {fmt_ci(r.ci)} | {r.call_rate:.0%} |")
                L.append("")
    L += ["## Matched PM: within PM2.5 terciles (threshold 1.5x)", "",
          "If PM level were the whole story, AUC inside a tercile would fall to about 0.5.", "",
          "| Source | Label | Answer key | Model | Tercile | Hours (elevated) | AUC | Elevated calls right | Episodes |",
          "|---|---|---|---|---|---|---|---|---|"]
    for _, r in st.iterrows():
        L.append(f"| {r.source} | {r.label} | {r.key} | {r.model} | {r.tercile} | {r.hours} ({r.pos}) | "
                 f"{r.auc:.2f} | {fmt_calls(r)} | {r.eps} |")
    return "\n".join(L) + "\n"


def main():
    res, st = run()
    t = report(res, st)
    with open(os.path.join(R.HERE, "SIGNAL_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(t)
    print(t)


if __name__ == "__main__":
    main()
