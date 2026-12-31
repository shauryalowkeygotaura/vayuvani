"""
Would a complaint trial on repeat-burning places see anything? Rules: BURN_TRIAL_RULES.md.

    python -m attribution.validation.burn_trial power [--fires PATH] [--entry usual|looser] [--weeks 8 12 26]
    python -m attribution.validation.burn_trial more [--sizes 60 100 200] [--weeks 26]    # with more places
    python -m attribution.validation.burn_trial check|turns                               # added after the main result

Replays trials on real VIIRS dates. Contacts nobody. fires.pkl comes from site_data.py.
"""

import argparse
import pickle
import time
from datetime import date, timedelta

import numpy as np

from ..engine import places
from ..ingest import heat

NEAR_KM, APART_KM = 0.75, 1.5
YEAR = 365
FIRST = date(2021, 12, 2)
GAP = (date(2025, 11, 30), date(2025, 12, 26))
WASH = 7                                   # days after a report that do not count
STEPS = 4
DRAWS = 499
DROPS = np.arange(0, 100, 10)
DESIGNS = ("simple", "paired", "stepped")


def load(path: str):
    """Day number and position (km) of every usable detection, both sources, each once."""
    snap = heat.snapshot()
    now = [(a, o, t[:10]) for a, o, t, _, _ in snap["detections"]]
    first = min(t for _, _, t in now)
    with open(path, "rb") as f:
        old = [(x["latitude"], x["longitude"], x["acq_time"].strftime("%Y-%m-%d")) for x in pickle.load(f)["ncr"]
               if x["confidence"] != "low"]
    rows = [r for r in old if r[2] < first] + now
    return (np.array([(date.fromisoformat(t) - FIRST).days for *_, t in rows]),
            places._xy([r[0] for r in rows], [r[1] for r in rows]), (date.fromisoformat(snap["built"]) - FIRST).days)


def choose(day, xy, t: int, entry: str):
    """Places as they would have been listed on day t, busiest first. Uses nothing from day t on."""
    past = np.flatnonzero((day >= t - YEAR) & (day < t))
    p = xy[past]
    near = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) <= places.PLACE_KM
    least = places.MIN_DAYS if entry == "usual" else 3
    left, spots, counts = np.ones(len(p), bool), [], near.sum(1)
    while True:                                                    # places.group, stopping once nothing can qualify
        i = int((counts * left).argmax())
        if counts[i] * left[i] < least:
            break
        idx = np.flatnonzero(near[i] & left)
        left[idx] = False
        counts -= near[:, idx].sum(1)
        n = len(set(day[past[idx]]))
        if n >= least:
            spots.append((n, p[idx].mean(0)))
    out = []
    for _, c in sorted(spots, key=lambda s: -s[0]):
        d = day[np.hypot(*(xy - c).T) <= NEAR_KM]
        if entry == "usual" and len(set(d[(d >= t - 2 * YEAR) & (d < t - YEAR)])) < 3:
            continue
        if all(np.hypot(*(c - o)) >= APART_KM for o, _ in out):
            out.append((c, d))
    return out


def order(rate, design: str, rng, size: int | None = None) -> np.ndarray:
    """Step at which each place is reported, STEPS = not during the trial. size: that many independent draws."""
    n, m = len(rate), size or 1
    g = {"simple": n, "paired": 2, "stepped": STEPS}[design]
    rank = np.argsort(-np.asarray(rate, float), kind="stable")
    out = np.empty((m, n), int)
    for a in range(0, n, g):
        idx = rank[a:a + g]
        # A short last group draws from the full set of slots, so every place keeps the same odds.
        slots = np.argsort(rng.random((m, g)), 1)[:, :len(idx)]
        out[:, idx] = slots if design == "stepped" else np.where(slots < g / 2, 0, STEPS)
    return out if size else out[0]


def score(y, base, reported, seen):
    """
    y: draws x places x steps, burning days; base: places, days in the past year; reported: draws x places (order);
    seen: share of a step left after the wash-out in the step a place is reported. Returns one number per draw; negative = fewer.
    """
    ours = base + base.mean() / 4                                  # shrink towards the average, so a zero is never exact
    want = ours[:, None] / ours.sum() * y.sum(0)
    phi = max(0.0, ((y.sum(1) - want.sum(1)) ** 2 - want.sum(1)).sum() / max((want.sum(1) ** 2).sum(), 1e-9))
    r = (y - want) / (1 + phi * want.sum(1, keepdims=True))
    k = np.arange(y.shape[1])
    d = np.where(reported[..., None] < k, 1.0, np.where(reported[..., None] == k, seen, 0.0))
    d -= d.mean(1, keepdims=True)
    return np.einsum("mik,ik->m", d, r)


def trial(burn, base, weeks, design, drop, shape, rng) -> float:
    """One pretend trial on real dates; the p-value, two-sided. burn: places x days, true where heat was seen."""
    n, days = burn.shape
    k = 1 if design != "stepped" else STEPS
    step = np.minimum(np.arange(days) * k // days, k - 1)
    at = order(base, design, rng)
    start = np.where(at < STEPS, at * days // STEPS, days + WASH) if k > 1 else np.where(at == 0, 0, days + WASH)
    on = np.arange(days) >= start[:, None] + WASH
    gone = (rng.random((n, days)) if shape == "even" else np.repeat(rng.random((n, 1)), days, 1)) < drop
    seen = burn & ~(on & gone)
    if k == 1:
        seen = seen[:, WASH:]                                      # nobody is counted in the wash-out week
        y, share = seen.sum(1)[:, None].astype(float), 1.0
    else:
        y = np.stack([seen[:, step == j].sum(1) for j in range(k)], 1).astype(float)
        share = 1 - WASH / (days / STEPS)
    if y.sum() == 0:
        return 1.0
    s = score(y, base, np.vstack([at, order(base, design, rng, DRAWS)]), share)
    return float((np.abs(s) >= abs(s[0]) - 1e-9).mean())


def log_p(burn, base, drop, shape, rng) -> float:
    """Check on the test itself: simple design scored as log burning days, straight-line adjusted for the past year."""
    n, days = burn.shape
    at = order(base, "simple", rng)
    gone = (rng.random((n, days)) if shape == "even" else np.repeat(rng.random((n, 1)), days, 1)) < drop
    y = np.log((burn & ~((at == 0)[:, None] & gone))[:, WASH:].sum(1) + .5)
    x = np.c_[np.ones(n), np.log(base + .5)]
    r = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
    s = (np.vstack([at, order(base, "simple", rng, DRAWS)]) == 0) @ r
    return float((np.abs(s) >= abs(s[0]) - 1e-9).mean())


BLOCK, CLEAR = 14, 2                       # two-week turns; the first 2 days after a report do not count


def turns_p(burn, before, drop, shape, lasts, rng) -> float:
    """
    Turn design: every two weeks, each place that burned in the last two weeks gets a coin: report now, or not this turn.
    burn: places x days of the trial; before: places x 56 days up to it; lasts: turns that one report keeps working.
    """
    n, days = burn.shape
    k = days // BLOCK
    acts = rng.random(n) < drop                                    # all-or-nothing: the places whose agency acts at all
    seen, left = np.hstack([before, burn]), np.zeros(n, int)
    rows, x, place = [], [], []
    for b in range(k):
        a = before.shape[1] + b * BLOCK
        due = seen[:, a - BLOCK:a].any(1)
        told = due & (rng.random(n) < .5)
        left = np.where(told, lasts, np.maximum(left - 1, 0))
        cut = (rng.random((n, BLOCK)) < drop) if shape == "even" else np.repeat(acts[:, None], BLOCK, 1)
        cut &= (left > 0)[:, None]
        cut[:, :CLEAR] &= ~told[:, None]
        seen[:, a:a + BLOCK] &= ~cut
        y = seen[:, a + CLEAR:a + BLOCK].sum(1)
        week = np.zeros((n, k))
        week[:, b] = 1
        rows.append(np.c_[y, told][due])
        x.append(np.c_[seen[:, a - BLOCK:a].sum(1), seen[:, a - 56:a].sum(1), week][due])
    rows, x = np.vstack(rows).astype(float), np.vstack(x)
    if len(rows) < 10:
        return 1.0
    r = rows[:, 0] - x @ np.linalg.lstsq(x, rows[:, 0], rcond=None)[0]
    s = np.vstack([rows[:, 1], rng.random((DRAWS, len(r))) < .5]) - .5
    s = s @ r
    return float((np.abs(s) >= abs(s[0]) - 1e-9).mean())


def starts(end: int, days: int) -> list[int]:
    lo, hi = ((g - FIRST).days for g in GAP)
    return [t for t in range(2 * YEAR, end - days + 2, 28) if t + days <= lo or t >= hi]


def replay(data, weeks, entry):
    """[(start, places x days, past-year days)] for every start date."""
    day, xy, end = data
    out = []
    for t in starts(end, weeks * 7):
        ch = choose(day, xy, t, entry)
        burn = np.zeros((len(ch), weeks * 7), bool)
        for i, (_, d) in enumerate(ch):
            burn[i, d[(d >= t) & (d < t + weeks * 7)] - t] = True
        out.append((t, burn, np.array([len(set(d[(d >= t - YEAR) & (d < t)])) for _, d in ch], float)))
    return out


def power(worlds, weeks, design, drop, shape, reps, rng, n=None) -> np.ndarray:
    """Share of trials with p <= 0.05, one number per start date. n: draw that many places again from the same ones."""
    out = []
    for _, burn, base in worlds:
        hit = 0
        for _ in range(reps):
            i = np.arange(len(base)) if n is None else rng.integers(0, len(base), n)
            hit += trial(burn[i], base[i], weeks, design, drop, shape, rng) <= 0.05
        out.append(hit / reps)
    return np.array(out)


def smallest(curve) -> str:
    """Drop (percent) where power first reaches 80%."""
    for i in range(1, len(curve)):
        if curve[i] >= .8:
            a, b = curve[i - 1], curve[i]
            return f"{DROPS[i - 1] + 10 * (.8 - a) / (b - a):.0f}%"
    return "over 90%"


def show(data, entry, weeks, reps, sizes=(None,), designs=DESIGNS):
    rng = np.random.default_rng(20261231)
    for w in weeks:
        worlds = replay(data, w, entry)
        n = [len(b) for _, _, b in worlds]
        after = [b.sum(1) / (w / 52) for _, b, _ in worlds]
        print(f"\n{entry} entry, {w} weeks: {len(worlds)} start dates, {min(n)} to {max(n)} places (median {np.median(n):.0f}). "
              f"Yearly rate before {np.mean([b.mean() for *_, b in worlds]):.1f} days, after {np.mean([a.mean() for a in after]):.1f}; "
              f"places with no burning day at all in the window {np.mean([(a == 0).mean() for a in after]):.0%}", flush=True)
        for size in sizes:
            for design in designs:
                for shape in ("even", "all-or-nothing"):
                    t0 = time.time()
                    by = [power(worlds, w, design, d / 100, shape, reps, rng, size) for d in DROPS]
                    c = [b.mean() for b in by]
                    print(f"  {size or 'listed':>6} {design:8}{shape:15} smallest {smallest(c):>9} | none {c[0]:.0%} | power at 50% "
                          f"{c[5]:.0%} (start dates {by[5].min():.0%} to {by[5].max():.0%}) | 30% {c[3]:.0%} | 70% {c[7]:.0%}  [{time.time() - t0:.0f}s]", flush=True)


def extra(data, what, entry, weeks, reps):
    """Runs added after the main result: is the test itself the weak part, and would two-week turns do better?"""
    rng = np.random.default_rng(20261231)
    day, xy, _ = data
    for w in weeks:
        worlds = replay(data, w, entry)
        if what == "check":
            r = np.concatenate([(b[:, WASH:].sum(1) + .5) / (base * (w * 7 - WASH) / YEAR + .5) for _, b, base in worlds])
            print(f"{entry}, {w} weeks, nobody reported: burning days against the past year's pace, places at 10/25/50/75/90%: "
                  + ", ".join(f"{q:.2f}x" for q in np.quantile(r, (.1, .25, .5, .75, .9))))
        arms = [("log test", None)] if what == "check" else [(f"works {n} turn(s)", n) for n in (1, 2, 26)]
        before = {}
        for t, burn, _ in worlds if what == "turns" else ():
            before[t] = np.zeros((len(burn), 56), bool)
            for i, (_, d) in enumerate(choose(day, xy, t, entry)):
                before[t][i, d[(d >= t - 56) & (d < t)] - t + 56] = True
        for name, lasts in arms:
            for shape in ("even", "all-or-nothing"):
                c = [np.mean([(turns_p(b, before[t], d / 100, shape, lasts, rng) if lasts else log_p(b, base, d / 100, shape, rng)) <= .05
                              for t, b, base in worlds for _ in range(reps)]) for d in DROPS]
                print(f"  {entry} {w} weeks, {name}, {shape}: smallest {smallest(c)} | none {c[0]:.0%} | 30% {c[3]:.0%} | 50% {c[5]:.0%} | 70% {c[7]:.0%}", flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=("power", "more", "check", "turns"))
    a.add_argument("--sizes", type=int, nargs="+", default=[60, 100, 200])
    a.add_argument("--fires", default=".kaun_state/sites/fires.pkl")
    a.add_argument("--entry", choices=("usual", "looser"), default="usual")
    a.add_argument("--weeks", type=int, nargs="+", default=[8, 12, 26])
    a.add_argument("--reps", type=int, default=30)
    a = a.parse_args()
    data = load(a.fires)
    if a.what == "power":
        show(data, a.entry, a.weeks, a.reps)
    elif a.what == "more":
        show(data, a.entry, a.weeks, a.reps, a.sizes, ("simple",))      # pairing would match a place with its own copy and cancel the noise
    else:
        extra(data, a.what, a.entry, a.weeks, a.reps)


if __name__ == "__main__":
    main()
