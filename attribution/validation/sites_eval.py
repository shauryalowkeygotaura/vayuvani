"""
Score the exact-place detector against SITE_RULES.md, parts B and C.

    python -m attribution.validation.sites_eval burn|air|so2
"""

import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from ..engine import places as P
from ..ingest import landuse
from ..ingest.firms import bearing_deg
from .site_data import DIR, NCR_BOX

HERE = Path(__file__).parent
SEASON = Path(".kaun_state/season")
FDR, ALPHA, PLUME = 0.10, 0.05, {"pm25": 20.0, "so2": 10.0}


def named_sites() -> list[dict]:
    seen = {}
    for g in landuse.load_snapshot().values():
        for f in g.get("features") or []:
            seen[(round(f["lat"], 4), round(f["lon"], 4))] = {k: f[k] for k in ("name", "feature", "lat", "lon")}
    return list(seen.values())


def heat_sites() -> list[dict]:
    ncr = [f for f in pickle.loads((DIR / "fires.pkl").read_bytes())["ncr"]
           if f["confidence"] != "low" and "2024-12-01" <= f["acq_time"].strftime("%Y-%m-%d") <= "2025-11-30"]
    return [{"name": f"heat on {len(p['days'])} days", "feature": "heat", "lat": p["lat"], "lon": p["lon"]} for p in P.group(ncr)]


def _days(pts, rows, km=0.75):
    """Separate days with heat within km of each point."""
    xy = P._xy([f["latitude"] for f in rows], [f["longitude"] for f in rows])
    day = np.array([f["acq_time"].strftime("%Y-%m-%d") for f in rows])
    return np.array([len(set(day[np.hypot(*(xy - P._xy([a], [o])).T) <= km])) for a, o in pts])


def burn():
    ncr = [f for f in pickle.loads((DIR / "fires.pkl").read_bytes())["ncr"] if f["confidence"] != "low"]
    w, s, e, n = NCR_BOX
    out = {}
    for y in (2022, 2023, 2024):       # 2022 -> 2023 is the test in rule B2; the others were partly seen
        tr, te = ([f for f in ncr if f"{k - 1}-12-01" <= f["acq_time"].strftime("%Y-%m-%d") <= f"{k}-11-30"] for k in (y, y + 1))
        pl = P.group(tr, P.MIN_DAYS)
        real = _days([(p["lat"], p["lon"]) for p in pl], te) >= 3
        fake = [q for p in pl for b in range(0, 360, 45) for q in [P.move(p["lat"], p["lon"], 3.0, b)]
                if s <= q[0] <= n and w <= q[1] <= e]
        fk = _days(fake, te) >= 3
        out[f"{y} to {y + 1}"] = {"places": len(pl), "again": round(float(real.mean()), 3), "placebo": round(float(fk.mean()), 3),
                                  "ratio": round(float(real.mean() / max(fk.mean(), 1e-9)), 1),
                                  "missed": [(p["lat"], p["lon"], len(p["days"])) for p, r in zip(pl, real) if not r]}
    print(json.dumps(out))
    return out


def _load(gas: str = "pm25"):
    obs, wind = (pd.read_pickle(DIR / f"{n}.pkl") for n in ("obs", "wind"))
    st = json.loads((SEASON / "meta.json").read_text(encoding="utf-8"))["stations"]
    hrs = pd.date_range(obs.hour.min().normalize() + pd.Timedelta(days=1), obs.hour.max().normalize(), freq="h", inclusive="left")
    pm = obs.pivot_table(index="hour", columns="station_id", values=gas).reindex(hrs)
    ex = pm.sub(pm.median(axis=1), axis=0)
    ex = ex - ex.groupby(ex.index.hour).transform("median")
    wd = wind.pivot_table(index="hour", columns="station_id", values="wind_dir").reindex(hrs)
    ws = wind.pivot_table(index="hour", columns="station_id", values="wind_speed").reindex(hrs)
    st = [s for s in st if s["id"] in ex and s["id"] in wd]
    return st, {s["id"]: (ex[s["id"]].to_numpy(), wd[s["id"]].fillna(0).to_numpy(), ws[s["id"]].fillna(0).to_numpy()) for s in st}


def _tests(args):
    pts, st, data, plume = args
    rows = []
    for i, p in enumerate(pts):
        for s in P.nearby(p, st):
            r, d, v = data[s["id"]]
            m = P.from_place(p, s, d, v)
            r = r + plume * m
            h = len(r) // 48 * 24
            a, b = P.rise(r, m, 0, h), P.rise(r, m, h, len(r))
            if a and b:
                rows.append((i, s["id"], bearing_deg(*p, s["latitude"], s["longitude"]), *a, *b))
    return pd.DataFrame(rows, columns=["place", "station", "brg", "d1", "z1", "d2", "z2"])


def linked(t: pd.DataFrame) -> set:
    if t.empty:
        return set()
    p1, p2 = norm.sf(t.z1), norm.sf(t.z2)
    o = np.argsort(p1)
    ok = p1[o] <= FDR * np.arange(1, len(o) + 1) / len(o)
    cut = p1[o][ok].max() if ok.any() else -1
    t = t[(p1 <= cut) & (p1 < ALPHA) & (p2 < ALPHA) & (t.d1 > 0) & (t.d2 > 0)]
    return {i for i, g in t.groupby("place")
            if any(abs((a - b + 180) % 360 - 180) >= P.HALF_ANGLE for a in g.brg for b in g.brg)}


def air(gas: str = "pm25"):
    st, data = _load(gas)
    sites = named_sites() + heat_sites()
    if gas == "so2":
        sites = [x for x in sites if x["feature"] in ("industrial", "power", "kiln", "landfill", "heat")]
    real = [(s["lat"], s["lon"]) for s in sites]
    xy = P._xy(*zip(*real))
    fake = [q for a, o in real for b in (0, 90, 180, 270) for q in [P.move(a, o, 3.5, b)]
            if np.hypot(*(xy - P._xy([q[0]], [q[1]])).T).min() >= 1.0]
    chunks = [(part, st, data, pl) for pts, pl in ((real, 0.0), (fake, 0.0), (real, PLUME[gas]))
              for part in [pts]]
    with ProcessPoolExecutor(3) as ex:
        t = list(ex.map(_tests, chunks))
    out = {}
    for k, pts, x in zip(("real", "placebo", "plume"), (real, fake, real), t):
        L, can = linked(x), x.groupby("place").station.nunique()
        out[k] = {"places": len(pts), "testable": int((can >= 2).sum()), "linked": len(L),
                  "rate": round(len(L) / max(1, int((can >= 2).sum())), 3)}
        if k == "real":
            out["names"] = [(sites[i]["name"], sites[i]["feature"], x[x.place == i][["d1", "d2"]].mean().round(1).tolist()) for i in L]
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    {"burn": burn, "air": air, "so2": lambda: air("so2")}[sys.argv[1]]()
