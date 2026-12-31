"""Read Delhi's own daily share off the DSS paper's Figure 7, panels (a) and (c).

The figure (Govardhan et al. 2024, GMD 17, 2617, CC BY 4.0) stacks each day's
PM2.5 by source, from day-1 forecasts. The line above band 2 is transport plus
other Delhi sectors: Delhi's own share. No daily table was published.

The line is traced in every pixel column, then one value per day is fitted so
that straight segments between days reproduce it. The fit error is the check on
the dates: a wrong number of days, or a shifted grid, fits several times worse.

Run: python -m attribution.validation.dss_figure path/to/gmd-17-2617-2024-f07-web.png
"""
from __future__ import annotations

import csv
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent / "reference" / "dss_delhi_share.csv"
URL = "https://gmd.copernicus.org/articles/17/2617/2024/gmd-17-2617-2024-f07-web.png"
RED, BLUE = (196, 64, 41), (0, 114, 189)
# first day, last day, x of each, y of 0% and of 100%, seasonal mean printed in the paper
PANELS = {
    "post_monsoon_2021": (date(2021, 10, 2), date(2021, 11, 30), 200.0, 985.0, 646.0, 86.5, 34.4),
    "winter_2021_22": (date(2021, 12, 1), date(2022, 2, 26), 204.0, 987.0, 1408.0, 849.0, 33.4),
}


def trace(rgb: np.ndarray, spec) -> tuple[np.ndarray, np.ndarray]:
    """Middle of the black line between the red and blue bands, column by column."""
    _, _, xa, xb, y0, y100, _ = spec
    xs, ys, first = [], [], int(y100) + 3
    for x in range(int(xa) + 3, int(xb) - 2):
        col = rgb[first:int(y0) - 2, x].astype(int)
        red = np.flatnonzero(np.abs(col - np.array(RED)).sum(axis=1) < 60)
        blue = np.flatnonzero(np.abs(col - np.array(BLUE)).sum(axis=1) < 60)
        blue = blue[blue < red[0]] if len(red) else blue[:0]
        if len(blue) and red[0] - blue[-1] <= 12:        # a printed label hides a few columns
            xs.append(x)
            ys.append(100 * (y0 - ((red[0] + blue[-1]) / 2 + first)) / (y0 - y100))
    return np.array(xs, float), np.array(ys)


def daily(xs: np.ndarray, ys: np.ndarray, xa: float, xb: float, n: int, shift: float = 0.0):
    """One value per day (n + 1 of them) and the fit error in percentage points."""
    t = np.clip((xs - xa) / (xb - xa) * n + shift, 0, n)
    i = np.minimum(t.astype(int), n - 1)
    a = np.zeros((len(t), n + 1))
    a[np.arange(len(t)), i] = 1 - (t - i)
    a[np.arange(len(t)), i + 1] = t - i
    v = np.linalg.lstsq(a, ys, rcond=None)[0]
    return v, float(np.sqrt(np.mean((a @ v - ys) ** 2)))


def main(path: str) -> None:
    from PIL import Image

    rgb = np.asarray(Image.open(path).convert("RGB"))
    rows = []
    for panel, spec in PANELS.items():
        first, last, xa, xb, *_, printed = spec
        xs, ys = trace(rgb, spec)
        n = (last - first).days
        v, err = daily(xs, ys, xa, xb, n)
        others = [daily(xs, ys, xa, xb, m, s)[1] for m in (n - 1, n, n + 1) for s in (-.25, 0, .25)
                  if (m, s) != (n, 0)]
        print(f"{panel}: {n + 1} days, mean {v.mean():.1f} (paper prints {printed}), "
              f"fit error {err:.2f}, best wrong grid {min(others):.2f}")
        rows += [((first + timedelta(days=i)).isoformat(), f"{x:.1f}", "forecast_day1",
                  "read from Figure 7", URL) for i, x in enumerate(v)]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "delhi_share_pct", "kind", "note", "source"])
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1])
