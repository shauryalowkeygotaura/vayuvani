"""
Should ASAP-Delhi's "Winter Chloride emissions" factor count as burning?

    python -m attribution.validation.chloride

Rules, fixed before any score was looked at:
- The Rai-only model (rai2020-logit-v1, frozen in reference/) is scored, not the live pooled-v2:
  pooled-v2 was trained on several keys, so ASAP would not be unseen. Scored with more_keys.score:
  same hours, same cutoffs (elevated >= 1.5x median, not <= 1.0x), same 0.95 confidence.
- Definitions of "burning" compared: biomass (the published result), chloride alone,
  biomass + chloride (summed in ug/m3).
- Control: secondary species. It is not a primary burning factor, so if the burning score
  matches it as well as it matches chloride, the model may only be following total PM2.5.
- A change in precision counts only next to the base rate (share of clear hours elevated)
  and a day-block bootstrap interval. The published headline stays "biomass" either way,
  because the scoring rule cannot be picked after seeing which one scores best.
"""

import json
import os

import numpy as np
import pandas as pd

from ..engine import answer_key
from . import delhi_rai as R
from . import more_keys as M

COLS = {"biomass": "Biomass burning", "chloride": "Winter Chloride emissions", "secondary": "Seconday species"}
MODEL = os.path.join(M.HERE, "reference", "rai_only_model_v1.json")
ORDER = ("biomass", "chloride", "biomass + chloride", "secondary (control)")


def definitions(f: pd.DataFrame) -> dict:
    return {"biomass": f["biomass"], "chloride": f["chloride"],
            "biomass + chloride": f["biomass"] + f["chloride"],  # NaN if either is missing
            "secondary (control)": f["secondary"]}


def factors() -> pd.DataFrame:
    raw = pd.read_excel(M._file("asap"), sheet_name="High-res PMF", header=None)
    b = raw.iloc[2:].copy()
    b.columns = [str(h).strip() for h in raw.iloc[1]]
    b = b.loc[b["Sampling site"].astype(str).str.upper() == "IITD"]
    f = M._hourly(b["Date and Time"], b[list(COLS.values())])
    return f.rename(columns={v: k for k, v in COLS.items()})


def boot(net, ex, model, n=300, seed=0):
    """95% interval for precision, resampling whole IST days (hours in a day are not independent)."""
    j = net.join(ex.rename("e"), how="inner")
    p = np.array([answer_key.predict(r, model)["biomass_burning"] for _, r in j[list(answer_key.FEATURES)].iterrows()])
    e = j["e"].to_numpy()
    called = (p >= answer_key.THRESHOLD) & ((e >= R.UP) | (e <= R.DOWN))
    days = (j.index + pd.Timedelta(hours=5, minutes=30)).date
    g = pd.DataFrame({"d": days, "n": called, "ok": called & (e >= R.UP)}).groupby("d").sum()
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        s = g.iloc[rng.integers(0, len(g), len(g))].sum()
        if s.n:
            out.append(s.ok / s.n)
    return np.percentile(out, [2.5, 97.5]), int((g.n > 0).sum())


def main():
    with open(MODEL, encoding="utf-8") as fh:
        model = json.load(fh)
    assert model["version"] == "rai2020-logit-v1"
    near = {k: R.STATIONS[k] for k in R.NEAREST}
    net = R.network_features(R.fetch_obs(os.path.join(R.CACHE, "cpcb_winters.csv"), near))
    f = factors()
    defs = definitions(f)
    L = ["# Is the ASAP-Delhi chloride factor burning?", "",
         "Rai-only model (never saw ASAP-Delhi), IIT Delhi, Jan-Feb 2018. Rules and control are in `chloride.py`.", "",
         "| Counted as burning | Clear hours | Base rate | Called elevated | Right | Precision (95% by day) | Days with calls | Called not (right) | Spearman |",
         "|---|---|---|---|---|---|---|---|---|"]
    for name in ORDER:
        ex = M.excess(defs[name].to_frame("biomass_burning"))
        v = M.score(net, ex, model)["biomass_burning"]
        (lo, hi), nd = boot(net, ex["biomass_burning"], model)
        L.append(f"| {name} | {v['clear_hours']} | {v['elevated_hours'] / v['clear_hours']:.0%} | {v['called_elevated']} | "
                 f"{v['right']} | {v['precision_elevated']:.0%} ({lo:.0%} to {hi:.0%}) | {nd} | "
                 f"{v['called_not']} ({v['precision_not'] or 0:.0%}) | {v['spearman_p_vs_measured']} |")
    j = net.join(M.excess(f), how="inner")
    p = pd.Series([answer_key.predict(r, model)["biomass_burning"] for _, r in j[list(answer_key.FEATURES)].iterrows()], j.index)
    wrong = j[(p >= answer_key.THRESHOLD) & (j.biomass <= R.DOWN)]
    c = f[["biomass", "chloride", "secondary"]].corr(method="spearman")
    L += ["", f"Of the {len(wrong)} confident calls that were wrong on biomass, chloride was elevated in "
          f"{int((wrong.chloride >= R.UP).sum())} and at or below its median in {int((wrong.chloride <= R.DOWN).sum())}.", "",
          f"Rank correlation between factors: biomass-chloride {c.loc['biomass', 'chloride']:.2f}, "
          f"biomass-secondary {c.loc['biomass', 'secondary']:.2f}, chloride-secondary {c.loc['chloride', 'secondary']:.2f}.", ""]
    text = "\n".join(L)
    with open(os.path.join(M.HERE, "CHLORIDE_REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
