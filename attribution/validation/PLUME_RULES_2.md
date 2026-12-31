# Plume rules, round 2, written before any new score

The first round is in PLUME_RULES.md and PLUME_REPORT.md. Known when writing this: round 1's result, and wind counts for the 2021-22 winter. No NO2 value for Panipat, Dadri or any later winter had been looked at.

**NO2 shows who emits. It never shows a share of Delhi's PM2.5.** The plants are places with published emissions. A pass is not a finding of wrongdoing.

## Five tests, no more

| # | Site | Days | Gas |
|---|---|---|---|
| 1 | Jharli, 28.49 N 76.36 E | 1 Oct to 22 Dec 2026, the last settled day available | NO2 |
| 2 | Panipat, 29.40 N 76.88 E | 1 Oct 2021 to 28 Feb 2022 | NO2 |
| 3 | Panipat | 1 Oct to 22 Dec 2026 | NO2 |
| 4 | Dadri, 28.60 N 77.61 E | winters 2021-22, 2025-26 and 2026-27 together, Delhi control below | NO2 |
| 5 | Jharli | 1 Oct 2021 to 28 Feb 2022 | SO2, only if there is time |

Correction (Bonferroni): each test must pass at 0.05 / 5 = **0.01**, even if test 5 is not run.

Boxes, wind, quality limits and the 2 m/s cut are the same as round 1. Decoys now sit on a 0.25 degree grid (114 points, was 62), because 62 decoys cannot reach 0.01. Neighbouring decoys overlap, so they are not 114 independent places.

## Pass needs all of

1. 30 or more usable days, and 99 or more decoys with 30 or more days. If not: NOT ENOUGH DATA.
2. The 99% bootstrap interval over days stays above zero.
3. Rank against decoys, (1 + decoys at or above the site) / (1 + decoys), is 0.01 or less.
4. The same rank against 1,000 shuffles of the site's own winds is 0.01 or less.

## Delhi control for Dadri

Delhi is about 37 km west of Dadri. With a west wind its plume fills the upwind box, with an east wind the downwind box. So a day counts only if the wind line is more than 40 degrees away from the line to Delhi, both ways. Decoys use the same days-by-direction filter. This leaves few days, which is why three winters are pooled.

Also shown, not part of the pass: Dadri without the filter, and points at the same distance from Delhi with no listed plant within 20 km, each with its own filter. If one of those does better than Dadri, the report must say so.

Greater Noida and Ghaziabad are close to Dadri and are not removed. Panipat's city, refinery and other industry are within about 15 km of the plant there. A pass at either means "this place", not one chimney.

## Could it be a monthly check?

For Jharli and Panipat, in each of the three winters:

- The monthly check on n days says "seen" if the mean is above the 95th percentile of decoy means for n days, and a one-sided 97.5% t limit is above zero.
- Draw n of the site's usable days at random with replacement, 2,000 times, for n from 4 to 40. Days needed is the first n from which the check says "seen" in at least 90% of draws, there and at every larger n tried. 80% is shown too.
- **The answer is the largest 90% value over the site-winters that meet points 1 to 4 above on their full season. Site-winters that miss them, or never reach 90%, are listed too.**
- False alarms: the same check on half the decoys, with the bar set from the other half.
- Then the same check on real calendar months, because neighbouring days are alike and random draws hide that.

"Not seen" in a month never means a plant was off.
