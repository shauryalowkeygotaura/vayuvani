# Can a complaint trial work? Rules fixed before the simulation was run

Question: if some repeat-burning places are reported and others are reported later, how big a drop in burning days could the satellites show?

Seen when this was written: the list of 32 places, its totals per month, and SITES_REPORT.md. No power number.

## Replay, not a made-up model

Every simulated trial starts on a real past date T (every 4 weeks from December 2023). Places are chosen with only the 365 days before T (and the year before that), then followed on the real dates after T. So the season, cloudy nights, bursts and the natural fall-off after picking the busiest places (regression to the mean) are the real ones. Outcome windows touching the 30 Nov to 26 Dec 2025 data gap are dropped.

- **Usual entry:** 5 or more burning days in the year before T, and 3 or more in the year before that.
- **Looser entry:** 3 or more burning days in the year before T.
- Places closer than 1.5 km to a busier one are folded into it, so two 750 m circles never share a detection.
- **Outcome:** days with VIIRS heat within 750 m. The first 7 days after a report are not counted.
- **Pretend effect:** each burning day after a report is removed with chance d (even effect), or a share d of reported places stops fully and the rest ignore it (all-or-nothing effect).

## Designs, each at 8, 12 and 26 weeks

1. Simple: half at random.
2. Paired: neighbours in burning rate, a coin in each pair.
3. Stepped: groups of four with similar rates, one place from each group reported at 0, 1/4, 1/2 and 3/4 of the trial. Everyone is reported.

Test: observed minus expected burning days (expected from the place's own past year and the week's total over all places), down-weighted for bursty places, summed over reported place-weeks. p comes from re-drawing the same random order, two-sided, 5%.

## Pass

A design passes if, with the usual entry, a halving (d = 50%) is found in at least 80% of replays for **both** effect shapes, and no effect is "found" in at most 7% of replays. If none passes, the trial is not worth running as designed and that is the headline. Smallest detectable drop = the d where power reaches 80%, by straight line between steps of 10 points. Extra runs with more places (drawn again from the same places) only answer "what would make it work" and cannot turn a fail into a pass.
