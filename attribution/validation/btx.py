"""Does benzene/toluene carry a burning signal the routine network already measures?  (protocol frozen 2026-12-14)

    python -m attribution.validation.btx

PROTOCOL. Written and committed before any of these numbers were computed (the only numbers seen were
the availability audit below). Every comparison listed here is reported, including failures. No
cutoff, threshold or feature is changed after the run. Burning only.

Availability audit (done first, before this protocol; reproduced by audit()):
  - Of the three stations nearest IIT Delhi, only R K Puram (DL031) has BTX in winter 2018 (79%);
    in winter 2019 Sirifort (DL034, 100%) and Sri Aurobindo Marg (DL036, 77%) have it, DL031 3%.
  - DL018 and DL026 report IDENTICAL benzene for every 2018 hour (r = 1.00): one stream is a copy.
    DL026 is an MRIU station, and MRIU's other station (DL009) is 27% complete, so Wang MRIU has
    no usable BTX: it is reported as "not testable", not scored.
  - Toluene medians jump about 10x between the 2018 and 2019 winters at the same stations, which
    looks like a calibration or reporting change. Raw levels are therefore not comparable across
    stations or winters; features below are anomalies against each station's own trailing week.

Station eligibility, per station and winter, fixed in advance:
  - benzene AND toluene both present on >= 50% of the winter's hours;
  - not part of a pair whose benzene is identical on >= 90% of >= 100 shared hours (both dropped,
    since which one is the original cannot be told);
  - missing values stay missing (never zero). CPCB zeros are already treated as missing upstream.

BTX features (per eligible station, then the median across eligible nearest stations per hour):
  b_lb_anom   log10 benzene  minus its trailing 7-day median (168 h, >= 72 h present, excluding now)
  b_lt_anom   log10 toluene  minus its trailing 7-day median
  b_lbt_anom  log10(B/T)     minus its trailing 7-day median
  b_lbt       log10(B/T) as reported (a ratio, so a shared calibration factor cancels)
  b_d3_lbt    3-hour change in log10(B/T)
  All are causal: only the current hour and earlier hours are used. Values clipped at 0.05 before logs.

Targets (Rai, Wang IITD, ASAP IITD; each instrument's own PMF solution, never mixed):
  A. absolute: burning factor / campaign median (Rai: per winter); UP = 1.25, 1.5, 2.0; DOWN = 1.0.
  B. share:    (burning / sum of all factors in the solution) / campaign median; same thresholds.
  C. dominant: burning (Rai, Wang: SFC1 + SFC2; ASAP: Biomass burning) larger than EVERY other single
     factor in the solution that hour. Binary, no ambiguous band. Exact ties are dropped (counted).
     "Largest factor" is not "majority": the share of hours where burning is > 50% of the solution
     total is reported alongside, descriptively, and not modelled.

Models (logistic regression as signal.py; trained on Rai only; cutoff 0.95 fixed):
  PM2.5 only, Gas only, Full (12 shipped), BTX only, Gas + BTX, Full + BTX.
  Every model for a given key and target is fit and scored on IDENTICAL hours: hours missing any BTX
  feature are dropped for all six, so no model gains by seeing a different subset.

Evaluation: Rai by blocked weekly CV (weeks w-1..w+1 left out); Wang IITD and ASAP by a model fit on all
eligible Rai rows (they share hours with Rai; transfer across instruments, not independent air).
Reported: hours (positive), episodes among positives, AUC, elevated calls right / made, call rate,
episode-level 95% interval (as signal.py).

Pre-specified decision, primary thresholds (A and B at UP = 1.5; C as defined):
  BTX "adds burning signal" for a target only if Full + BTX beats Full by >= 0.05 AUC AND reaches
  >= 0.70 AUC, on Rai held-out weeks AND on at least one of Wang IITD / ASAP. Anything less is
  reported as a negative result. Passing this would NOT meet the Level 2 gate in docs/KAUN.md,
  which also needs an evaluation on independent data.
"""

import itertools
import os

import numpy as np
import pandas as pd

from . import delhi_rai as R
from . import more_keys as M
from . import signal as G
from . import stress as S

MIN_COVER = 0.5
DUP_SHARE, DUP_MIN = 0.9, 100
BTX = ["b_lb_anom", "b_lt_anom", "b_lbt_anom", "b_lbt", "b_d3_lbt"]
SRC = "biomass_burning"
KEYS = [("rai", None, "Rai IITD (held-out weeks)"), ("wang", "Figure 3", "Wang IITD"), ("asap", None, "ASAP IITD")]


def models():
    return {"PM2.5 only": ["l_pm25"], "Gas only": G.GAS, "Full (12 shipped)": list(G.N.F),
            "BTX only": BTX, "Gas + BTX": G.GAS + BTX, "Full + BTX": list(G.N.F) + BTX}


# ------------------------------------------------------------------ BTX inputs
def winter_of(t):
    return pd.DatetimeIndex(t).year


def duplicates(obs):
    """(station, year) pairs whose benzene matches another station on >= DUP_SHARE of shared hours."""
    bad = set()
    for y, g in obs.groupby(winter_of(obs["hour"])):
        p = g.pivot_table(index="hour", columns="station_id", values="benzene")
        for a, b in itertools.combinations(p.columns, 2):
            j = p[[a, b]].dropna()
            if len(j) >= DUP_MIN and (j[a] == j[b]).mean() >= DUP_SHARE:
                bad |= {(a, y), (b, y)}
    return bad


def eligible(obs):
    """(station, year) pairs passing coverage and not duplicated."""
    dup = duplicates(obs)
    ok = set()
    for (s, y), g in obs.groupby([obs["station_id"], winter_of(obs["hour"])]):
        both = (g["benzene"].notna() & g["toluene"].notna()).mean()
        if both >= MIN_COVER and (s, y) not in dup:
            ok.add((s, y))
    return ok


def station_btx(g):
    """Causal BTX features for one station's hourly rows."""
    g = g.set_index("hour").sort_index()
    g = g[~g.index.duplicated()][["benzene", "toluene"]].asfreq("h")
    lb, lt = np.log10(g["benzene"].clip(lower=0.05)), np.log10(g["toluene"].clip(lower=0.05))
    lbt = lb - lt
    trail = lambda s: s - s.rolling(168, min_periods=72).median().shift(1)
    return pd.DataFrame({"b_lb_anom": trail(lb), "b_lt_anom": trail(lt), "b_lbt_anom": trail(lbt),
                         "b_lbt": lbt, "b_d3_lbt": lbt - lbt.shift(3)})


def network_btx(obs, stations):
    obs = obs.loc[obs["station_id"].isin(stations)].copy()
    obs["hour"] = pd.to_datetime(obs["hour"], utc=True)
    ok = eligible(obs)
    parts = []
    for (s, y), g in obs.groupby([obs["station_id"], winter_of(obs["hour"])]):
        if (s, y) in ok:
            parts.append(station_btx(g))
    if not parts:
        return pd.DataFrame(columns=BTX)
    return pd.concat(parts).groupby(level=0).median()


def audit():
    near = {k: R.STATIONS[k] for k in R.NEAREST}
    io = R.fetch_obs(os.path.join(R.CACHE, "cpcb_winters.csv"), R.STATIONS)
    mo = R.fetch_obs(os.path.join(M.CACHE, "cpcb_mriu_hours.csv"), M.MRIU_STATIONS, M.WINTER_2018)
    rows = []
    for name, d, want in (("IIT Delhi nearest", io, near), ("MRIU", mo, M.MRIU_STATIONS)):
        dup = duplicates(io if name.startswith("IIT") else pd.concat([io, mo]))
        for (s, y), g in d.groupby([d["station_id"], winter_of(d["hour"])]):
            if s not in want:
                continue
            both = (g["benzene"].notna() & g["toluene"].notna()).mean()
            rows.append({"site": name, "station": s, "winter": y, "hours": len(g), "both_present": both,
                         "benzene_median": g["benzene"].median(), "toluene_median": g["toluene"].median(),
                         "duplicate": (s, y) in dup, "eligible": both >= MIN_COVER and (s, y) not in dup})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ targets
def dominant(f):
    cols = G.FAM[SRC]
    return lambda key: _dominant(f, cols[key])


def _dominant(f, burn_cols):
    burn = f[burn_cols].sum(axis=1, min_count=1)
    other = f.drop(columns=burn_cols)
    top = other.max(axis=1)
    keep = burn.notna() & top.notna() & (burn != top)
    y = (burn > top).astype(int)[keep]
    majority = (burn / f.sum(axis=1, min_count=1))[keep] > 0.5
    return y, int((~keep & burn.notna() & top.notna()).sum()), float(majority.mean())


def frames(net, f, key, kind, up):
    if kind == "dominant":
        y, ties, maj = _dominant(f, G.FAM[SRC][key])
        j = net.join(y.rename("y"), how="inner")
        return j, {"ties": ties, "majority_share": maj}
    lab = G.labels(key, f, SRC, kind)
    return G.frame(net, lab, up), {}


# ------------------------------------------------------------------ run
def run():
    nets, _ = G.networks()
    near = {k: R.STATIONS[k] for k in R.NEAREST}
    io = R.fetch_obs(os.path.join(R.CACHE, "cpcb_winters.csv"), near)
    net = nets["iitd"].join(network_btx(io, tuple(near)), how="left")
    facs = {k: G.all_factors(k, sh) for k, sh, _ in KEYS}
    rows = []
    targets = [("absolute", u) for u in G.UPS] + [("share", u) for u in G.UPS] + [("dominant", None)]
    for kind, up in targets:
        d_rai, info_rai = frames(net, facs["rai"], "rai", kind, up)
        d_rai = d_rai.dropna(subset=BTX)
        for key, _, name in KEYS:
            if key == "rai":
                d, info = d_rai, info_rai
            else:
                d, info = frames(net, facs[key], key, kind, up)
                d = d.dropna(subset=BTX)
            if len(d) < 30 or d.y.nunique() < 2 or d_rai.y.nunique() < 2:
                rows.append({"label": kind, "up": up, "key": name, "model": "(untestable)",
                             "hours": len(d), "pos": int(d.y.sum()), "rai_pos": int(d_rai.y.sum()), **info})
                continue
            pos_eps = S.n_episodes(d.index[d.y.to_numpy() == 1])
            for mname, cols in models().items():
                idx, p, y = G.predictions(d_rai, d, cols, key == "rai")
                rows.append({"label": kind, "up": up, "key": name, "model": mname,
                             "pos_eps": pos_eps, **G.score(idx, p, y), **info})
    return pd.DataFrame(rows)


def decide(res):
    out = {}
    for kind, up in (("absolute", 1.5), ("share", 1.5), ("dominant", None)):
        r = res[(res.label == kind) & ((res.up == up) if up else res.up.isna())]
        verdict = {}
        for _, _, name in KEYS:
            k = r[r.key == name].set_index("model")["auc"]
            if {"Full + BTX", "Full (12 shipped)"} <= set(k.index):
                gain, top = k["Full + BTX"] - k["Full (12 shipped)"], k["Full + BTX"]
                verdict[name] = bool(gain >= 0.05 and top >= 0.70)
        if "Rai IITD (held-out weeks)" not in verdict:
            out[kind] = None                     # nothing could be trained: untestable, not negative
            continue
        others = [verdict.get("Wang IITD", False), verdict.get("ASAP IITD", False)]
        out[kind] = verdict["Rai IITD (held-out weeks)"] and any(others)
    return out


# ------------------------------------------------------------------ report
def report(aud, res):
    L = ["# Benzene/toluene as a burning signal (protocol frozen 2026-12-14, see btx.py)", "",
         "## 1. Availability audit", "",
         "| Site | Station | Winter | Hours | B and T present | Benzene median | Toluene median | Duplicate | Eligible |",
         "|---|---|---|---|---|---|---|---|---|"]
    for _, a in aud.iterrows():
        L.append(f"| {a.site} | {a.station} | {a.winter} | {a.hours} | {a.both_present:.0%} | "
                 f"{a.benzene_median:.2f} | {a.toluene_median:.2f} | {'yes' if a.duplicate else 'no'} | "
                 f"{'yes' if a.eligible else 'no'} |")
    L += ["", "Wang MRIU: no eligible BTX station, so not testable (see protocol).", "",
          "## 2. Results (identical hours for every model within a key and target)", ""]
    for (kind, up), r in res.groupby(["label", res.up.fillna(0)], sort=False):
        L += [f"### {kind}" + (f", UP = {up}x" if up else ""), ""]
        extra = r.dropna(subset=["ties"]) if "ties" in r else r.iloc[0:0]
        if len(extra):
            for name, e in extra.groupby("key"):
                e = e.iloc[0]
                L.append(f"- {name}: {int(e.ties)} tied hours dropped; burning > 50% of the solution total "
                         f"on {e.majority_share:.0%} of hours.")
            L.append("")
        L += ["| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |",
              "|---|---|---|---|---|---|---|"]
        for _, x in r.iterrows():
            if x.model == "(untestable)":
                L.append(f"| {x.key} | untestable: Rai training rows have {int(x.rai_pos)} positive hours; "
                         f"this key {int(x.pos)} of {int(x.hours)} | | | | | |")
                continue
            x = x.copy()
            x["right"], x["calls"] = int(x["right"]), int(x["calls"])
            x["ci"] = tuple(max(0.0, c) for c in x["ci"])
            L.append(f"| {x.key} | {x.model} | {int(x.hours)} ({int(x.pos)}, {int(x.pos_eps)}) | {x.auc:.2f} | "
                     f"{G.fmt_calls(x)} | {x.call_rate:.0%} | {G.fmt_ci(x.ci)} |")
        L.append("")
    d = decide(res)
    L += ["## 3. Pre-specified decision", ""]
    for kind, ok in d.items():
        word = "UNTESTABLE (no positive Rai training hours)" if ok is None else ("ADDS" if ok else "does not add")
        L.append(f"- {kind}: BTX {word} burning signal by the frozen rule.")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    aud = audit()
    res = run()
    path = os.path.join(os.path.dirname(__file__), "BTX_REPORT.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(report(aud, res))
    print(open(path, encoding="utf-8").read())
