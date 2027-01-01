# Plume rules, round 4: a fixed list of large sites, written before any of it was scored

**NO2 shows who emits. It never shows a share of Delhi's PM2.5.** The places have known industry or published output. A pass is not a finding of wrongdoing.

## Known when writing this

Rounds 1 to 3: Jharli and Panipat in all nine winters; Dadri without a verdict; the 114 old decoys as a group in the first period. No other place on the list has been scored, and no decoy in the held-back winters.

## The list

reference/plume_places.csv: 36 real places and 12 placebos, mixed under codes P01 to P48. Sources: the Central Electricity Authority daily report (all coal and gas stations with output), Climate TRACE (refineries, cement, steel, paper), the Central Pollution Control Board's polluted industrial areas, and large industrial estates in OpenStreetMap. Limit: 200 km from Delhi.

- **Coordinates** are checked against a second source, distance shown per place. Weak ones, where the second source is only the town or there is none: Babrala, Hisar steel, Sabhapur. Estates are points standing for areas several km wide.
- **Left out:** Alwar's industrial area (no second source), Rithala and Badarpur stations (closed), Nawalgarh cement and Aonla fertiliser (just over 200 km), sugar mills, brick kilns, cement grinding units (no kiln).
- **Placebos** are random points, matched to the real places on distance to the nearest city of 500,000 people, 20 km or more from every listed source. The scorer reads codes and never the name or the word placebo. Villages, roads and small factories will be near some of them.

## Periods

- **First:** winters 2021-22, 2025-26 and 2026-27 to 22 December (the round 2 winters).
- **Held back:** winters 2023-24 and 2024-25.

Winters are October to February. A place counts only if it passes in both.

## When a place gets "CANNOT SEPARATE" instead of a verdict

- Sources under 10 km apart are one place from the start.
- **A city of 500,000 or more (Census 2011) whose built-up circle reaches the 10 km lane:** Delhi within 25 km, other cities within 16 km. Never scored. Circles: Delhi 15 km, others 6 km.
- **A city or another listed place further out, but close enough for its plume to enter the boxes** (up to 61 km for Delhi, 52 km for other cities, 48 km for listed places): only days when the wind line is more than 40 degrees from it count, more if it is near. This is round 2's Dadri rule for all neighbours at once. Under 30 days left in either period means CANNOT SEPARATE.

Smaller towns are not removed. A pass means "this place, with its town".

Kashipur and Jawaharpur are not scored: their boxes run off the held maps.

## Pass needs all of

Boxes, wind (Open-Meteo, 100 m, 08 UTC, 2 m/s or more), map quality and daily value are those of round 2, unchanged. 30 judged places (18 real, 12 placebo) are tested; the chance level for the list is 0.05 / 30.

In each period:

1. 30 or more usable days, and 99 or more decoys with 30 or more days under the same wind filter.
2. The bootstrap interval over days, at 0.05 / 30, stays above zero.
3. Rank against decoys 0.01 or less, as in round 2.
4. Rank against 1,000 shuffles of its own winds 0.05 / 30 or less.

Over both periods:

5. The two means added stand far enough above the same sum at the decoys to survive 30 tests: z of 2.94 or more, with the larger of the plain and the robust spread.

Decoys: round 2's grid, less every point within 20 km of a listed place or known source, plus some points at the edges (107 in all). Neighbouring ones overlap.

## False alarms to expect

- Point 3 alone, one period: 30 x 0.01 = 0.3 places.
- Both periods: between 0.003 (periods independent) and 0.3 (the same spot is always lucky).
- With point 5: 0.05 or fewer, if decoys spread like a bell curve. They may not, so the report also puts every decoy through points 3 and 5 and counts passes.
- Any placebo pass is reported and lowers trust in the passes beside it.

## Smallest effect that could pass

In round 2 the highest decoy over one winter was 1.9e-05 to 2.6e-05 mol/m2. A place must beat that, or about half of Jharli's plume (4.3e-05 on high output days, some 49 million units a day). So a plant making under about 20 to 25 million units a day, or 1,000 MW running, will probably fail **even if it emits**. Khedar averaged 8 to 14, Yamunanagar 7 to 10. A FAIL means "not seen", never "clean".

## Khurja: one extra test

It made nothing in 2023-24 and ran in 2025-26 and 2026-27. It cannot pass the two-period rule, so it is tested on its own: does the daily value rise from 2023-24 to the two later winters by more than at the decoys (rank 0.01 or less), with the 97.5% bootstrap interval above zero? No wind filter, because steady neighbours cancel. Harduaganj, 27 km away, made 17.5 million units a day before and 7.6 and 16.5 after, so it should not create a rise.

## Then, once

Every passing place with published daily output gets the round 3 test, same rule, nine winters. Jharli and Panipat already had theirs.
