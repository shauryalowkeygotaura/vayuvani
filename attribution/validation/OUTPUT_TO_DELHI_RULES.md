# Jharli output and Delhi's ground-level air: rules fixed before the result

Written 1 January 2027, before output on its true dates met any ground reading. Seen so far: data coverage, wind, and the simulation below, which only uses output moved to wrong dates.

**Question.** On days when the wind carries air from the Jharli stations (28.49, 76.36; 78 km west-south-west) to Delhi, is Delhi's air worse when they produce more? The number is the slope of **output x exposure**, in ug/m3: a day spent wholly in the site's air at usual output, against the same day with the stations off, if the effect grows in step with output.

## Main outcome: SO2, not PM2.5. Chosen from the simulation

300 runs with wrong-date output, 2,922 days, made-up plume passed through a wrong wind. "Detectable" = 2.8 standard errors, divided by the part of a made-up effect that is recovered.

| | Mean | City: detectable on a wholly downwind day | City: on average over all days | Between stations: downwind day | Between stations: average |
|---|---|---|---|---|---|
| **SO2** | 13.1 | **6.8** | 0.24 | 16.9 | 0.60 |
| NO2 | 43.8 | 24 | 0.85 | 31 | 1.1 |
| PM2.5 | 106 | 128 | 4.5 | 71 | 2.5 |

Rough size to expect (own arithmetic, typical emission factors, mixed through 1 km at 6 m/s, 20 km wide): SO2 up to about 26 with no scrubbing, NO2 about 6, directly emitted PM2.5 a few ug/m3. So:
- SO2 can be tested. One station has scrubbers (completion announced November 2020), so the true figure should be well under 26.
- **NO2 and PM2.5 cannot be detected at a plausible size.** They get an upper limit only, never a pass. Published coal figures are season averages over many plants with secondary particles included, so they are not the same quantity. For scale: IIT Kanpur calculated about 35 ug/m3 from a 90% SO2 cut at 13 plants (see vayu-literature); on average days this test sees 2.5 to 4.5 from one site, and only air that arrives within 12 hours.

## Data

- **Days:** 1 October 2018 to 16 December 2026, all months, where both Jharli stations have an output figure (National Power Portal; no reports 19 March to 31 May 2020). All months, because the wind seldom comes from Jharli in winter (under 1% of station-hours, November to February).
- **Ground:** CPCB 24-hour means (github.com/Vonter/india-cpcb-aqi, ODbL), the 30 Delhi stations with a known position and both SO2 and PM2.5 on 90% of days. City value: the median station.
- **Wind: ERA5 at 100 m, hourly, speed x 1.25, direction unchanged.** The plume travels some 300 to 600 m up, and 100 m is the highest wind offered for all years. Delhi balloons 250 to 650 m up show 1.15 to 1.31 times the speed and a median turn of -8 to +11 degrees, with opposite signs at dawn and dusk. The 10 m wind is not used.
- **Exposure:** each hour's air at each station is walked back 12 hours; the share of the day's 24 hours that passed within 15 km of the site.

## Two estimates

1. **City (the main test).** Daily median station. Controls: exposure, output, log wind speed, wind u and v, temperature and its square, humidity, rain, log mixing height, each calendar month of each year, weekday. Also exposure x temperature, x log wind speed and x year. Days without mixing height are left out.
2. **Between stations (support).** Stations in the path against stations out of it on the **same day**. Each day's city mean, each station-month and each station-by-wind-direction mean are taken out, plus the same exposure products.

## What this removes, and what it cannot

- Cold still days raise demand, output and pollution together. That raises the air on every wind direction alike, so it sits in "output" and the controls, not in output x exposure. Estimate 2 takes out the whole day.
- It cannot remove something that rises with output **only when the wind is from Jharli**: industry on the same path, or a kind of weather special to that wind that the exposure products miss.
- Wrong wind shrinks the effect (77% recovered in estimate 1, 38% in estimate 2 in simulation). Raw and corrected figures are both given; limits use the corrected one.
- Sulphate forms over hours to days and travels further. Most of it is missed. **A gas result is never a PM2.5 result.**

## Pass rule (SO2, city), all needed

1. 95% interval above 0 (2,000 draws of 14-day blocks).
2. Slope above 95% of 1,000 outputs slid by 20 or more days within their own year.
3. Partial correlation above that of 95% of the other plants' output (at least 19).
4. Above at least 10 of 11 false sites: Jharli turned round Delhi in steps of 30 degrees. This includes the opposite side. Some lie near real plants (Panipat, Dadri), so it is a hard test.
5. Output three days later, added beside same-day output, must not itself be above 0 (interval).

All but one is a fail. If the interval includes 0, the answer is "not detected, and no more than X", X being the corrected top of the interval. X is called useful only if it is below 26 (SO2). The same numbers are printed for every series. Each year left out, and each station alone, are described, not judged. Scored once.
