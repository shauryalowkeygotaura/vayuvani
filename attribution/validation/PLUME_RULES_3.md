# Plume rules, round 3: does the plume shrink when the plant makes less power?

Written and committed before any day's output was put next to any day's plume.

**NO2 shows who emits. It never shows a share of Delhi's PM2.5.** This is about output tracking at places that publish their output. It says nothing about wrongdoing.

## Known when writing this

- Rounds 1 and 2, including the mean plume at both sites in winters 2021-22, 2025-26 and 2026-27.
- The output figures on their own, and the wind.
- No plume value has been looked at for the other six winters. For no day has output been compared with plume.

## Data

- **Output:** National Power Portal (Central Electricity Authority), daily report, sub-report 2, "today's actual" in million units. Jharli is Mahatma Gandhi TPS plus Indira Gandhi STPP. Panipat is Panipat TPS.
- **Plume:** the daily value of rounds 1 and 2 (downwind box minus upwind box, wind 2 m/s or more), not changed.
- **Period:** nine winters, 1 October to end of February, 2018-19 to 2026-27 (the last one to 22 December 2026).

## Main test: Jharli

Rank correlation of the day's plume with the day's output, after taking wind speed (rank), calendar month and winter out of both. It passes only if all three hold:

1. The 95% interval is above zero. Blocks of 14 days are redrawn 2,000 times, because outages last weeks.
2. It beats 95% of 1,000 shifted-date placebos: each winter's output is slid round by its own random 15 days or more.
3. It beats 95% of the other coal stations of the northern grid (at least 19, with output on 90% of the days): the same plume against their output.

**Second test, Panipat: the same rule.** A pass there cannot rescue a fail at Jharli. Each result is a claim about its own site only. Panipat also has a refinery, other industry and a city, which do not follow this station.

## How big an effect could be seen

Simulated with real output, real usable days, and plume noise taken from other dates. "Share" is the part of the plume that moves with output: at 1, no output means no plume. 60 runs each.

| Share | Jharli, 3 winters (200 days) | Jharli, 9 winters (about 600) | Panipat, 3 winters (215) | Panipat, 9 winters (about 650) |
|---|---|---|---|---|
| 0 (false pass) | 3% | 3% | 0% | 3% |
| 0.25 | 8% | 37% | 62% | 98% |
| 0.5 | 37% | 93% | 98% | 100% |
| 0.75 | 68% | 98% | 100% | 100% |
| 1 | 82% | 100% | 100% | 100% |

Three winters were too few, so the period was widened to nine **before** scoring. With nine, a Jharli fail would be fair evidence that less than about half the plume moves with output. It could not rule out a quarter.

## Also reported, not part of the pass

- **Low against high output:** the lowest and highest third of days in each winter, with wind, month and winter taken out, with block intervals.
- **Share:** the slope of plume on output, times mean output, over mean plume.
- **Smallest cut the monthly check would notice.** The check says "lower than usual" if the mean of n usable days is under the lowest 5% of ordinary n-day means. For n = 6, 10, 15 and 20: the smallest lasting cut noticed 80% and 90% of the time, at the best share and at both ends of its interval.
- **Real months** with 6 or more usable days: output, plume and alarm side by side. These use the same data as the fit, so they illustrate; they do not prove.

If a test fails, the cut sizes for that site are not to be used.
