# Stress tests (2026-12-14)

Every number below is a count. 'Elevated calls' are what a card shows (P >= cutoff); 'not-elevated calls' are P <= 1 - cutoff. CI = Wilson 95% interval, which treats hours as independent, so it is too narrow: the episode column says how many separate events the elevated calls fall in (a gap of 6 h or more starts a new episode). Training is Rai only unless the row says otherwise.

## biomass_burning

### 1. Feature ablation (logistic regression, cutoff 0.95)

**PM2.5 level only**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 803 (256) | 0.91 | 45/51 (88%) | 77%-94% | 18 | 18% | 198/199 (99%) | 97%-100% |
| Wang IITD | 841 (330) | 0.91 | 47/48 (98%) | 89%-100% | 16 | 14% | 193/195 (99%) | 96%-100% |
| ASAP IITD | 327 (121) | 0.78 | 25/32 (78%) | 61%-89% | 7 | 21% | 12/12 (100%) | 76%-100% |
| Wang MRIU | 407 (58) | 0.96 | 9/9 (100%) | 70%-100% | 3 | 16% | 171/171 (100%) | 98%-100% |

**PM only (levels + fine fractions)**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 803 (256) | 0.92 | 57/67 (85%) | 75%-92% | 26 | 22% | 212/213 (100%) | 97%-100% |
| Wang IITD | 841 (330) | 0.91 | 60/61 (98%) | 91%-100% | 15 | 18% | 190/191 (99%) | 97%-100% |
| ASAP IITD | 327 (121) | 0.78 | 31/40 (78%) | 62%-88% | 8 | 26% | 17/19 (89%) | 69%-97% |
| Wang MRIU | 407 (58) | 0.96 | 9/9 (100%) | 70%-100% | 3 | 16% | 157/157 (100%) | 98%-100% |

**Time only (hour of day, day of season)**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 803 (256) | 0.70 | 0/0 | n/a | 0 | 0% | 52/58 (90%) | 79%-95% |
| Wang IITD | 841 (330) | 0.84 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |
| ASAP IITD | 327 (121) | 0.74 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |
| Wang MRIU | 407 (58) | 0.87 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |

**Chemistry, no PM levels**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 803 (256) | 0.84 | 54/60 (90%) | 80%-95% | 17 | 21% | 77/82 (94%) | 87%-97% |
| Wang IITD | 841 (330) | 0.89 | 38/38 (100%) | 91%-100% | 13 | 12% | 58/59 (98%) | 91%-100% |
| ASAP IITD | 327 (121) | 0.76 | 18/26 (69%) | 50%-83% | 7 | 15% | 5/5 (100%) | 57%-100% |
| Wang MRIU | 407 (58) | 0.91 | 13/13 (100%) | 77%-100% | 4 | 22% | 35/35 (100%) | 90%-100% |

**All 12 features (shipped)**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 803 (256) | 0.91 | 81/90 (90%) | 82%-95% | 29 | 32% | 255/256 (100%) | 98%-100% |
| Wang IITD | 841 (330) | 0.95 | 79/79 (100%) | 95%-100% | 17 | 24% | 209/209 (100%) | 98%-100% |
| ASAP IITD | 327 (121) | 0.79 | 36/45 (80%) | 66%-89% | 10 | 30% | 20/21 (95%) | 77%-99% |
| Wang MRIU | 407 (58) | 0.97 | 18/20 (90%) | 70%-97% | 5 | 31% | 185/185 (100%) | 98%-100% |

## traffic

### 1. Feature ablation (logistic regression, cutoff 0.95)

**PM2.5 level only**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 901 (360) | 0.70 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |
| Wang IITD | 889 (386) | 0.67 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |
| Wang MRIU | 443 (119) | 0.83 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |

**PM only (levels + fine fractions)**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 901 (360) | 0.78 | 9/9 (100%) | 70%-100% | 6 | 2% | 26/27 (96%) | 82%-99% |
| Wang IITD | 889 (386) | 0.75 | 5/5 (100%) | 57%-100% | 2 | 1% | 6/6 (100%) | 61%-100% |
| Wang MRIU | 443 (119) | 0.80 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |

**Time only (hour of day, day of season)**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 901 (360) | 0.77 | 0/0 | n/a | 0 | 0% | 9/9 (100%) | 70%-100% |
| Wang IITD | 889 (386) | 0.79 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |
| Wang MRIU | 443 (119) | 0.60 | 0/0 | n/a | 0 | 0% | 0/0 | n/a |

**Chemistry, no PM levels**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 901 (360) | 0.81 | 29/32 (91%) | 76%-97% | 20 | 8% | 44/50 (88%) | 76%-94% |
| Wang IITD | 889 (386) | 0.88 | 27/27 (100%) | 88%-100% | 13 | 7% | 3/5 (60%) | 23%-88% |
| Wang MRIU | 443 (119) | 0.73 | 53/100 (53%) | 43%-62% | 20 | 45% | 2/2 (100%) | 34%-100% |

**All 12 features (shipped)**

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | 901 (360) | 0.86 | 84/86 (98%) | 92%-99% | 35 | 23% | 134/138 (97%) | 93%-99% |
| Wang IITD | 889 (386) | 0.90 | 84/84 (100%) | 96%-100% | 27 | 22% | 28/29 (97%) | 83%-99% |
| Wang MRIU | 443 (119) | 0.79 | 75/127 (59%) | 50%-67% | 21 | 63% | 11/11 (100%) | 74%-100% |

## 2. Unseen keys without Rai's hours

### biomass_burning

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Wang IITD, all hours | 841 (330) | 0.95 | 79/79 (100%) | 95%-100% | 17 | 24% | 209/209 (100%) | 98%-100% |
| Wang IITD, not in Rai rows | 554 (227) | 0.95 | 49/49 (100%) | 93%-100% | 17 | 22% | 126/126 (100%) | 97%-100% |
| Wang IITD, other days than Rai | 31 (21) | 0.99 | 15/15 (100%) | 80%-100% | 2 | 71% | 0/0 | n/a |
| ASAP IITD, all hours | 327 (121) | 0.79 | 36/45 (80%) | 66%-89% | 10 | 30% | 20/21 (95%) | 77%-99% |
| ASAP IITD, not in Rai rows | 227 (76) | 0.77 | 21/30 (70%) | 52%-83% | 10 | 28% | 16/16 (100%) | 81%-100% |
| ASAP IITD, other days than Rai | 30 (8) | 0.76 | 3/9 (33%) | 12%-65% | 3 | 38% | 0/0 | n/a |

### traffic

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Wang IITD, all hours | 889 (386) | 0.90 | 84/84 (100%) | 96%-100% | 27 | 22% | 28/29 (97%) | 83%-99% |
| Wang IITD, not in Rai rows | 534 (229) | 0.89 | 46/46 (100%) | 92%-100% | 24 | 20% | 16/16 (100%) | 81%-100% |
| Wang IITD, other days than Rai | 12 | one class only | | | | | | |

## 3. Train on 2018, test on Rai 2019

### biomass_burning

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai 2019, pooled 2018 keys, cutoff 0.95 | 393 (137) | 0.97 | 66/66 (100%) | 94%-100% | 10 | 48% | 122/122 (100%) | 97%-100% |
| Rai 2019, pooled 2018 keys, cutoff 0.85 | 393 (137) | 0.97 | 89/95 (94%) | 87%-97% | 14 | 65% | 166/167 (99%) | 97%-100% |
| Rai 2019, Rai 2018 only, cutoff 0.95 | 393 (137) | 0.90 | 0/0 | n/a | 0 | 0% | 125/127 (98%) | 94%-100% |
| Rai 2019, Rai 2018 only, cutoff 0.85 | 393 (137) | 0.90 | 12/12 (100%) | 76%-100% | 3 | 9% | 180/194 (93%) | 88%-96% |

### traffic

| Answer key | Hours (up) | AUC | Elevated calls right | 95% CI | Episodes | Recall of up hours | Not-elevated calls right | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Rai 2019, pooled 2018 keys, cutoff 0.95 | 418 (162) | 0.87 | 6/6 (100%) | 61%-100% | 4 | 4% | 79/81 (98%) | 91%-99% |
| Rai 2019, pooled 2018 keys, cutoff 0.85 | 418 (162) | 0.87 | 35/35 (100%) | 90%-100% | 9 | 22% | 163/185 (88%) | 83%-92% |
| Rai 2019, Rai 2018 only, cutoff 0.95 | 418 (162) | 0.87 | 7/7 (100%) | 65%-100% | 2 | 4% | 125/132 (95%) | 89%-97% |
| Rai 2019, Rai 2018 only, cutoff 0.85 | 418 (162) | 0.87 | 28/28 (100%) | 88%-100% | 10 | 17% | 192/227 (85%) | 79%-89% |

## 4. Calibration (cutoff 0.95)

| Source | Answer key | Model | Brier (lower is better) | ECE | Elevated calls right | 95% CI |
|---|---|---|---|---|---|---|
| biomass_burning | Rai IITD (held-out weeks) | Logistic regression | 0.112 | 0.047 | 81/90 (90%) | 82%-95% |
| biomass_burning | Wang IITD | Logistic regression | 0.087 | 0.041 | 79/79 (100%) | 95%-100% |
| biomass_burning | ASAP IITD | Logistic regression | 0.215 | 0.170 | 36/45 (80%) | 66%-89% |
| biomass_burning | Wang MRIU | Logistic regression | 0.068 | 0.099 | 18/20 (90%) | 70%-97% |
| traffic | Rai IITD (held-out weeks) | Logistic regression | 0.148 | 0.078 | 84/86 (98%) | 92%-99% |
| traffic | Wang IITD | Logistic regression | 0.124 | 0.063 | 84/84 (100%) | 96%-100% |
| traffic | Wang MRIU | Logistic regression | 0.279 | 0.298 | 75/127 (59%) | 50%-67% |
| biomass_burning | Rai IITD (held-out weeks) | Gradient boosting | 0.115 | 0.087 | 134/159 (84%) | 78%-89% |
| biomass_burning | Wang IITD | Gradient boosting | 0.155 | 0.143 | 151/169 (89%) | 84%-93% |
| biomass_burning | ASAP IITD | Gradient boosting | 0.212 | 0.185 | 67/92 (73%) | 63%-81% |
| biomass_burning | Wang MRIU | Gradient boosting | 0.060 | 0.054 | 41/51 (80%) | 68%-89% |
| traffic | Rai IITD (held-out weeks) | Gradient boosting | 0.168 | 0.139 | 180/194 (93%) | 88%-96% |
| traffic | Wang IITD | Gradient boosting | 0.141 | 0.117 | 250/282 (89%) | 84%-92% |
| traffic | Wang MRIU | Gradient boosting | 0.258 | 0.257 | 78/135 (58%) | 49%-66% |
| biomass_burning | Rai IITD (held-out weeks) | Gradient boosting + isotonic | 0.100 | 0.038 | 52/54 (96%) | 87%-99% |
| biomass_burning | Wang IITD | Gradient boosting + isotonic | 0.129 | 0.096 | 22/22 (100%) | 85%-100% |
| biomass_burning | ASAP IITD | Gradient boosting + isotonic | 0.178 | 0.092 | 15/17 (88%) | 66%-97% |
| biomass_burning | Wang MRIU | Gradient boosting + isotonic | 0.055 | 0.052 | 12/12 (100%) | 76%-100% |
| traffic | Rai IITD (held-out weeks) | Gradient boosting + isotonic | 0.147 | 0.048 | 67/67 (100%) | 95%-100% |
| traffic | Wang IITD | Gradient boosting + isotonic | 0.118 | 0.044 | 90/90 (100%) | 96%-100% |
| traffic | Wang MRIU | Gradient boosting + isotonic | 0.206 | 0.193 | 53/82 (65%) | 54%-74% |
