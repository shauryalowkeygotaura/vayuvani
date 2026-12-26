"""
Download the fires and upper winds the two place studies need (resumable).

    doppler run -- python -m attribution.validation.site_data
"""

import logging
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from .. import config
from ..ingest import aloft, firms

DIR = Path(config.STATE_DIR if hasattr(config, "STATE_DIR") else ".kaun_state") / "sites"
SOURCES = ("VIIRS_SNPP_SP", "VIIRS_NOAA20_SP")
NCR_BOX = (76.7, 28.15, 77.7, 29.0)          # the station area
FARM_BOX = (71.5, 26.5, 81.0, 33.0)          # Punjab, Haryana, west UP, north Rajasthan
YEARS = (2021, 2022, 2024, 2025)
STEP = 5                                      # FIRMS archive: at most 5 days a call


def _windows(start: date, end: date):
    while start <= end:
        yield start, min(STEP, (end - start).days + 1)
        start += timedelta(days=STEP)


def _one(job):
    name, box, day, n, src = job
    path = DIR / "fires" / f"{name}_{src}_{day}.pkl"
    if not path.exists():
        rows = firms.fetch(n, day.isoformat(), (src,), box, None, strict=True)
        path.write_bytes(pickle.dumps(rows))
    return name, pickle.loads(path.read_bytes())


def year_of_air():
    """Station readings and wind for 1 Mar to 30 Nov 2026, for the place-and-air test."""
    import json
    import pandas as pd
    from ..ingest import archive, wind
    archive.WORKERS = 32
    from ..run import merge_wind
    st = json.loads(Path(".kaun_state/season/meta.json").read_text(encoding="utf-8"))["stations"]
    a, b = date(2026, 3, 1), date(2026, 11, 30)
    obs, own, stats = archive.fetch(st, a, b, cache=str(DIR / "files"))
    print(stats)
    if stats["failed"] > 0.02 * sum(stats.values()):
        raise SystemExit("too many failed downloads")
    pd.DataFrame(obs).to_pickle(DIR / "obs.pkl")
    pd.DataFrame(merge_wind(own, wind.fetch_archive(st, a.isoformat(), b.isoformat()))).to_pickle(DIR / "wind.pkl")


def main():
    logging.basicConfig(level=logging.WARNING)
    (DIR / "fires").mkdir(parents=True, exist_ok=True)
    jobs = [("ncr", NCR_BOX, d, n, s) for d, n in _windows(date(2021, 12, 1), date(2025, 11, 30)) for s in SOURCES]
    jobs += [("farm", FARM_BOX, d, n, s) for y in YEARS
             for d, n in _windows(date(y, 9, 25), date(y, 11, 30)) for s in SOURCES]
    out = {"ncr": [], "farm": []}
    with ThreadPoolExecutor(6) as ex:
        for name, rows in ex.map(_one, jobs):
            out[name].extend(rows)
    (DIR / "fires.pkl").write_bytes(pickle.dumps(out))
    print({k: len(v) for k, v in out.items()})
    for y in YEARS:
        p = DIR / f"aloft_{y}.pkl"
        if not p.exists():
            p.write_bytes(pickle.dumps(aloft.fetch_past(f"{y}-09-25", f"{y}-12-01")))
        w = pickle.loads(p.read_bytes())
        print(y, w["u"].shape, w["hours"][0], w["hours"][-1])


if __name__ == "__main__":
    year_of_air() if "air" in sys.argv else main()
