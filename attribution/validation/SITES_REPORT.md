# Exact places: results

Rules: [SITE_RULES.md](SITE_RULES.md), committed before each round was scored. Run: `python -m attribution.validation.sites_eval burn|air|so2`.

**Verdict: Kaun can point at places that keep burning. It cannot say a named place caused a station's reading.**

## Places that burn (VIIRS heat on 5+ days in a year): passes

"Again" means heat on 3 or more days the next year within 750 m. Placebo: spots 3 km away.

| Years | Places | Burned again | Placebo spots |
|---|---|---|---|
| 2022 to 2023 (deciding) | 28 | 23 (82%, needs 80%) | 7% |
| 2023 to 2024 | 31 | 27 (87%) | 9% |
| 2024 to 2025 | 37 | 31 (84%) | 10% |

- With 28 places the true rate could be anywhere from about 64% to 92% (95% interval).
- Years are December to November. The last two rows overlap years seen in round 1.
- Round 1 used 3 days and any single detection: 72% again against 41% for placebo, a fail.

## Does a named place make the air worse? Fails, three times

| Test | Real places linked | Placebo places linked | Fake plume found |
|---|---|---|---|
| PM2.5, 10 weeks (Sep-Nov 2025) | 0 of 256 | 0 of 545 | 33% of 20 ug/m3 |
| PM2.5, 9 months (Mar-Nov 2026) | 0 of 314 | 0 of 663 | 89% of 20 ug/m3 |
| SO2, 9 months (Mar-Nov 2026) | 0 of 166 | 0 of 465 | 82% of 10 ug/m3 |

The long tests can see a plume of that size and found none at any listed factory, power plant, landfill or
burning place. The fake plume is generous: it reaches every station within 10 km on the same wind the test
uses. Real plumes are narrower, so weaker ones could be missed. So no page or complaint may name a site
as the cause of a reading.

## What would change this
Monitors within about 1 km of a suspect site, on two sides of it, or a dated photo.
