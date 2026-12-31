# Results

Every number links to the report that produced it. Checked 26 Dec 2026.

## What holds up

- **Diwali 2025, measured:** PM2.5 went from 126.6 on a usual night to 649.1 ug/m3, higher at 50 of 51 stations. Kaun flagged a spike at 49 of 53. ([SEASON_REPORT](../attribution/validation/SEASON_REPORT.md))
- **"Traffic factor is up" calls near IIT Delhi:** 84 of 86 and 84 of 84 right on two answer keys. ([paper](PAPER.md))
- **Local spikes:** 272 of 2,596 spikes (10%) in Oct-Nov 2025 had no matching spike at any station within 10 km.

- **Places that keep burning, by coordinates:** 23 of 28 burned again the next year, against 7% of random spots nearby. ([SITES_REPORT](../attribution/validation/SITES_REPORT.md))
- **Open fires placed to about 20 m:** 40 of 40 pins looked like fires in a blind check, 0 of 20 decoys. Passed on the third design, after two failed. ([PINS_REPORT](../attribution/validation/PINS_REPORT.md))
- **Farm smoke, more or less than usual:** correlation 0.56 with SAFAR on 14 days of 2021 and 2022, ahead of 96% of placebos. A small test. ([SMOKE_REPORT](../attribution/validation/SMOKE_REPORT.md))

## What does not

- **Tying a reading to one named site fails.** Nine months of data would show a 20 ug/m3 plume 89% of the time. No listed factory, power plant, landfill or burning place showed one. SO2 gave the same answer.

- **Naming the source of a spike is unproven.** Stations under 3 km apart agreed 34% of the time, no better than distant pairs. ([BLIND_REPORT](../attribution/validation/BLIND_REPORT.md))
- **Traffic calls fail away from the training site:** 75 of 127 right in Faridabad.
- **Burning calls mostly say the air is dirty.** PM2.5 alone ranks burning hours almost as well.
- **Farm-fire smoke, yes or no:** right on 11 of 17 flagged days, so it is not published. The older surface-wind rule never fired in 2,594 spikes because it needs wind that Delhi's surface rarely has in a spike. Our 0% cannot be compared with CSE's 4.9%.
- **PM2.5 outlook:** 37.7 against 39.7 ug/m3 average error one day ahead for "same as the last day". Not a proven gain. ([FORECAST_REPORT](../attribution/validation/FORECAST_REPORT.md))
- **Kanpur:** the model did not pass its transfer rule. ([KANPUR_REPORT](../attribution/validation/KANPUR_REPORT.md))

## Not tested

- Beating DSS. The farm-smoke ranking follows its printed daily shares (0.69 on 48 days), which is agreement with a model, not proof.
- Whether DSS's daily Delhi share is right. On 61 days of 2021-22 it showed no link to the rise in PM2.5 from the upwind edge to the city (0.05, interval -0.25 to 0.30), but the test was too small to rule one out. ([DSS_SHARE_REPORT](../attribution/validation/DSS_SHARE_REPORT.md))
- Any season other than winter.
