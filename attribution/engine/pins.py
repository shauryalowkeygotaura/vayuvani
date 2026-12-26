"""Exact fire pins from one Sentinel-2 image (20 m pixels). Rules: validation/SITE_RULES.md, part D.

Flame glows more at 2.2 um (band 12) than at 1.6 um (band 11). Soil, roofs and crops do the reverse.
Only fires burning at the overpass, about 11 am, can be seen.
"""

import numpy as np
from scipy import ndimage

EXCESS, RATIO = 1000, 1.3        # a candidate
FIRE_EXCESS, FIRE_NIR = 2000, 2.0   # a fire: weaker ones were roof edges and painted metal roofs
BLOCK = 50                       # 1 km
CLOUD = (3, 8, 9, 10)            # scene classes: shadow and cloud
MAX_CLOUD, HAZE = 0.3, 3000      # skip a 1 km block that is this cloudy, or this bright in band 12
MAX_PIXELS = 400                 # larger than 16 ha is haze or a sensor fault, not one fire
CHANGE = 2.2                     # times its usual brightness; a sunlit factory roof stays near 1


def is_hot(p: dict) -> bool:
    return p["excess"] >= FIRE_EXCESS and p["b12"] >= FIRE_NIR * p["nir"]


def is_fire(p: dict) -> bool:
    """Hot now, on ground that was not. `was` and `was_gap` come from ingest/sentinel.py `usual`."""
    return is_hot(p) and p.get("was") is not None and p["b12"] >= CHANGE * p["was"] and p["was_gap"] <= 0


def _blocks(a, fn):
    h, w = (s // BLOCK * BLOCK for s in a.shape)
    b = fn(a[:h, :w].reshape(h // BLOCK, BLOCK, w // BLOCK, BLOCK).swapaxes(1, 2).reshape(h // BLOCK, w // BLOCK, -1))
    full = np.repeat(np.repeat(b, BLOCK, 0), BLOCK, 1)
    return np.pad(full, ((0, a.shape[0] - h), (0, a.shape[1] - w)), mode="edge")


def clear(b12, scl) -> np.ndarray:
    """Pixels where a fire could have been seen."""
    cloudy = _blocks(np.isin(scl, CLOUD).astype("float32"), lambda x: x.mean(-1)) > MAX_CLOUD
    bright = _blocks(b12, lambda x: np.median(x, -1)) > HAZE
    return (b12 > 0) & ~cloudy & ~bright


def find(b12, b11, scl) -> list:
    """[{row, col, pixels, excess}] with row and col as fractional pixel centres."""
    d = b12.astype("int32") - b11.astype("int32")
    hot = (d >= EXCESS) & (b12 >= RATIO * b11) & (b11 > 0)
    if not hot.any():
        return []
    hot &= clear(b12, scl)
    lab, n = ndimage.label(hot, structure=np.ones((3, 3)))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        w = np.where(m, d[sl], 0).astype(float)
        if m.sum() > MAX_PIXELS:
            continue
        r, c = np.indices(m.shape)
        out.append({"row": float((r * w).sum() / w.sum() + sl[0].start), "col": float((c * w).sum() / w.sum() + sl[1].start),
                    "pixels": int(m.sum()), "excess": int(w.max()),
                    "peak": tuple(int(x) + s.start for x, s in zip(np.unravel_index(w.argmax(), w.shape), sl))})
    return out
