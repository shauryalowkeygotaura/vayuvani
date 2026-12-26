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

## Brick kilns: the satellites used here cannot see them firing (2026-12-26)
Idea: NCR kilns may run only from 1 March to 30 June, so a kiln seen firing in winter would be a violation on its own.
Exploratory check, no rule written first. 830 kiln spots from SentinelKilnDB (CC BY-NC 4.0; positions approximate) against:

| Heat source | Period | On a kiln | Moved 1 km |
|---|---|---|---|
| Sentinel-2 hot spots, within 120 m | Apr-May 2026 (allowed) | 0.1% | 0.2% |
| Sentinel-2 hot spots, within 120 m | Oct-Dec 2026 (not allowed) | 0.7% | 0.7% |
| VIIRS, within 350 m | Apr 2026 (allowed) | 5.1% | 4.9% |
| VIIRS, within 350 m | May 2026 (allowed) | 4.3% | 3.8% |

No excess even in the legal season, so silence in winter proves nothing and no kiln report is made.
