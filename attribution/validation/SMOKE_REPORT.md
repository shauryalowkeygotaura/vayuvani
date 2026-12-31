# Farm smoke from wind 750 m up: results

Rules: [SITE_RULES.md](SITE_RULES.md), committed before each round was scored. Run: `python -m attribution.validation.smoke_eval`.

**Verdict: good enough to say "more or less farm smoke than usual". Not good enough for a yes or no, or for a share.**

## Round 2 (deciding years 2021 and 2022, judge: SAFAR)

| Years | Judge | Days | Correlation | Placebos beaten | Flagged days right | Smoke days found | Days under 10% |
|---|---|---|---|---|---|---|---|
| 2021, 2022 | SAFAR | 14 | 0.56 (needs 0.5) | 96% of 51 (needs 95%) | 9 of 10 | 9 of 13 | 1 |
| 2024, 2025 | DSS | 48 | 0.69 | 100% of 51 | 11 of 17 | 11 of 21 | 27 |

- The ranking passes, narrowly, on 14 days. That is a small test.
- Yes/no counts as untested on SAFAR: only 1 day was under 10%, and the rule needs 5. On DSS it is right 65% of the time, under the 80% needed.
- The 2024 and 2025 row reuses years already seen in round 1, so it supports the result but does not decide it.
- Amounts are wild (0.8 to 446 ug/m3 on days with shares of 18 to 48%), so no amount is published.

## Round 1 (failed)

| Year | Days | Correlation | Placebos beaten | Fire power alone | Flagged days right | Smoke days found |
|---|---|---|---|---|---|---|
| 2024 | 22 | 0.61 | 100% of 25 | 0.27 | 2 of 2 | 2 of 15 |
| 2025 (deciding) | 26 | 0.77 | 68% of 25 | 0.00 | 0 of 0 | 0 of 6 |

The placebos that won used fires from 5 to 25 days earlier with the true wind: most of the skill is in the wind path, less in the fire counts.

## Limits
- Both judges are models. Newspapers printed only some days, and several SAFAR figures were read from search results, not the page (marked in `reference/safar_daily.csv`).
- One height, one path an hour, two satellites. Fires lit after the last pass are missed.

## Round 3 (2023, a year never used, judge: DSS)

Run: `python -m attribution.validation.smoke_2023`. Method unchanged; rules A3 and A3b were committed before scoring.

| Wind | Days | Correlation | Placebos beaten |
|---|---|---|---|
| 925 hPa (shipped) | 20 | 0.69 (needs 0.5) | 100% of 51 (needs 95%) |
| 100 m | 20 | 0.41 | 100% of 51 |

- **The ranking passes.** 95% interval 0.29 to 0.90, p = 0.001. Still a small test.
- **100 m wind is not better:** 0.27 lower (interval -0.57 to 0.00). 925 hPa stays.
- Amounts are still wild (0.4 to 209 ug/m3), so no amount is published. The yes/no was not retried.
- DSS is a model that also uses satellite fires and wind, so this is agreement with a model, not proof.
- Shares were read from search extracts, not the article pages. 12 Nov is disputed (35 used, about 15 also quoted).
- The fire files leave out Pakistan, unlike the earlier years.
