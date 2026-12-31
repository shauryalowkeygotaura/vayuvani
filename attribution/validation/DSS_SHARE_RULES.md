# Pass rule: does DSS's "Delhi share" follow the monitors?

Written 2026-12-31 and committed before any PM2.5 reading or wind for these days was downloaded.
Only station positions and whether three archive files exist had been looked at. Results go in DSS_SHARE_REPORT.md, pass or fail.

**Question.** On days when DSS says more of Delhi's PM2.5 is Delhi's own, is the city also dirtier relative to the air arriving from upwind?

## Data
- DSS: `reference/dss_delhi_share.csv`, 148 days (2 Oct 2021 to 26 Feb 2022), day-1 forecasts read from the DSS paper's Figure 7. The eight web page values are not scored.
- PM2.5: OpenAQ archive, the 54 stations the repo already uses. A station-day needs 18 hours.
- Wind (100 m) and boundary layer height: Open-Meteo archive at 28.6315 N, 77.2167 E.

## Measure, one per IST calendar day
- **Core:** stations within 10 km of that point. At least 5 needed.
- **Edge:** the 12 stations 20 km or more away.
- **Upwind:** edge stations within 45 degrees of where the day's mean 100 m wind comes from. At least 1 needed.
- **Dropped days:** mean 100 m wind under 2 m/s, or steadiness (vector mean over scalar mean) under 0.5.
- **Increment** = (core median - upwind median) / core median. Negative values stay.

## Positive control, checked first
On usable days with wind from 270 to 360 degrees, the median of the Noida and Greater Noida stations must exceed the upwind median on more than half the days, with the lower end of the 95% weekly-block interval above half.
If it fails, stop. The ruler is broken, DSS is untested, and the main number is not computed.

## Main statistic
Spearman partial correlation of DSS share and increment, controlling for wind speed, mixing height and which panel (autumn or winter) the day is in.

**Pass, all four:**
1. At least 0.3.
2. 95% interval above 0 (7-day blocks, 5,000 draws).
3. Beats 95% of 51 placebos: the DSS series slid by 5 to 55 days, wrapping inside its own panel.
4. Above 0 in each panel on its own.

**Fail:** the whole interval is under 0.3. **Anything else is inconclusive.** Fewer than 60 usable days: not scored.

## Reported beside it, cannot change the verdict
- The same number also controlling for core PM2.5, and with the increment in ug/m3.
- DSS slid by -3 to +3 days. A copy of the DSS page saved on 23 Jan 2022 fits the winter panel best about two days off, so the paper's dates may be shifted. If another slide does better that is a lead, not a pass.

## Known limits
- One winter, not the two the literature note asked for.
- Values are read from a picture (about 0.15 points of error) and are forecasts.
- Several edge stations lie inside Delhi's border and beside local sources. No station covers the south-west (Gurugram).
- DSS is a model that takes in monitor data, so agreement does not prove either right.

## Amendment 1 (2026-12-31, after download, before any PM2.5 value or score was seen)
The scorer found no usable day. For these months the archive holds about two samples an hour, and the repo's loader needs three.
Only sample counts were looked at. Changes:
- An hour counts with one sample.
- A station-day still needs 18 hours. If that leaves fewer than 60 usable days it is 12 hours, chosen on the day count alone. Under 60 again: not scored.

## Round 2 (2026-12-31, after round 1's control failed; DSS still not compared with any reading)
Round 1's upwind stations inside Delhi were dirty in every wind. One change, made on geography alone:
- **Edge:** stations outside Delhi's border, 20 to 70 km from the centre. This drops Narela, Alipur, Bawana and Najafgarh and adds Sonipat, Baghpat, Manesar, Dharuhera and Meerut, whose readings have not been looked at. Bahadurgarh, Ghaziabad, Greater Noida, Faridabad and Ballabgarh stay, and were seen in round 1.

Control, statistic, pass and fail rules are unchanged. This is the last attempt on these days: if the control fails again, DSS stays untested.
