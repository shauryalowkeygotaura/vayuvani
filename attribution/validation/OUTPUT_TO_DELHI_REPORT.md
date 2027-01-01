# Does Delhi's air get worse when Jharli produces more and the wind blows from there? NOT DETECTED

Rules were committed in OUTPUT_TO_DELHI_RULES.md before output met any ground reading. Scored once, 1 January 2027.

**No extra SO2 was found in Delhi. For PM2.5 the question cannot be answered this way: the test could only see an effect many times larger than is plausible.** This does not show that the stations are harmless to Delhi.

## Result

2,922 days, October 2018 to 16 December 2026, 30 Delhi stations. Unit: ug/m3 on a day spent wholly in the site's air, at usual output, against none. Corrected for imperfect wind (see the rules). Brackets: 95% interval.

| | Delhi mean | City median (estimate 1) | Between stations, same day (estimate 2) | Could be seen (1 / 2) |
|---|---|---|---|---|
| **SO2 (main test: city)** | 13 | **-2.2 (-6.2 to 1.2)** | -1.9 (-9.7 to 7.5) | 6.8 / 17 |
| NO2 | 44 | 3.8 (-10 to 17) | 5.1 (-20 to 23) | 24 / 31 |
| PM2.5 | 106 | -85 (-185 to -9) | 27 (-24 to 87) | 128 / 71 |

Checks for the main test. Needed for a pass: all five.

| | Needed | Got |
|---|---|---|
| Interval above 0 | yes | no |
| Shifted dates beaten | 95% | 17% |
| Other plants' output beaten | 95% | 4 of 19 |
| False sites beaten | 10 of 11 | 3 |
| Output three days later not above 0 | yes | yes |

**FAIL: not detected.** It stays near or below zero with any one year left out (-2.4 to 0.0 before correction). No other series passed.

## Upper limits

- **SO2, by the rule:** no more than 1.2 ug/m3 on a wholly downwind day. **Use 7.5 instead**, from estimate 2 (chosen after the result, because it is the safer one). The city method is less trustworthy than its interval suggests: it gives PM2.5 a *negative* effect that excludes zero, which is not physically possible, and several false sites score as far from zero as real effects would.
- **PM2.5:** no more than about 87 ug/m3 on a wholly downwind day, or about 3 ug/m3 averaged over all days. This is too loose to be useful. Directly emitted PM2.5 from the site is probably a few ug/m3 on such a day (own arithmetic).
- These limits cover what ground monitors recorded from air that arrived within 12 hours. They are not limits on what the stations emit, or on their whole effect.

## Two findings that matter more than the limits

1. **Jharli is seldom upwind of Delhi in the smog season.** Share of station-hours in air that had passed within 15 km of the site in the last 12 hours: December 0.3%, January 0.6%, November 0.8%, February 0.9%; October 3%; June to August 7 to 10%. Winter wind is mostly west-north-west, and Delhi's weather balloons agree. So a *direct* plume from Jharli cannot be a main cause of Delhi's winter smog. Slow, roundabout sulphate is not covered by this.
2. **Ground monitors near the site do not see it either** (exploratory, run after the result). At Charkhi Dadri, about 14 km away, SO2 is no higher when the air comes from the site: -0.8 (-2.4 to 0.4) ug/m3, against a mean of 8. Either the plume from tall chimneys passes overhead or the monitor cannot show it. So "not detected in Delhi" is weak evidence about the stations. At Bahadurgarh, on the way to Delhi, SO2 is 2.7 (0.4 to 5.4) higher, but that is one of nine such comparisons and its link with output includes zero. It is a lead, not a finding. The satellite does see the plume from above (PLUME_REPORT_3.md).

## What VayuVani may say

- "Jharli is rarely upwind of Delhi in the smog season: under 1% of the time from November to February, counting air that arrives within 12 hours."
- "On days when the wind does come from there, we found no extra SO2 at Delhi's monitors when the stations produced more. Our test would miss an effect under about 7 ug/m3."
- "We cannot say how much these stations add to Delhi's PM2.5."

## What it may not say

- That the stations do, or do not, raise Delhi's PM2.5, or any share of it.
- That coal power does not matter for Delhi. This is one site, and only air that arrives within 12 hours. **PM2.5 that forms from SO2 takes hours to days and comes by longer routes. This test misses most of it**, and that may be the larger part.
- The PM2.5 minus 85 figure, as anything but a sign of the method's weakness.

## What the design removes, and what it does not

Cold still days that raise demand and pollution together act on every wind direction, so they sit in output by itself; estimate 2 compares stations within one day and takes out the whole day. Not removed: anything that changes with output only when the wind is from Jharli.

Other limits: a day's output is one number, so hours cannot be matched. ERA5 wind at 100 m stands in for plume height. One Jharli station has SO2 scrubbers (completion announced November 2020), so the SO2 per unit of output changed during the test; each station alone also showed no rise. 181 days lack mixing height and are left out of estimate 1. Portal reports are missing from 19 March to 31 May 2020. Official SO2 monitors are not checked here against better instruments.

A better test would follow sulphate itself, or use an air chemistry model with the real daily output.

## Data

- Ground: CPCB 24-hour means, collected at github.com/Vonter/india-cpcb-aqi (ODbL: credit and share-alike; not copied here). Checked against the repo's hourly file at Anand Vihar for winter 2018-19: same days, median difference 0.0 for PM2.5.
- Output: National Power Portal daily report; March to September added in reference/npp_generation_mar_sep.csv.gz. Days agree with the portal's own running total, except 0 to 3 a year at each station.
- Weather: ERA5 from Open-Meteo. Balloons: NOAA IGRA, New Delhi.
- All numbers: reference/output_to_delhi.json.

## Repeat it

    python -m attribution.validation.downwind fetch ROOT META     (META: season/meta.json, for station positions)
    python -m attribution.validation.downwind power ROOT
    python -m attribution.validation.downwind score ROOT OUT.json
    python -m attribution.validation.downwind_near ROOT
