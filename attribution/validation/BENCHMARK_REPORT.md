# Benchmark: every method, the same answer keys, all scores

Trained on Rai 2020 only (IIT Delhi Xact PMF). Rai is scored on held-out weeks; the other keys were never seen in training. Inputs are routine CPCB hourly data at the nearest stations (no XRF, no VOC instrument). Sel. = abstaining system, calls only at confidence >= 0.95; precision is class-balanced; coverage is the class-weighted share of hours called.

## biomass_burning

| Answer key | Method | Hours (up) | AUC | BalAcc (all hours) | Sel. precision | Sel. coverage |
|---|---|---|---|---|---|---|
| Rai 2020 IITD (held-out weeks) | Ratio rule (l_co_pm) | 803 (256) | 0.60 | 59.3% | n/a | n/a |
| Rai 2020 IITD (held-out weeks) | Logistic regression | 803 (256) | 0.91 | 82.6% | 97.5% | 40.2% |
| Rai 2020 IITD (held-out weeks) | Random forest | 803 (256) | 0.93 | 86.1% | 98.9% | 17.0% |
| Rai 2020 IITD (held-out weeks) | Gradient boosting | 803 (256) | 0.92 | 83.3% | 90.8% | 69.7% |
| Wang 2020 IITD (unseen) | Ratio rule (l_co_pm) | 841 (330) | 0.60 | 57.4% | n/a | n/a |
| Wang 2020 IITD (unseen) | Logistic regression | 841 (330) | 0.95 | 85.9% | 100.0% | 32.4% |
| Wang 2020 IITD (unseen) | Random forest | 841 (330) | 0.94 | 82.2% | 99.4% | 23.3% |
| Wang 2020 IITD (unseen) | Gradient boosting | 841 (330) | 0.91 | 78.3% | 84.6% | 76.4% |
| ASAP-Delhi IITD (unseen) | Ratio rule (l_co_pm) | 327 (121) | 0.53 | 50.7% | n/a | n/a |
| ASAP-Delhi IITD (unseen) | Logistic regression | 327 (121) | 0.79 | 70.4% | 88.4% | 22.3% |
| ASAP-Delhi IITD (unseen) | Random forest | 327 (121) | 0.79 | 73.4% | 94.9% | 12.8% |
| ASAP-Delhi IITD (unseen) | Gradient boosting | 327 (121) | 0.81 | 73.2% | 80.6% | 67.5% |
| Wang 2020 MRIU Faridabad (unseen) | Ratio rule (l_co_pm) | 407 (58) | 0.63 | 56.1% | n/a | n/a |
| Wang 2020 MRIU Faridabad (unseen) | Logistic regression | 407 (58) | 0.97 | 89.1% | 99.3% | 42.3% |
| Wang 2020 MRIU Faridabad (unseen) | Random forest | 407 (58) | 0.97 | 87.9% | 100.0% | 24.4% |
| Wang 2020 MRIU Faridabad (unseen) | Gradient boosting | 407 (58) | 0.96 | 88.5% | 94.0% | 81.6% |

## traffic

| Answer key | Method | Hours (up) | AUC | BalAcc (all hours) | Sel. precision | Sel. coverage |
|---|---|---|---|---|---|---|
| Rai 2020 IITD (held-out weeks) | Ratio rule (l_no2_pm) | 901 (360) | 0.36 | 37.6% | n/a | n/a |
| Rai 2020 IITD (held-out weeks) | Logistic regression | 901 (360) | 0.86 | 78.8% | 97.0% | 24.8% |
| Rai 2020 IITD (held-out weeks) | Random forest | 901 (360) | 0.85 | 79.9% | 95.7% | 9.8% |
| Rai 2020 IITD (held-out weeks) | Gradient boosting | 901 (360) | 0.84 | 78.2% | 85.3% | 65.6% |
| Wang 2020 IITD (unseen) | Ratio rule (l_no2_pm) | 889 (386) | 0.37 | 40.7% | n/a | n/a |
| Wang 2020 IITD (unseen) | Logistic regression | 889 (386) | 0.90 | 83.0% | 99.1% | 13.8% |
| Wang 2020 IITD (unseen) | Random forest | 889 (386) | 0.91 | 84.3% | 98.8% | 10.8% |
| Wang 2020 IITD (unseen) | Gradient boosting | 889 (386) | 0.89 | 82.5% | 88.1% | 76.5% |
| Wang 2020 MRIU Faridabad (unseen) | Ratio rule (l_no2_pm) | 443 (119) | 0.61 | 56.8% | n/a | n/a |
| Wang 2020 MRIU Faridabad (unseen) | Logistic regression | 443 (119) | 0.79 | 71.8% | 80.5% | 41.2% |
| Wang 2020 MRIU Faridabad (unseen) | Random forest | 443 (119) | 0.81 | 74.5% | 95.1% | 6.3% |
| Wang 2020 MRIU Faridabad (unseen) | Gradient boosting | 443 (119) | 0.80 | 72.6% | 78.9% | 73.5% |

Read it right: the ratio rule has no confidence, so it has no selective row. AUC and BalAcc score every clear hour; the selective columns score only the hours a method is willing to call. Unseen keys use different instruments (VOC PTR-MS, high-res PMF), so their factor definitions do not match Rai's exactly (ASAP puts waste burning in a chloride factor).