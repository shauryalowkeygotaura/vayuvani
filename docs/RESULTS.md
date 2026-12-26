# Results

Every number links to the report that produced it. Checked 26 Dec 2026.

## What holds up

- **Diwali 2025, measured:** PM2.5 went from 126.6 on a usual night to 649.1 ug/m3, higher at 50 of 51 stations. Kaun flagged a spike at 49 of 53. ([SEASON_REPORT](../attribution/validation/SEASON_REPORT.md))
- **"Traffic factor is up" calls near IIT Delhi:** 84 of 86 and 84 of 84 right on two answer keys. ([paper](PAPER.md))
- **Local spikes:** 272 of 2,596 spikes (10%) in Oct-Nov 2025 had no matching spike at any station within 10 km.

## What does not

- **Naming the source of a spike is unproven.** Stations under 3 km apart agreed 34% of the time, no better than distant pairs. ([BLIND_REPORT](../attribution/validation/BLIND_REPORT.md))
- **Traffic calls fail away from the training site:** 75 of 127 right in Faridabad.
- **Burning calls mostly say the air is dirty.** PM2.5 alone ranks burning hours almost as well.
- **Farm-fire smoke:** the rule never fired in 2,594 spikes because it needs wind that Delhi's surface rarely has in a spike. Our 0% cannot be compared with CSE's 4.9%.
- **PM2.5 outlook:** 37.7 against 39.7 ug/m3 average error one day ahead for "same as the last day". Not a proven gain. ([FORECAST_REPORT](../attribution/validation/FORECAST_REPORT.md))
- **Kanpur:** the model did not pass its transfer rule. ([KANPUR_REPORT](../attribution/validation/KANPUR_REPORT.md))

## Not tested

- Agreement with DSS. There is no public DSS data, and it was suspended in late 2025. No claim of beating it.
- Any season other than winter.
