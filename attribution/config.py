"""
Shared constants for "Kaun?", the Delhi pollution attribution engine.

Everything tunable lives here so the engine stays deterministic and auditable:
a reviewer can read one file and see every threshold the attributions depend on.
"""

import math
import os

from . import regions

# Region (KAUN_REGION, default delhi-ncr). The names keep "DELHI" because the
# rest of the code grew up there; they now mean "the current region's centre".
REGION = regions.current()
DELHI_LAT = REGION["lat"]
DELHI_LON = REGION["lon"]
FIRE_RADIUS_KM = 300.0
# ~300 km box: 1 deg lat = 111 km, 1 deg lon = 111 km * cos(lat).
_KM_PER_DEG_LON = 111.0 * math.cos(math.radians(DELHI_LAT))
FIRMS_BBOX = (
    round(DELHI_LON - FIRE_RADIUS_KM / _KM_PER_DEG_LON, 2),   # west
    round(DELHI_LAT - FIRE_RADIUS_KM / 111.0, 2),             # south
    round(DELHI_LON + FIRE_RADIUS_KM / _KM_PER_DEG_LON, 2),   # east
    round(DELHI_LAT + FIRE_RADIUS_KM / 111.0, 2),             # north
)
# Wider than FIRE_RADIUS_KM: west Punjab, where most straw burns, is 300 to 450 km out (engine/smoke.py).
FARM_BBOX = (71.5, 25.9, 81.0, 33.0)
FIRMS_SOURCES = ("VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT", "MODIS_NRT")
FIRMS_DAY_RANGE = 2

# Pollutant columns tracked hourly. Units: ug/m3, except CO in mg/m3
# (same convention as pipeline/aqi_calc.py and the aqi_readings table).
POLLUTANTS = ("pm25", "pm10", "no2", "so2", "co", "o3")
# Extra station variables used as source evidence (not in the NAQI):
#   no: ug/m3; fresh exhaust is NO-rich (NO fraction of NO+NO2).
#   (OpenAQ's CPCB "nox" sensors are mislabelled: tagged ppb, values ~1000x
#   too small and inconsistent with NO + NO2, checked 2026-11-01. Not used.)
#   rh: %, temp: deg C; humid, cool air grows secondary fine particles.
EXTRA_VARS = ("no", "rh", "temp")
DELTA_VARS = POLLUTANTS + ("no",)

# Ingest window: a normal hourly run fetches since the checkpoint, capped so a
# long outage cannot turn one run into thousands of calls.
MAX_BACKFILL_HOURS = 72
DEFAULT_LOOKBACK_HOURS = 6

# Spike detector.
BASELINE_DAYS = 7          # same-hour median over this many prior days
MIN_BASELINE_SAMPLES = 4   # fewer same-hour samples -> fall back to a 24 h median
SPIKE_K = 3.0              # threshold = median + K * 1.4826 * MAD
SPIKE_MIN_ABS = 25.0       # and at least this many ug/m3 above baseline
MAD_FLOOR = 5.0            # MAD floor so a flat baseline does not flag noise

# Factor analysis.
NMF_WINDOW_DAYS = 30
NMF_COMPONENTS = 4
NMF_MIN_ROWS = 72

# Regional vs local.
REGIONAL_PERCENTILE = 10   # city-wide background = this percentile across stations
MIN_STATIONS_FOR_REGIONAL = 5
UPWIND_HALF_ANGLE_DEG = 30.0

# Paths. The default region keeps the original paths (the public feed URLs are
# already linked from the command center); other regions get a suffix.
_SUFFIX = "" if REGION["id"] == regions.DEFAULT else f"-{REGION['id']}"
STATE_DIR = os.getenv("KAUN_STATE_DIR", f".kaun_state{_SUFFIX}")
PUBLIC_DIR = os.getenv("KAUN_PUBLIC_DIR", "public")
# Feed subdirectory under public/: "data" for Delhi, "data/<region>" elsewhere.
DATA_SUBDIR = "data" if REGION["id"] == regions.DEFAULT else os.path.join("data", REGION["id"])
REPO_SLUG = os.getenv("GITHUB_REPOSITORY", "shauryalowkeygotaura/vayuvani")
