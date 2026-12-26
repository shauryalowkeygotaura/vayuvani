"""
Score the exact fire pins. Rules: SITE_RULES.md, part D.

    python -m attribution.ingest.sentinel .kaun_state/t24.json 2024-10-01 2024-11-30
    python -m attribution.ingest.sentinel .kaun_state/t26.json 2026-04-01 2026-05-31
    doppler run -- python -m attribution.validation.pins_eval viirs|burned|look|spread
"""

import os
import pickle
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import numpy as np

from ..engine import places
from ..ingest import sentinel
from ..engine.pins import is_fire
from .site_data import DIR, NCR_BOX

SEASONS = {".kaun_state/t24.json": ("2024-10-01", "2024-11-30"), ".kaun_state/t26.json": ("2026-04-01", "2026-05-31")}
SAMPLE, SEED = 200, 7


def load():
    states = [sentinel.load(p) for p in SEASONS]
    return sentinel.merge([p for s in states for p in s["pins"] if is_fire(p)]), {"done": {k: v for s in states for k, v in s["done"].items()}}


def _fires():
    """NCR fires for 2024 are on disk; spring 2026 comes from the near-real-time archive."""
    from ..ingest import firms
    with open(DIR / "fires.pkl", "rb") as f:
        rows = pickle.load(f)["ncr"]
    a, b = (datetime.fromisoformat(x) for x in SEASONS[".kaun_state/t26.json"])
    jobs = [((a + timedelta(days=d)).date().isoformat(), s) for d in range(0, (b - a).days + 1, 5)
            for s in ("VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT")]
    with ThreadPoolExecutor(4) as ex:
        return rows + [f for r in ex.map(lambda j: firms.fetch(5, j[0], (j[1],), NCR_BOX, None, True), jobs) for f in r]


def viirs():
    pins, state = load()
    fires = _fires()
    day = {}
    for f in fires:
        day.setdefault((f["acq_time"] + places.IST).strftime("%Y-%m-%d"), []).append((f["latitude"], f["longitude"]))

    def hit(la, lo, d):
        near = day.get(d)
        return bool(near) and float(np.hypot(*(places._xy(*zip(*near)) - places._xy([la], [lo])).T).min()) <= 0.5
    ok = [hit(p["lat"], p["lon"], p["time"][:10]) for p in pins]
    moved = [hit(*places.move(p["lat"], p["lon"], 3, b), p["time"][:10]) for p in pins for b in range(0, 360, 45)]
    print(f"images {len(state['done'])}, pins {len(pins)}, on {len({p['time'][:10] for p in pins})} days")
    print(f"same-day VIIRS within 500 m: pins {sum(ok)} ({np.mean(ok):.1%}), moved 3 km {np.mean(moved):.2%}, lift {np.mean(ok) / max(np.mean(moved), 1e-9):.1f}x")
    for lo, hi in ((2000, 5000), (5000, 99999)):
        k = [i for i, p in enumerate(pins) if lo <= p["excess"] < hi]
        m = [moved[i * 8 + j] for i in k for j in range(8)]
        if k:
            print(f"  excess {lo}-{hi}: {len(k)} pins, {np.mean([ok[i] for i in k]):.1%} against {np.mean(m):.1%}")


def _chip(url, lat, lon, half, res=20):
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import from_bounds
    with rasterio.Env(**sentinel.GDAL), rasterio.open(url) as s:
        (x,), (y,) = transform("EPSG:4326", s.crs, [lon], [lat])
        w = from_bounds(x - half, y - half, x + half, y + half, s.transform)
        n = int(2 * half / res)
        return s.read(1, window=w, out_shape=(n, n), boundless=True, fill_value=0).astype(float)


def _burned(lat, lon, before, after):
    """True or False for a clear spot; None when it cannot be judged."""
    n = 11
    r, c = np.indices((2 * n, 2 * n))
    far = np.hypot(r - n + .5, c - n + .5) * 20
    pin, ring = far <= 15, (far >= 100) & (far <= 200)

    def clean(scenes):
        for s in scenes:
            scl = _chip(s["scl"], lat, lon, 220)
            if not np.isin(scl[pin | ring], (0, 1, 3, 8, 9, 10)).any():
                return s
    b, a = clean(before), clean(after)
    if not (a and b):
        return None
    nir0, nir1 = (_chip(u, lat, lon, 220) for u in (b["nir08"], a["nir08"]))
    return bool(np.median(nir1[pin]) / np.median(nir0[pin]) < np.median(nir1[ring]) / np.median(nir0[ring]))


def burned():
    pins, _ = load()
    rng = random.Random(SEED)
    rng.shuffle(pins)
    shift = lambda d, n: (datetime.fromisoformat(d) + timedelta(days=n)).date().isoformat()
    every = [s for a, b in SEASONS.values() for s in sentinel.scenes(shift(a, -15), shift(b, 15))]

    def judge(p):
        t = datetime.fromisoformat(p["time"])
        near = [s for s in every if s["time"][:10] != p["time"][:10]
                and abs(datetime.fromisoformat(s["time"]) - t) <= timedelta(days=15)]
        before = [s for s in reversed(near) if s["time"] < p["time"]]
        after = [s for s in near if s["time"] > p["time"]]
        try:
            return [_burned(la, lo_, before, after) for la, lo_ in ((p["lat"], p["lon"]), places.move(p["lat"], p["lon"], 3, p["turn"]))]
        except Exception:
            return [None, None]
    sample = [{**p, "turn": rng.randrange(8) * 45} for p in pins[:SAMPLE]]
    with ThreadPoolExecutor(24) as ex:
        got = list(ex.map(judge, sample))
    for name, k in (("pins", 0), ("moved", 1)):
        v = [g[k] for g in got if g[k] is not None]
        print(f"{name}: judged {len(v)} of {len(got)}, darker afterwards {sum(v)} ({np.mean(v) if v else 0:.0%})")


def look():
    """60 unlabelled pictures and a key: judge the pictures before opening the key."""
    import json
    from PIL import Image, ImageDraw
    pins, _ = load()
    rng = random.Random(SEED + 1)
    pick = rng.sample(pins, 60)
    every = [s for a, b in SEASONS.values() for s in sentinel.scenes(a, b)]
    cards = [(p, True, (p["lat"], p["lon"])) for p in pick[:40]]
    cards += [(p, False, places.move(p["lat"], p["lon"], 3, rng.randrange(8) * 45)) for p in pick[40:]]
    rng.shuffle(cards)

    def draw(card):
        p, _, at = card
        for s in (s for s in every if s["time"] == p["time"]):
            for _ in range(3):
                try:
                    x = [_chip(s[k], *at, 300) for k in ("swir22", "swir16", "nir08")]
                    break
                except Exception:
                    x = None
            if x and x[0][15, 15] > 0:
                a = np.stack([np.clip(v / 6000 * 255, 0, 255) for v in x], -1).astype("uint8")
                return np.array(Image.fromarray(a).resize((150, 150), 0))
        return None
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(draw, cards))
    sheet = Image.new("RGB", (1550, 960))
    for i, a in enumerate(got):
        x, y = i % 10 * 155, i // 10 * 160
        if a is not None:
            sheet.paste(Image.fromarray(a), (x, y))
        ImageDraw.Draw(sheet).text((x + 3, y + 3), str(i), fill="white")
    sheet.save(".kaun_state/blind.png")
    with open(".kaun_state/blind_key.json", "w") as f:
        json.dump([bool(c[1]) if a is not None else None for c, a in zip(cards, got)], f)
    print("drawn", sum(a is not None for a in got))


def spread():
    pins, _ = load()
    left, far, sites = list(pins), [], 0
    while left:
        p = left[0]
        near = [q for q in left if np.hypot(*(places._xy([q["lat"]], [q["lon"]]) - places._xy([p["lat"]], [p["lon"]]))[0]) <= 0.1]
        left = [q for q in left if q not in near]
        if len({q["time"][:10] for q in near}) >= 3:
            xy = places._xy([q["lat"] for q in near], [q["lon"] for q in near])
            far += list(np.hypot(*(xy - np.median(xy, 0)).T) * 1000)
            sites += 1
    if far:
        print(f"{sites} spots seen on 3+ days: median {np.median(far):.0f} m from own centre, 90% within {np.percentile(far, 90):.0f} m")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf8")
    {"viirs": viirs, "burned": burned, "look": look, "spread": spread}[sys.argv[1]]()
