"""
Exact places: spots the satellite keeps seeing heat at, and whether the air at
nearby stations gets worse when the wind blows from a given spot.

Rules and what each result allows: attribution/validation/SITE_RULES.md.
"""

from datetime import timedelta

import numpy as np

from ..ingest.firms import bearing_deg, haversine_km

PLACE_KM = 0.5
MIN_DAYS = 5
LINK_KM = 10.0
HALF_ANGLE = 30.0
MIN_WIND_MS = 1.0
MIN_HOURS = 24
KM_LAT = 111.2
IST = timedelta(hours=5, minutes=30)


def _xy(lat, lon):
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    return np.c_[lon * KM_LAT * np.cos(np.radians(28.6)), lat * KM_LAT]


def group(fires: list[dict], min_days: int = MIN_DAYS) -> list[dict]:
    """Busiest spot first: everything within PLACE_KM of it is one place."""
    if not fires:
        return []
    xy = _xy([f["latitude"] for f in fires], [f["longitude"] for f in fires])
    near = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1)) <= PLACE_KM
    left, out = np.ones(len(fires), bool), []
    while left.any():
        counts = (near & left).sum(1) * left
        i = int(counts.argmax())
        idx = np.flatnonzero(near[i] & left)
        left[idx] = False
        rows = [fires[j] for j in idx]
        days = sorted({f["acq_time"].strftime("%Y-%m-%d") for f in rows})
        if len(days) >= min_days:
            out.append({"lat": round(float(np.mean([f["latitude"] for f in rows])), 5),
                        "lon": round(float(np.mean([f["longitude"] for f in rows])), 5),
                        "days": days,
                        "dates": sorted({(f["acq_time"] + IST).strftime("%Y-%m-%d") for f in rows}), "last": max(f["acq_time"] for f in rows).isoformat(), "detections": len(rows),
                        "night_days": len({f["acq_time"].date() for f in rows if f.get("daynight") == "N"}),
                        "max_frp_mw": round(max((f.get("frp") or 0.0) for f in rows), 1)})
    return sorted(out, key=lambda p: -len(p["days"]))


def move(lat: float, lon: float, km: float, bearing: float):
    b = np.radians(bearing)
    return (lat + km * np.cos(b) / KM_LAT, lon + km * np.sin(b) / (KM_LAT * np.cos(np.radians(lat))))


def from_place(place: tuple, station: dict, wind_dir, wind_speed) -> np.ndarray:
    """Hours when wind at the station blows from the place."""
    b = bearing_deg(station["latitude"], station["longitude"], *place)
    off = np.abs((np.asarray(wind_dir) - b + 180) % 360 - 180)
    return (off <= HALF_ANGLE) & (np.asarray(wind_speed) >= MIN_WIND_MS)


def rise(resid: np.ndarray, mask: np.ndarray, lo: int, hi: int):
    """
    Mean excess in masked hours minus the rest over hours [lo, hi), and a z-score
    against the same mask slid by every whole number of days.
    """
    n = len(mask) // 24 * 24
    r, ok = np.nan_to_num(resid[:n]), np.isfinite(resid[:n])
    keep = np.zeros(n, bool)
    keep[lo:hi] = True
    ok &= keep
    M = np.stack([np.roll(mask[:n], 24 * d) for d in range(n // 24)]) & ok
    a, tot = M.sum(1), ok.sum()
    if a[0] < MIN_HOURS or tot - a[0] < MIN_HOURS:
        return None
    s = M @ r
    with np.errstate(all="ignore"):
        d = s / a - (r[ok].sum() - s) / (tot - a)
    null = d[1:][(a[1:] >= MIN_HOURS) & np.isfinite(d[1:])]
    if null.size < 20 or null.std() == 0:
        return None
    return float(d[0]), float((d[0] - null.mean()) / null.std())


def nearby(place: tuple, stations: list[dict]) -> list[dict]:
    return [s for s in stations if 0.3 <= haversine_km(*place, s["latitude"], s["longitude"]) <= LINK_KM]
