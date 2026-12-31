"""Can a student with a few cheap PM2.5 sensors tie pollution to one site?

Simulation only. One suspect at (0, 0), two other sites the student has mapped, and sometimes a
source nobody mapped. Every strategy is scored by the same regression, so only the sampling differs.

  python -m research.hunt_sim                      # tables used in docs/HUNT.md
  python -m research.hunt_sim score log.csv sites.csv   # score a real weekend (see docs/HUNT.md)
"""
from __future__ import annotations

import csv
import sys
from dataclasses import dataclass, replace

import numpy as np

DT = 0.5  # minutes per reading
DAY_MIN = 240  # field time per day; each day gets a new prevailing wind


@dataclass(frozen=True)
class World:
    """Assumptions, not measurements. docs/HUNT.md says which ones matter."""
    q: float = 0.3            # emission while running, g/s (about 1 kg PM2.5 an hour)
    duty: float = 0.5         # share of the time the source runs
    wind_sd: float = 25.0     # slow direction wander within a day, degrees
    vane_err: float = 10.0    # error of the student's own wind reading, degrees
    background: float = 150.0
    background_sd: float = 40.0
    local_sd: float = 10.0    # short-lived local pollution at each sensor (passing vehicles, cooking)
    place_sd: float = 8.0     # lasting differences between spots
    gain_sd: float = 0.08     # sensor-to-sensor scale error left after running them side by side
    noise: float = 8.0        # per-reading sensor noise
    decoy_min: float = 150.0  # distance of the other sites from the suspect, m
    decoy_max: float = 400.0


STRATEGIES = {
    # name: sensors
    "pair_fixed": 2, "pair_moved": 2, "fixed_3": 3, "fixed_5": 5,
    "walk": 1, "cycle": 1, "walk_ref": 2, "cycle_ref": 2,
}
WALK_BAR = 6.0  # lead needed to name a site after 8 h on foot; set before any field data exists
SCENARIOS = ("suspect", "none", "mapped", "hidden")

STRESS = (dict(q=0.1), dict(duty=0.2), dict(vane_err=25), dict(place_sd=25), dict(local_sd=25),
          dict(gain_sd=0.25), dict(decoy_min=50, decoy_max=150))


def plume(dx, dy, toward, speed):
    """Ground-level ug/m3 per g/s at offset (dx, dy) m from a low source. Briggs urban D."""
    along = dx * np.cos(toward) + dy * np.sin(toward)
    cross = -dx * np.sin(toward) + dy * np.cos(toward)
    x = np.maximum(along, 10.0)
    sy = 0.16 * x / np.sqrt(1 + 0.0004 * x)
    sz = 0.14 * x / np.sqrt(1 + 0.0003 * x)
    c = 1e6 / (np.pi * sy * sz * speed) * np.exp(-0.5 * (cross / sy) ** 2)
    return np.where(along > 10.0, c, 0.0)


def _ou(rng, shape, tau, sd):
    """Wandering noise along axis 1 with memory tau minutes."""
    a = np.exp(-DT / tau)
    e = rng.standard_normal(shape)
    out = np.empty(shape)
    out[:, 0] = e[:, 0]
    k = np.sqrt(1 - a * a)
    for t in range(1, shape[1]):
        out[:, t] = a * out[:, t - 1] + k * e[:, t]
    return out * sd


def _search_path(speed_m_min, t, toward):
    """Zigzag across the wind at 350, 200 and 100 m downwind, then 100 m upwind, and repeat."""
    xs = np.array([350.0, 200.0, 100.0, -100.0])
    pts = []
    for i, x in enumerate(xs):
        s = 150.0 if i % 2 == 0 else -150.0
        pts += [(x, s), (x, -s)]
    pts = np.array(pts + pts[:1])
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    d = (t * speed_m_min) % seg[-1]
    a, c = np.interp(d, seg, pts[:, 0]), np.interp(d, seg, pts[:, 1])
    return np.stack([a * np.cos(toward) - c * np.sin(toward),
                     a * np.sin(toward) + c * np.cos(toward)], -1)


def positions(name, t, prevailing, felt, rng):
    """(n, T, sensors, 2). `prevailing` and `felt` are the directions the student believes."""
    n, T = felt.shape
    hour = (t // 60).astype(int)
    start = np.minimum(hour * int(60 / DT), T - 1)
    hourly = felt[:, start]  # direction felt at the top of each hour, held for the hour

    def polar(r, ang):
        return np.stack([r * np.cos(ang), r * np.sin(ang)], -1)

    if name == "pair_fixed":  # placed once, along the first day's wind
        a = np.broadcast_to(prevailing[:, :1], (n, T))
        p = np.stack([polar(200, a), polar(200, a + np.pi)], 2)
    elif name == "pair_moved":  # re-placed every hour, sensors swap ends every hour
        flip = np.pi * (hour % 2)
        p = np.stack([polar(200, hourly + flip), polar(200, hourly + np.pi + flip)], 2)
    elif name.startswith("fixed_"):
        k = int(name[-1])
        a0 = prevailing[:, :1]
        p = np.stack([np.broadcast_to(polar(200, a0 + 2 * np.pi * i / k), (n, T, 2))
                      for i in range(k)], 2)
    else:
        speed = 4000 / 60 if name.startswith("walk") else 10000 / 60
        m = _search_path(speed, t, hourly)
        if name.endswith("_ref"):  # second sensor stays 300 m upwind for the day
            p = np.stack([m, polar(300, prevailing + np.pi)], 2)
        else:
            p = m[:, :, None]
        return p
    return p + rng.normal(0, 30, (n, 1, p.shape[2], 2))  # nearest legal spot, not the ideal one


def simulate(name, scenario, hours, n, seed, w=World()):
    rng = np.random.default_rng([seed, SCENARIOS.index(scenario), list(STRATEGIES).index(name),
                                 int(hours * 10)])
    T = int(hours * 60 / DT)
    t = np.arange(T) * DT
    day = (t // DAY_MIN).astype(int)
    prev = rng.uniform(0, 2 * np.pi, (n, day[-1] + 1))[:, day]
    slow = prev + _ou(rng, (n, T), 60, np.radians(w.wind_sd))
    true = slow + _ou(rng, (n, T), 3, np.radians(10))
    speed = 1.5 * np.exp(_ou(rng, (n, T), 60, 0.35))
    err = np.radians(rng.normal(0, w.vane_err, (n, day[-1] + 1)))[:, day]
    felt = slow + err
    pos = positions(name, t, prev + err, felt, rng)
    S = pos.shape[2]

    r = rng.uniform(w.decoy_min, w.decoy_max, (n, 3))
    a = rng.uniform(0, 2 * np.pi, (n, 3))
    others = np.stack([r * np.cos(a), r * np.sin(a)], -1)  # two mapped, one hidden
    known = np.concatenate([np.zeros((n, 1, 2)), others[:, :2]], 1)

    # lasting differences between spots, smooth over about 100 m
    k = rng.normal(0, 1 / 100, (n, 1, 1, 24, 2))
    ph = rng.uniform(0, 2 * np.pi, (n, 1, 1, 24))
    place = np.zeros((n, T, S))
    for i in range(24):
        place += np.cos((pos * k[:, :, :, i]).sum(-1) + ph[:, :, :, i])
    place *= w.place_sd * np.sqrt(2 / 24)

    bg = np.maximum(w.background + _ou(rng, (n, T), 180, w.background_sd), 20)
    y = bg[:, :, None] + place + _ou(rng, (n, T, S), 10, w.local_sd)
    if scenario != "none":
        src = {"suspect": known[:, 0], "mapped": known[:, 1], "hidden": others[:, 2]}[scenario]
        on = _ou(rng, (n, T), 60, 1.0) < _quantile(w.duty)
        d = pos - src[:, None, None]
        y += w.q * on[:, :, None] * plume(d[..., 0], d[..., 1], true[:, :, None], speed[:, :, None])
    y = y * rng.normal(1, w.gain_sd, (n, 1, S)) + rng.normal(0, w.noise, (n, T, S))
    return y, pos, felt, speed, known


def _quantile(p):
    if p >= 1:
        return np.inf
    grid = np.linspace(-5, 5, 20001)
    cdf = np.cumsum(np.exp(-grid ** 2 / 2))
    return np.interp(p, cdf / cdf[-1], grid)


def _clean(v):
    """Remove what all sensors share, then each sensor's own average. One sensor: 40 min trend."""
    if v.shape[2] > 1:
        v = v - v.mean(2, keepdims=True)
    else:
        h = int(20 / DT)
        T = v.shape[1]
        c = np.concatenate([np.zeros_like(v[:, :1]), np.cumsum(v, 1)], 1)
        hi, lo = np.minimum(np.arange(T) + h + 1, T), np.maximum(np.arange(T) - h, 0)
        v = v - (c[:, hi] - c[:, lo]) / (hi - lo)[None, :, None]
    return v - v.mean(1, keepdims=True)


def scores(y, pos, felt, speed, known):
    """(n, sites) fit of the readings to each mapped site's expected plume, in t-like units."""
    yy = _clean(y)
    out = []
    for j in range(known.shape[1]):
        d = pos - known[:, j][:, None, None]
        # blur the expected plume over the wind error the student cannot see
        x = sum(plume(d[..., 0], d[..., 1], felt[:, :, None] + b, speed[:, :, None])
                for b in np.radians([-15.0, 0.0, 15.0])) / 3
        x = _clean(np.minimum(x, 2000.0))
        xx, xy = (x * x).sum((1, 2)), (x * yy).sum((1, 2))
        beta = xy / np.maximum(xx, 1e-9)
        sse = ((yy - beta[:, None, None] * x) ** 2).sum((1, 2))
        out.append(beta * np.sqrt(np.maximum(xx, 1e-9) / (sse / yy[0].size)))
    return np.stack(out, 1)


def lead(z):
    """How far the suspect's fit is ahead of the best rival (or of no source at all)."""
    return z[:, 0] - np.maximum(z[:, 1:].max(1), 0)


def threshold(name, hours, n=300, seed=1, w=World()):
    """Smallest lead giving at most 5% false accusations when nothing or a mapped rival emits."""
    q = [np.quantile(lead(scores(*simulate(name, s, hours, n, seed, w))), 0.95)
         for s in ("none", "mapped")]
    return max(max(q), 0.0)


def evaluate(name, hours, n=300, seed=2, w=World(), bar=None):
    """Rates of naming the suspect, by who really emits. The bar comes from the default world."""
    bar = threshold(name, hours, n) if bar is None else bar
    return {"bar": bar} | {
        s: float((lead(scores(*simulate(name, s, hours, n, seed, w))) > bar).mean())
        for s in SCENARIOS}


def naive_pair(hours, n=300, seed=3, w=World(), gap=10.0):
    """What most people would do: accuse if the downwind sensor averages `gap` higher."""
    out = {}
    for s in SCENARIOS:
        y = simulate("pair_fixed", s, hours, n, seed, w)[0]
        out[s] = float(((y[:, :, 0] - y[:, :, 1]).mean(1) > gap).mean())
    return out


def score_files(log, sites):
    """log.csv: minute,sensor,x,y,pm25,wind_from_deg,wind_ms   sites.csv: name,x,y (suspect first).

    x is metres east, y metres north. Every sensor needs a row at every half minute."""
    rows = list(csv.DictReader(open(log, newline="")))
    st = list(csv.DictReader(open(sites, newline="")))
    if len(st) < 2:
        raise SystemExit("sites.csv needs the suspect and at least one rival site")
    names = sorted({r["sensor"] for r in rows})
    times = sorted({float(r["minute"]) for r in rows})
    if len(rows) != len(names) * len(times):
        raise SystemExit("every sensor needs exactly one row for every time in the log")
    if any(abs(b - a - DT) > 1e-6 for a, b in zip(times, times[1:]) if b - a < 5):
        raise SystemExit(f"readings must be {DT} minutes apart (gaps over 5 min are allowed)")
    by = {(float(r["minute"]), r["sensor"]): r for r in rows}
    if len(by) != len(rows):
        raise SystemExit("duplicate rows for the same sensor and time")

    def grid(col):
        return np.array([[float(by[t, s][col]) for s in names] for t in times])[None]

    felt = np.radians(270 - grid("wind_from_deg")[:, :, 0])  # compass "from" to maths "toward"
    z = scores(grid("pm25"), np.stack([grid("x"), grid("y")], -1), felt,
               np.maximum(grid("wind_ms")[:, :, 0], 0.5),
               np.array([[[float(s["x"]), float(s["y"])] for s in st]]))
    return {s["name"]: float(v) for s, v in zip(st, z[0])}, float(lead(z)[0])


def main():
    print("strategy hours bar | right | wrong: none mapped hidden")
    for name in STRATEGIES:
        for hours in (4, 8):
            r = evaluate(name, hours, 150)
            print(f"{name:11s} {hours:3d} {r['bar']:6.1f} | {r['suspect']:.0%} | "
                  f"{r['none']:.0%} {r['mapped']:.0%} {r['hidden']:.0%}", flush=True)
    print("naive pair, 8 h:", naive_pair(8))
    print("walk, 8 h, bar", WALK_BAR)
    print("default", evaluate("walk", 8, 1000, bar=WALK_BAR), flush=True)
    for change in STRESS:
        print(change, evaluate("walk", 8, 200, w=World(**change), bar=WALK_BAR), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "score":
        print(score_files(sys.argv[2], sys.argv[3]))
    else:
        main()
