# Shutdown test: rules fixed before the result

Question: when a suspected source was switched off, did the air change by more than it does on ordinary dates?
Events: [shutdown_events.csv](reference/shutdown_events.csv). Dates came from search summaries of the linked pages, not a full read of each order. Blank end means none, or not confirmed.

What had been looked at when this was written: event dates, station names and hourly row counts. No pollution values around either date. The lockdown is not a blind test: LOCKDOWN_REPORT.md and many papers already say NO2 fell. It is here to show the method can see a real shutdown. Badarpur is the real test.

## The main trap

Most bans here are switched on *because* the air is already bad (`pollution_triggered = yes`). Bad spells end by themselves, so air "improves" after GRAP even if GRAP does nothing. The wind that clears the air also ends the ban, so a before/after of revocation is biased too. Diwali, stubble smoke and several bans also fall in the same fortnight. **No GRAP, truck, kiln, construction or 2021 power-plant event is tested here.** Only events whose date was not set by that day's air are used. Odd-even is left out: 12 to 16 days, and in 2019 inside the smoke season.

## Data

CPCB hourly station file (Mar 2018 to Mar/Apr 2020), IST days with at least 18 hours. Weather: Open-Meteo archive, one point (28.61, 77.21), daily means of temperature, humidity, wind speed, wind u and v, and rain.

Series are natural logs of daily station means. Weather control: least squares on temperature, temperature squared, humidity, log wind speed, u, v, log(1+rain), yesterday's wind speed and two yearly harmonics. It is fitted without the event's own before and after windows, and never on days from 16 Mar 2020 on. Effect = mean residual after minus mean residual before, given as a percent.

## Test A, lockdown (method check)

- Before: 17 Feb to 15 Mar 2020. Skipped: 16 to 22 Mar. After: 23 Mar to 12 Apr.
- Primary: Delhi median of station **NO2**, expected down at least 30%. Should not fall: **O3**.
- No clean comparison city exists, because all India locked down. Comparison is Delhi itself on other dates. It switched off nearly everything, so it cannot name one culprit.
- PM2.5, PM10, SO2 and CO are described, not judged.

## Test B, Badarpur closure (15 Oct 2018)

- Before: 17 Sep to 14 Oct. Skipped: 15 Oct. After: 16 to 31 Oct, stopping before the 1 Nov bans and Diwali.
- Primary: **SO2**, mean log of stations within 10 km of the plant (28.506, 77.307) minus mean log of Delhi stations at least 18 km away, expected down at least 15%. City-wide weather, smoke and season hit both groups, so they mostly cancel.
- Should not change: the same difference for **CO**, which a coal plant emits little of.
- NO2 and PM2.5 differences are described, not judged.
- Weak points known now: the plant's output just before closure is unknown, and a tall stack can pass over nearby stations.

## Placebos and uncertainty

The same calculation, weather fit included, runs at every other start date whose windows have data on 75% of days and do not touch the event's after window or any day from 16 Mar 2020. Rank p = (1 + placebos at or below the real effect) / (1 + placebos). Neighbouring placebos overlap, so the count of non-overlapping ones is printed too. The 95% range is the real effect minus the 97.5th and 2.5th placebo percentiles. Smallest visible drop = the 2.5th placebo percentile.

## Pass or fail

Pass needs all four: expected size reached, p at most 0.025 (two primaries), still negative with each station left out in turn, and the should-not-change gas not falling with p at most 0.05. Anything else is a fail. If the smallest visible drop is bigger than the expected size, a fail is called "could not have seen it", not "no effect". One run; a change after the result is listed as a change.
