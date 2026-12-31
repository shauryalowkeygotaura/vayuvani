# Does DSS's "Delhi share" follow the monitors? No link found, on 61 days

Rules: [DSS_SHARE_RULES.md](DSS_SHARE_RULES.md). Each round's rule was committed before that round was scored.
Run: `python -m attribution.validation.dss_share fetch <season/meta.json>`, then without arguments.

**Verdict: inconclusive, close to a fail. Correlation 0.05 (needs 0.3), 95% interval -0.25 to 0.30.** The rule calls it a fail only if the whole interval is under 0.3; it touches it.

## DSS values
- 148 days, 2 Oct 2021 to 26 Feb 2022, read from Figure 7 of the DSS paper. No daily table was found. Means read 34.6% and 33.8%; the paper prints 34.4% and 33.4%.
- All are day-1 forecasts, not analysis.

## Round 2 (stations outside Delhi as upwind): scored

| Check | Result | Needed |
|---|---|---|
| Usable days | 61 (45 autumn, 16 winter) | 60 |
| Control: Noida dirtier than upwind in west to north wind | 87% of 47 days (76% to 97%) | over half |
| Correlation, wind and mixing height held fixed | 0.05 (-0.25 to 0.30) | 0.3, interval above 0 |
| Placebos beaten | 63% of 51 | 95% |
| Autumn / winter alone | 0.04 / -0.13 | both above 0 |

- The city was dirtier than the upwind edge on 84% of days, by a median 22% of the city's level. This is not Delhi's true share.
- Beside it, no weight on the verdict: 0.18 also holding PM2.5 fixed, -0.04 in ug/m3, 0.08 with nothing held fixed. Sliding DSS by up to 3 days gave -0.08 to 0.23, so a small date error does not hide a pass.

## Round 1 (edge stations the repo already used): control failed, DSS not scored
Noida was dirtier than "upwind" on only 21% of 48 days. Bawana, Narela and Alipur read above the city core in north-west wind (+33, +26, +16 ug/m3) and in south-east wind (+41, +61, +23, on 6 to 8 days). They are dirty places inside Delhi, not clean upwind air.

## What can be claimed
- **Now:** "In autumn and winter 2021-22 we found no sign that DSS's daily Delhi share follows the rise in PM2.5 from the upwind edge to the city, on 61 days. The test was too small to rule out a modest link."
- **Not:** that DSS is wrong. The measure is crude, the shares are forecasts, and DSS may be right on the season's average while missing the daily order.
- **A pass would have allowed:** "DSS ranks days the way monitors do, in one winter." Not that 34% is right, and nothing about a sector or a site.
- **A clear fail would have allowed:** "DSS's daily Delhi share did not follow this measure in one winter."

## Limits
- One season, 16 winter days. The archive has about two samples an hour then, and a third of the station-day files do not exist.
- Round 2 was designed after seeing round 1's control fail. DSS had not been compared with any reading at that point.
- A DSS page saved on 23 Jan 2022 fits the winter panel best about two days off, so the paper's winter dates are not certain.

## To settle it
Save the live DSS page once a day: it shows today's split and three forecast days, with no archive of the split. About 40% of days were usable here, so 60 usable days takes about 150 days, and the 170 the literature note asks for takes about three winters. Asking IITM is faster: the paper offers model output on request.
