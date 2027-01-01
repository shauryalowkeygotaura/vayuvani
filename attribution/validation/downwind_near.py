"""
EXPLORATORY, added after OUTPUT_TO_DELHI was scored: can ground monitors close to the Jharli stations see them?

    python -m attribution.validation.downwind_near ROOT      (ROOT as filled by downwind fetch)

The Charkhi Dadri monitor's exact place was not found, so the middle of the town (OpenStreetMap) is used.
"""

import json
import sys
import zipfile
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from . import downwind as d

# place, and how close to the site (km) the air must have passed
PLACES = {"Charkhi Dadri": ((28.592, 76.272), 5.0), "Bahadurgarh": ((28.6701, 76.9254), 15.0),
          "Rohtak": ((28.877, 76.621), 15.0)}


def main(root):
    z, parts = zipfile.ZipFile(root / "ground.zip"), []
    for c in pd.read_csv(z.open(z.namelist()[0]), chunksize=200_000):
        parts.append(c[c.City.isin(PLACES) & (c.Timestamp >= "2018-10-01")])
    ground = pd.concat(parts)
    ground.columns = [x.split(" (")[0] for x in ground.columns]
    ground["day"] = ground.Timestamp.str[:10]
    out = d.outputs()["Jharli"]
    for name, (place, km) in PLACES.items():
        d.NEAR_KM, days, tabs, parts = km, [], [], []
        for y in d.YEARS:
            a, b = d.span(y)
            ds = [str(a + timedelta(i)) for i in range((b - a).days + 1)]
            w = json.loads((root / f"weather_{y}.json").read_text())
            s, turn, *rest = (np.array([p[f] for p in w], float).T[:24 * (len(ds) + 1)] for f in d.FIELDS)
            s, turn = s * d.FASTER, np.radians(turn)
            wind = {"x": -s * np.sin(turn) * 3.6, "y": -s * np.cos(turn) * 3.6}
            parts.append(d.passes(wind, ds, [place], [d.SITE])[0])
            h = pd.DataFrame({"speed": s[:, 0], "u": wind["x"][:, 0] / 3.6, "v": wind["y"][:, 0] / 3.6,
                              "temp": rest[0][:, 0], "rh": rest[1][:, 0], "rain": rest[2][:, 0],
                              "mix": np.log(np.maximum(rest[3][:, 0], 20))})
            tabs.append(h.iloc[24:].groupby(np.repeat(ds, 24)).mean())
            days += ds
        tab, expo, g = pd.concat(tabs), np.concatenate(parts), d.relative(out, days)
        k = np.isfinite(g)
        kept = [x for x, t in zip(days, k) if t]
        for gas in d.GASES[:3]:
            y = ground[ground.City == name].groupby("day")[gas].mean().reindex(kept).to_numpy()[:, None]
            t = d.Test("city", y, expo[k], kept, tab[k])
            both, alone = t.columns(g[k]), [t.sweep(t.expo)]
            print(name, gas, "days", int(t.sweep.ok.sum()), "mean", round(float(np.nanmean(y)), 1),
                  "| output x exposure", np.round([t.slope(both), *t.interval(both)], 1),
                  "| exposure alone", np.round([t.slope(alone), *t.interval(alone)], 1), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
