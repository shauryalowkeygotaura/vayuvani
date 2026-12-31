# Plume test, round 3: the plume does shrink when the plant makes less power. PASS at both sites

Rules were committed in PLUME_RULES_3.md before output met any plume value. Scored once, on 31 December 2026.

**At Jharli, a month's plume can show a halving of output. At Panipat it cannot show even a full stop reliably, because most of the gas there does not follow the power station.**

NO2 shows who emits. It never shows a share of Delhi's PM2.5. This is output tracking at places that publish their output. It says nothing about wrongdoing.

## The test

Rank correlation of daily plume with daily output, with wind speed, month and winter taken out. Nine winters, October to February, 2018-19 to 22 December 2026.

| | Needed | Jharli (main test) | Panipat (second test) |
|---|---|---|---|
| Usable days | | 662 | 712 |
| Correlation | | 0.26 | 0.28 |
| 95% interval | above 0 | 0.15 to 0.34 | 0.18 to 0.36 |
| Shifted dates beaten | 95% | 100% of 1,000 | 100% of 1,000 |
| Other plants' output beaten | 95% | 19 of 19 (best 0.08) | 20 of 20 (best 0.07) |
| Result | | **PASS** | **PASS** |

The correlation is modest because one day's plume is noisy. It is an average over many days that carries the signal.

## Low against high output

Lowest and highest third of days in each winter.

| | Jharli | Panipat |
|---|---|---|
| Output, low and high days (million units a day) | 28.9 and 49.1 | 4.9 and 12.5 |
| Plume, low and high days (mol/m2) | 3.2e-05 and 4.3e-05 | 3.9e-05 and 5.6e-05 |
| Plume lower by | 26% (11 to 35%) | 30% (16 to 33%) |
| **Share of the plume that moves with output** | **85% (58 to 112%)** | **33% (23 to 44%)** |

At Panipat about two thirds of the plume does not follow the power station. A refinery, other industry and a city are close by; this test cannot say which of them it is.

## How large a cut would the monthly check notice?

Smallest lasting cut in output that makes a month "lower than usual" 80% of the time. Brackets: the ends of the interval for the share. The check is set to be wrong in 5% of ordinary months.

| Usable days in the month | Jharli | Panipat |
|---|---|---|
| 6 | 80% (61% to not even a full stop) | not even a full stop |
| 10 | 60% (46 to 88%) | not even a full stop |
| 15 | **46% (35 to 67%)** | not even a full stop |
| 20 | 35% (27 to 51%) | 89% (67% to not even a full stop) |

For 90% of the time at Jharli: 56% with 15 days, 45% with 20. The middle month here had 16 usable days at Jharli and 17 at Panipat. So the six days of round 2 are enough to see the plume, but not to see it fall.

**Real months** (same data as the fit, so an illustration, not proof):

| | Jharli | Panipat |
|---|---|---|
| Months with output at 65% of the average or less | 5, of which 4 flagged | 12, of which 6 flagged |
| Months with output at 90% or more | 33, none flagged | 28, none flagged |

Jharli was also flagged in January 2020 (output 74% of average) and November 2022 (78%). It missed December 2019 (62%, only 8 usable days).

## Looked at afterwards, not in the rules

- **Jharli below a quarter of its usual output (13 days): the plume is close to zero**, 0.1e-05 (-0.3 to 0.7e-05), against 4.0e-05 on other days. Ten of the 13 are in winter 2020-21.
- **Panipat TPS off (144 days): the plume is still there**, 3.4e-05 against 5.2e-05. So round 2's "seen" check would go on saying "seen" with the station shut.
- Leaving out any one winter keeps the correlation at 0.23 to 0.28 (Jharli) and 0.27 to 0.31 (Panipat).
- Within single winters, Jharli is clear only in 2020-21, 2021-22 and 2022-23 (0.29 to 0.38). The other six are between -0.07 and 0.11. Most of its evidence comes from three winters.

## What VayuVani could honestly say

- Jharli, with 15 or more usable days: "The NO2 plume downwind of the Jharli power stations was clearly smaller than usual this month. This has gone with lower output in the past." Then link the published output.
- Jharli, no alarm: "No large change seen." Not "no change": a cut of a third would often be missed.
- Panipat: "NO2 is higher downwind of the Panipat industrial area." Nothing about whether the power station is on or off.
- With fewer than 10 usable days: "Not enough clear days."
- Never: a share of Delhi's PM2.5, a broken limit, or which of the two Jharli stations changed.

The published output is quicker and more exact than the satellite. The use of the satellite is as an independent check, and as proof that the method works where no output is published. How well it carries over to smaller sites is untested.

## Limits

- October to February only. Monsoon and summer are untested.
- Output is a day's total; the satellite passes once, in the early afternoon.
- The normal level was set with whole winters, including later days. A live check must use past data only and will do somewhat worse.
- A correlation is not a controlled trial. Shifted dates and other plants make a shared season or demand pattern an unlikely explanation, not an impossible one.

## Data

- **Satellite:** all 1,293 days read. The 16 January 2022 IndexError was a real bug: that orbit was saved as a partial image that stops at 55 N, and the reader looked for Delhi outside it and lost the whole day. The same fault could have read the wrong place without an error; a check of all 385 days of rounds 1 and 2 found no other partial image, so those results stand. A second fault (quality and value images on different grids, 2 February 2023) is fixed too.
- **Output:** National Power Portal, Central Electricity Authority, daily report, sub-report 2: `npp.gov.in/public-reports/cea/daily/dgr/DD-MM-YYYY/dgr2-YYYY-MM-DD.xls`. 1,290 of 1,293 days; the reports for 29 to 31 October 2019 hold no stations. Daily values agree with the report's own running total except on a few days, almost all the first of a month, when the portal corrects its totals. The zeros are therefore real zeros. Kawai had too few days and was left out of the comparison plants.
- Files: reference/npp_generation_winters.csv.gz and reference/plumes3_no2.json.

## Repeat it

    python -m attribution.validation.generation CACHE OUT.csv 2018-10-01:2019-02-28 ...   (needs xlrd)
    python -m attribution.validation.plumes3 fetch ROOT 2018 2019 ... 2026
    python -m attribution.validation.plumes3 wind ROOT 2018 2019 ... 2026
    python -m attribution.validation.plumes3 score ROOT OUT.csv RESULT.json
