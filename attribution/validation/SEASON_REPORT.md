# Oct-Nov 2025 backtest

Generated 2026-12-26 by `python -m attribution.validation.season`. Engine as shipped (kaun-0.2), not tuned to any number below.

- Data: 84,089 station-hours from 53 stations (OpenAQ archive: 4,277 daily files, 151 absent, 0 failed), ERA5 wind with station wind where measured, 9,187 FIRMS fire detections.
- Spikes attributed: **2,596** (medium 1,387, low 1,130, high 79 confidence).

## 1. Stubble smoke against CSE

- CSE's 2025 season figure: 4.9% of Delhi PM2.5.
- Kaun's transported-smoke share of spike excess: **0.0%** over 2,594 spikes.
- **This 0% is a dead test, not agreement.** The rule needs a mean surface wind of 2.0 m/s; only 2.1% of these spikes had one (95th percentile 1.4 m/s). Smoke can arrive aloft while the ground is calm, so this rule can hardly ever fire in a Delhi winter. The threshold was not changed to get closer to CSE. The fix is wind at 100 m or higher, tested under rules set in advance.
- Not like for like: CSE's is a share of all PM2.5 over the season. Ours is a share of the excess during spikes only, and it counts any upwind fire. It checks direction, not agreement.

## 2. Diwali night (20 Oct 2025)

Measured, no model: 19:00 to 08:00 IST against the median of the seven nights before, same stations (CO in mg/m3, the rest in ug/m3).

| Pollutant | Stations | Usual night | Diwali night | Stations higher |
|---|---|---|---|---|
| pm25 | 51 | 126.6 | 649.1 | 50 of 51 |
| pm10 | 51 | 293.5 | 865.8 | 47 of 51 |
| so2 | 44 | 33.3 | 75.1 | 38 of 44 |
| co | 49 | 2.0 | 1.5 | 9 of 49 |
| no2 | 52 | 119.7 | 91.6 | 11 of 52 |

Kaun flagged a spike at **49 of 53** stations that night. Top sources named: biomass burning 34, regional background 28, industry 6, secondary 5, traffic 1. The engine has no firecracker class, so the best answer available to it is burning.

## 3. Where the engine puts the spike excess

| Source | Share of spike excess |
|---|---|
| biomass burning | 32.9% |
| regional background | 22.2% |
| traffic | 14.7% |
| secondary | 11.8% |
| industry | 9.3% |
| dust | 9.1% |

The source split is not validated across Delhi (`BLIND_REPORT.md`, `STRESS_REPORT.md`). This table describes the engine; it is not evidence for it.

## 4. Spikes a 10 km grid cannot place

272 of 2,596 spikes (10%) were mostly local and had no spike within two hours at any station inside 10 km. This does not show DSS missed them: there is no DSS data to check.

## 5. Not run

- Agreement with DSS: no public data, and the system was suspended in late 2025.
- Whether the named local source was right (1,438 spikes name one): needs labelled spikes.
