# Plume test, round 2: a monthly check looks workable for Jharli and Panipat, not yet for Dadri

Rules were committed in PLUME_RULES_2.md before any new score. Scored once, on 31 December 2026.

**Six usable days are enough to see the plume at Jharli or Panipat at least 9 times in 10. Every winter month tested had six or more.**

NO2 shows who emits. It never shows a share of Delhi's PM2.5. The plants are places with published emissions; nothing here says any of them broke a limit.

## The five tests

Each had to pass at 0.01, because there were five. Means are downwind minus upwind.

| Site | Days | Gas | Usable days | Mean, mol/m2 | Low end of 99% interval | Decoys at or above it | Result |
|---|---|---|---|---|---|---|---|
| Jharli | 1 Oct to 22 Dec 2026 | NO2 | 48 | 6.8e-05 | 5.6e-05 | 0 of 114 | **PASS** |
| Panipat | winter 2021-22 | NO2 | 83 | 5.3e-05 | 4.4e-05 | 0 of 114 | **PASS** |
| Panipat | 1 Oct to 22 Dec 2026 | NO2 | 46 | 5.0e-05 | 4.0e-05 | 0 of 114 | **PASS** |
| Dadri | three winters, Delhi control | NO2 | 60 | see below | see below | see below | **NOT ENOUGH DATA** |
| Jharli | winter 2021-22 | SO2 | 81 | 7.0e-05 | 1.2e-05 | 4 of 114 | **FAIL** |

The three passes also beat all 1,000 shuffles of their own winds.

**SO2 is a null.** The mean is above zero, but 4 decoys do as well (rank 0.043), and so do 7% of shuffled winds. SO2 is much noisier from space. Do not use it for this check.

## Dadri

The Delhi control left 60 days for Dadri, but only 92 decoys had 30 days under the same filter. The rule needed 99. That was a planning miss, and the rule was not loosened.

For information only: with the control, Dadri's mean is 5.1e-05, above all 92 decoys. The best of the five points at the same distance from Delhi reaches 2.2e-05 (one of the five has only 12 days). Without the control Dadri drops to 1.4e-05, so Delhi's plume does hide it. This is a good reason to test Dadri again on a new winter, with a rule that fits. It is not a pass.

## Could it be a monthly check?

Usable days needed to see the site in 90% of random draws:

| Site | 2021-22 | 2025-26 | 2026-27 to 22 Dec |
|---|---|---|---|
| Jharli | 6 | 6 | 5 |
| Panipat | 6 | 5 | 6 |

**Minimum: 6 usable days.** All six site-winters met the four pass points on their full season. For an 80% chance, 5 days.

- **Real months:** both sites were seen in all 13 calendar months tested, 26 out of 26. Usable days per month ran from 6 (Panipat, January 2022) to 24. January is the tight one.
- **False alarms:** at 6 days, places with no listed source were called "seen" about 4% of the time. This rises to 7 to 8% at 20 days, and up to 10% at more. With 114 places to check, that is a few false names a month, so the check should only be run on a fixed list of known sites.

Not planned in the rules, noticed afterwards: the decoy at 29.9 N 75.25 E was "seen" in 11 of 13 months. It is 3 km from the Talwandi Sabo coal plant, which was missing from our list of known sources. Some "false alarms" are therefore real sources.

## What this does not settle

- **Nobody has tested whether the check goes quiet when a plant stops.** Both sites were seen every month, so there is no "off" month here. Test it on a dated shutdown before publishing a monthly status. "Not seen" must not be read as "off".
- Only October to February was tested. Monsoon cloud may leave too few days.
- These are very large sources. Smaller ones will need more days or stay invisible.
- "Panipat" means the plant plus the city, refinery and other industry nearby. The two Jharli plants cannot be told apart.
- Do not compare the size of the numbers between winters: weather, months covered and the satellite processing differ.
- The 114 decoys overlap, so their rank is less certain than it looks. No site can score better than 1 in 115.
- Settled data arrives about 9 days late, so a month can be judged around the 10th of the next one.

## Data

385 days were asked for and 384 were read. 16 January 2022 failed again (IndexError). SO2 lost the same day.
Coordinates and papers are checked in PLUME_SOURCES.md; the Jharli point was right to 0.4 km, so round 1 was not rescored.
Full numbers: reference/plumes2_no2.json and reference/plumes2_so2.json.

## Repeat it

    python -m attribution.validation.plumes2 fetch ROOT 2026-27     (also 2025-26 and 2021-22)
    python -m attribution.validation.plumes2 wind ROOT 2026-27
    python -m attribution.validation.plumes2 score ROOT OUT.json
