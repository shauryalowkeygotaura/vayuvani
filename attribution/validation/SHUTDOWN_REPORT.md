# Shutdown test: results

Rules: [SHUTDOWN_RULES.md](SHUTDOWN_RULES.md), committed before scoring. Run once, 31 Dec 2026: `python -m attribution.validation.shutdowns`. Nothing was changed after the result.

| Test | Series | Change | 95% range | Rank among placebo dates | Smallest drop it could see |
|---|---|---|---|---|---|
| A lockdown 2020 | NO2 (judged) | -55% | -64 to -44 | 1 of 692, p = 0.001 | -20% |
| A lockdown 2020 | O3 (should not fall) | -17% | -41 to +10 | p = 0.10 | -25% |
| B Badarpur 2018 | SO2 near minus far (judged) | -0.4% | -50 to +71 | p = 0.47 | -42% |
| B Badarpur 2018 | CO near minus far (should not change) | -2% | -23 to +21 | p = 0.47 | -19% |

- **A passes.** The method sees a real shutdown. Leaving out any one station gives -57% to -54%. It switched off nearly everything, so it names no single culprit.
- **B fails, and by the rule is called "could not have seen it".** The test could only see a drop of about 42%, and 15% was expected. This is not evidence that the plant was harmless.
- Described, not judged: lockdown PM2.5 -43% (range -71 to +3), PM10 -53%, CO -35%, SO2 -12%.
- Only about 13 to 16 placebo windows do not overlap, so the small p values overstate the certainty.
- The before period of test B has three stations within 10 km of the plant.
