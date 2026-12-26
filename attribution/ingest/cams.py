"""
Modelled hourly PM2.5 per station from the Open-Meteo air-quality API (CAMS
global model, free, no key): the recent past plus the next three days.

This is a ~40 km model, not a measurement. It is used for two things only, both
labelled as modelled wherever they are shown: the forecast, and a stand-in for
"now" when the station feed is down. It never reaches the attribution engine.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from .. import http

logger = logging.getLogger(__name__)

BASE = "https://air-quality-api.open-meteo.com/v1/air-quality"
BATCH = 50


def parse(payload, stations: list[dict]) -> list[dict]:
    items = payload if isinstance(payload, list) else [payload]
    if len(items) != len(stations):
        raise http.BadResponse(f"Open-Meteo AQ: {len(items)} results for {len(stations)} stations")
    rows = []
    for st, item in zip(stations, items):
        hourly = item.get("hourly") if isinstance(item, dict) else None
        if not isinstance(hourly, dict) or "time" not in hourly:
            raise http.BadResponse("Open-Meteo AQ: missing hourly.time")
        for t, v in zip(hourly["time"], hourly.get("pm2_5") or []):
            if v is None or v < 0:
                continue
            rows.append({"station_id": st["id"], "model": float(v),
                         "hour": datetime.fromisoformat(t).replace(tzinfo=timezone.utc)})
    return rows


def fetch(stations: list[dict], past_days: int = 10, forecast_days: int = 4,
          start: Optional[str] = None, end: Optional[str] = None) -> list[dict]:
    """start/end (YYYY-MM-DD) switch to the historical series, used only for scoring."""
    span = ({"start_date": start, "end_date": end} if start
            else {"past_days": past_days, "forecast_days": forecast_days})
    rows: list[dict] = []
    for i in range(0, len(stations), BATCH):
        part = stations[i:i + BATCH]
        rows += parse(http.get_json(BASE, params={
            "latitude": ",".join(f"{s['latitude']:.4f}" for s in part),
            "longitude": ",".join(f"{s['longitude']:.4f}" for s in part),
            "hourly": "pm2_5", "timezone": "GMT", **span}, timeout=45), part)
    logger.info(f"Open-Meteo AQ: {len(rows)} modelled station-hours")
    return rows
