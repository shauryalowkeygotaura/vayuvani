# Does DSS's "Delhi share" follow the monitors? Not answered

Rules: [DSS_SHARE_RULES.md](DSS_SHARE_RULES.md), committed before any reading was scored. Run: `python -m attribution.validation.dss_share`.

**Verdict: DSS is untested. The measuring stick failed its own check first, so the comparison was never computed.**

## What was found
- **Daily shares exist.** 148 days, 2 Oct 2021 to 26 Feb 2022, were read from Figure 7 of the DSS paper. Their means are 34.6% and 33.8%; the paper prints 34.4% and 33.4%. All are day-1 forecasts, not analysis.
- **Usable days:** 62 of 148 (45 autumn, 17 winter), after amendment 1.
- **Positive control:** with wind from the west to north, Noida should be dirtier than the upwind edge on most days. It was on 21% of 48 days (95% interval 9% to 38%), and a median 18.6 ug/m3 cleaner.

## Why the control failed
Looked at afterwards, without DSS values. The north-west "upwind" stations are dirty places themselves. Median PM2.5 against the city core:

| Station | North-west wind | South-east wind |
|---|---|---|
| Bawana | +33 | +41 |
| Narela | +26 | +61 |
| Alipur | +16 | +23 |

They read high whichever way the wind blows, so this is not a wind-direction mistake. The south-east column rests on 6 to 8 days. All three lie inside Delhi, so they cannot stand for air arriving from outside.

## What can be claimed
- **Now:** nothing about DSS, for or against. "City minus upwind" from the stations VayuVani already uses is not a measure of Delhi's own pollution.
- **A pass would have allowed:** "On days DSS says more of the pollution is Delhi's own, monitors also show a bigger rise from the upwind edge to the city, in one winter." Not that the 34% is right, and nothing about a sector or a site.
- **A fail would have allowed:** "DSS's day-to-day Delhi share did not follow this measure in one winter." Not that DSS is wrong, since the measure is itself crude.

## Before trying again
- Use upwind stations outside Delhi (Sonipat, Panipat, Rohtak, Jhajjar side) and pass the same control first. The DSS values have not been compared with any reading, so these days are still a fair test.
- Settle the dates of the winter panel: a DSS page saved on 23 Jan 2022 fits it best about two days off.
- More winters: the live DSS page shows today's split and three forecast days, with no archive. Saving it once a day from now gives about 60 days by 1 March. Older winters: ask IITM, whose paper offers the output on request.
