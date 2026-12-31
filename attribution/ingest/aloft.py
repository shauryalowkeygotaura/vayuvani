"""
Hourly wind about 750 m up (925 hPa) on a coarse grid over north-west India.

Farm smoke travels in this layer, not at the 10 m height the station wind uses:
Delhi's surface air is often nearly still while the layer above keeps moving.
Open-Meteo, free, no key. The recent feed and the archive return the same fields.
"""

from datetime import datetime, timezone

import numpy as np

from .. import http

LIVE = "https://api.open-meteo.com/v1/forecast"
PAST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
LATS = tuple(np.arange(26.0, 34.0, 1.5))
LONS = tuple(np.arange(71.0, 82.0, 1.5))
FIELDS = "wind_speed_925hPa,wind_direction_925hPa"
MIN_COVER = 0.9


def parse(payload, fields: str = FIELDS) -> dict:
    """-> {"hours": datetime64 array, "u": (hour, lat, lon) m/s eastward, "v": northward}."""
    n = len(LATS) * len(LONS)
    if not isinstance(payload, list) or len(payload) != n:
        raise http.BadResponse(f"Open-Meteo aloft: expected {n} grid points")
    hours, cols = None, []
    for item in payload:
        h = item.get("hourly") if isinstance(item, dict) else None
        if not isinstance(h, dict) or not all(k in h for k in ("time", *fields.split(","))):
            raise http.BadResponse("Open-Meteo aloft: missing hourly fields")
        t = np.array([datetime.fromisoformat(x) for x in h["time"]], dtype="datetime64[h]")
        if hours is not None and not np.array_equal(hours, t):
            raise http.BadResponse("Open-Meteo aloft: grid points disagree on hours")
        hours = t
        spd, frm = (np.array(h[k], dtype=float) for k in fields.split(","))
        rad = np.radians(frm)
        cols.append((-spd * np.sin(rad), -spd * np.cos(rad)))
    u = np.stack([c[0] for c in cols], 1).reshape(-1, len(LATS), len(LONS))
    v = np.stack([c[1] for c in cols], 1).reshape(-1, len(LATS), len(LONS))
    ok = np.isfinite(u).all((1, 2)) & np.isfinite(v).all((1, 2))
    if ok.mean() < MIN_COVER:
        raise http.BadResponse(f"Open-Meteo aloft: only {ok.mean():.0%} of hours have wind")
    return {"hours": hours[ok], "u": u[ok], "v": v[ok]}


def _params() -> dict:
    grid = [(a, o) for a in LATS for o in LONS]
    return {"latitude": ",".join(f"{a:.2f}" for a, _ in grid),
            "longitude": ",".join(f"{o:.2f}" for _, o in grid),
            "hourly": FIELDS, "wind_speed_unit": "ms", "timezone": "UTC"}


def fetch(past_days: int = 5) -> dict:
    w = parse(http.get_json(LIVE, params={**_params(), "past_days": max(4, min(past_days, 60)),
                                          "forecast_days": 1}, timeout=60))
    keep = w["hours"] <= np.datetime64(datetime.now(timezone.utc).replace(tzinfo=None), "h")
    return {k: x[keep] for k, x in w.items()}


def fetch_past(start: str, end: str) -> dict:
    return parse(http.get_json(PAST, params={**_params(), "start_date": start, "end_date": end}, timeout=120))
