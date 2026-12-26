# PM2.5 forecast, scored on Oct-Nov 2025

Generated 2026-12-26 by `python -m attribution.validation.forecast_eval`, using the shipped `publish/forecast.predict`. Daily station means (IST days with 16+ measured hours), ug/m3.

| Days ahead | Station-days (days) | Our error | Same as last day | Raw CAMS | Raw CAMS bias | Our category right | Same as last day right | Gain over last day (95% CI) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2,302 (56) | **37.7** | 39.7 | 77.4 | -71.2 | 65% | 63% | 0.9 (-4.6 to 6.5) |
| 2 | 2,224 (55) | **45.4** | 51.3 | 79.5 | -73.4 | 59% | 52% | 4.6 (-2.2 to 11.7) |
| 3 | 2,212 (55) | **47.9** | 54.3 | 77.5 | -71.6 | 56% | 51% | 3.7 (-3.5 to 11.5) |
| 4 | 2,197 (55) | **49.2** | 53.3 | 76.0 | -70.0 | 52% | 47% | 4.2 (-3.0 to 11.1) |

Error is the mean absolute error. The interval resamples whole days, because stations share weather.

Published range (10th to 90th percentile of measured / forecast): 1 days 0.71 to 1.47; 2 days 0.65 to 1.62; 3 days 0.64 to 1.66; 4 days 0.62 to 1.72. Copied into `SPREAD` in `publish/forecast.py`.

## Read this before quoting it

- **No gain is proven: every interval includes zero.** The average error is lower at each lead, but one season is too short to show it is not luck.
- The CAMS values are the archived past series, which is closer to the truth than a forecast issued days ahead. Live errors will be larger. The live record is `live_score` in `public/data/forecast.json`.
- One season, Oct-Nov 2025, including Diwali. Half-and-half weights were chosen among six simple recipes on this same season, so the gain is slightly flattered.
