"""
How much farm smoke is arriving over Delhi, from fires and wind 750 m up.

Every hour of arriving air is traced back 72 h through the 925 hPa wind. Each
satellite fire it passes near adds PM2.5: fire power -> straw burned -> particles,
spread sideways with distance, mixed through 1 km, fading over 48 h. All constants
are textbook values set before scoring (attribution/validation/SITE_RULES.md);
none was fitted. One height and one path per hour is still a simple model: it
says smoke could have come this way and roughly how much, not that it did.
"""

import numpy as np

from ..config import DELHI_LAT, DELHI_LON
from ..ingest.aloft import LATS, LONS

BACK_HOURS = 72
MIN_DIST_KM = 60.0               # nearer fires are local burning, not transport
EMIT_BEFORE_H, EMIT_AFTER_H = 2, 10
GFAS_CORRECTION = 3.4            # published correction, Kaiser et al. 2012, doi:10.5194/bg-9-527-2012
GRAMS_PER_MJ = 0.368 * 8.3 * GFAS_CORRECTION   # kg straw per MJ x g PM2.5 per kg straw
SIGMA0_KM, SIGMA_PER_KM = 15.0, 0.15
MIX_M = 1000.0
LIFETIME_H = 48.0
SMOKE_DAY_UGM3 = 10.0            # yes/no line, scored in SMOKE_REPORT.md but not good enough to publish
USUAL_DAYS, MIN_USUAL_DAYS = 30, 14
TRACE_UGM3 = 1.0
SATELLITES = ("VIIRS_SNPP", "VIIRS_NOAA20")
KM_LAT = 111.2
KM_LON = KM_LAT * np.cos(np.radians(DELHI_LAT))


def _wind_at(w: dict, ti: np.ndarray, x: np.ndarray, y: np.ndarray):
    """Bilinear wind at km offsets from Delhi, held at the edge outside the grid."""
    fa = np.clip((DELHI_LAT + y / KM_LAT - LATS[0]) / (LATS[1] - LATS[0]), 0, len(LATS) - 1.001)
    fo = np.clip((DELHI_LON + x / KM_LON - LONS[0]) / (LONS[1] - LONS[0]), 0, len(LONS) - 1.001)
    a, o = fa.astype(int), fo.astype(int)
    da, do = fa - a, fo - o
    return [f[ti, a, o] * (1 - da) * (1 - do) + f[ti, a + 1, o] * da * (1 - do)
            + f[ti, a, o + 1] * (1 - da) * do + f[ti, a + 1, o + 1] * da * do for f in (w["u"], w["v"])]


def back_paths(w: dict):
    """-> arrival hours, x and y (arrival, step) in km from Delhi, travelled km."""
    hrs = w["hours"].astype("datetime64[h]").astype(int)
    index = {h: i for i, h in enumerate(hrs)}
    arrive = np.array([h for h in hrs if all(h - k in index for k in range(BACK_HOURS + 1))], dtype=int)
    n = arrive.size
    x, y, far = (np.zeros((n, BACK_HOURS + 1)) for _ in range(3))
    for k in range(1, BACK_HOURS + 1):
        ti = np.array([index[h] for h in arrive - k], dtype=int)
        if not n:
            break
        u, v = _wind_at(w, ti, x[:, k - 1], y[:, k - 1])
        x[:, k], y[:, k] = x[:, k - 1] - u * 3.6, y[:, k - 1] - v * 3.6
        far[:, k] = far[:, k - 1] + np.hypot(u, v) * 3.6
    return arrive, x, y, far


def fire_arrays(fires: list[dict]) -> dict:
    t = np.array([np.datetime64(f["acq_time"].replace(tzinfo=None), "h").astype(int) for f in fires], dtype=int)
    x = np.array([(f["longitude"] - DELHI_LON) * KM_LON for f in fires], dtype=float)
    y = np.array([(f["latitude"] - DELHI_LAT) * KM_LAT for f in fires], dtype=float)
    q = np.array([f.get("frp") or 0.0 for f in fires], dtype=float) * GRAMS_PER_MJ
    far = np.hypot(x, y) > MIN_DIST_KM
    return {"t": t[far], "x": x[far], "y": y[far], "q": q[far]}


def arriving(paths, fires: dict, rotate_deg: float = 0.0, shift_h: int = 0) -> np.ndarray:
    """ug/m3 of farm smoke per arrival hour. rotate/shift build placebos."""
    arrive, x, y, far = paths
    c, s = np.cos(np.radians(rotate_deg)), np.sin(np.radians(rotate_deg))
    px, py = x * c - y * s, x * s + y * c
    out = np.zeros(arrive.size)
    if not arrive.size or not fires["t"].size:
        return out
    order = np.argsort(fires["t"])
    ft, fx, fy, fq = (fires[k][order] for k in ("t", "x", "y", "q"))
    row = {h: i for i, h in enumerate(arrive)}
    for e in range(arrive[0] - BACK_HOURS, arrive[-1]):
        lo, hi = np.searchsorted(ft, [e + shift_h - EMIT_AFTER_H, e + shift_h + EMIT_BEFORE_H + 1])
        if lo == hi:
            continue
        ik = [(row[e + k], k) for k in range(1, BACK_HOURS + 1) if e + k in row]
        if not ik:
            continue
        i, k = np.array(ik).T
        sig = (SIGMA0_KM + SIGMA_PER_KM * far[i, k])[:, None]
        d2 = (px[i, k][:, None] - fx[lo:hi]) ** 2 + (py[i, k][:, None] - fy[lo:hi]) ** 2
        dens = np.exp(-d2 / (2 * sig ** 2)) / (2 * np.pi * (sig * 1000) ** 2)
        out[i] += (dens @ fq[lo:hi]) * 3600 * np.exp(-k / LIFETIME_H) / MIX_M * 1e6
    return out


def compared(w: dict, fires: list[dict]):
    """
    The last 24 h against the 30 days before: more | usual | less | little.
    Only the ranking passed its test, so no amount and no yes/no is returned.
    """
    paths = back_paths(w)
    est = arriving(paths, fire_arrays(fires))
    n = est.size // 24
    if n < MIN_USUAL_DAYS + 1:
        return None
    days = est[-24 * n:].reshape(n, 24).mean(1)
    last, before = days[-1], days[-1 - USUAL_DAYS:-1]
    if max(last, before.max()) < TRACE_UGM3:
        level = "little"
    else:
        rank = float((before < last).mean())
        level = "more" if rank >= 0.75 and last >= TRACE_UGM3 else "less" if rank <= 0.25 else "usual"
    until = np.datetime64(int(paths[0][-1]) + 1, "h").astype("datetime64[s]").item()
    return {"level": level, "days_compared": int(before.size), "to": until.isoformat() + "+00:00"}
