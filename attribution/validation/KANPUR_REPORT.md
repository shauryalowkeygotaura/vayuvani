# Average-mix baseline, Kanpur, and black carbon (protocol frozen 2026-12-20, see kanpur.py)

Kanpur data: Chakraborty et al. 2026, Zenodo 24308604, CC BY 4.0 (hourly means computed here). 12 days of one winter at one site, so every Kanpur number is a small-sample result.

## 1a. Elevated calls against "always say elevated" (1.5x, absolute label)

| Source | Answer key | Always say elevated | Kaun's elevated calls | Episodes | Episode CI |
|---|---|---|---|---|---|
| biomass_burning | Rai IITD (held-out weeks) | 256/803 (32%) | 81/90 (90%) | 29 | 74%-96% |
| biomass_burning | Wang IITD | 330/841 (39%) | 79/79 (100%) | 17 | 82%-100% |
| biomass_burning | ASAP IITD | 121/327 (37%) | 36/45 (80%) | 10 | 49%-94% |
| biomass_burning | Wang MRIU | 58/407 (14%) | 18/20 (90%) | 5 | 38%-96% |
| traffic | Rai IITD (held-out weeks) | 360/901 (40%) | 84/86 (98%) | 35 | 85%-99% |
| traffic | Wang IITD | 386/889 (43%) | 84/84 (100%) | 27 | 88%-100% |
| traffic | Wang MRIU | 119/443 (27%) | 75/127 (59%) | 21 | 37%-76% |

## 1b. Predicting the share, against the average mix (mean absolute error, lower is better)

| Source | Key | Inputs | Hours | Mean share | Model | Average mix | Median mix | Average minus model (95% CI) | Beats average mix |
|---|---|---|---|---|---|---|---|---|---|
| biomass_burning | Rai IITD (held-out weeks) | Full (12 shipped) | 1083 | 0.063 | 0.0274 | 0.0314 | 0.0309 | +0.0040 (+0.0020 to +0.0062) | yes |
| biomass_burning | Wang IITD | Full (12 shipped) | 1015 | 0.320 | 0.1236 | 0.2016 | 0.2094 | +0.0780 (+0.0636 to +0.0916) | yes |
| biomass_burning | ASAP IITD | Full (12 shipped) | 397 | 0.176 | 0.1098 | 0.0964 | 0.0955 | -0.0134 (-0.0290 to +0.0006) | no |
| biomass_burning | Wang MRIU | Full (12 shipped) | 522 | 0.273 | 0.0765 | 0.1059 | 0.1056 | +0.0294 (+0.0154 to +0.0420) | yes |
| biomass_burning | Kanpur elemental | PM2.5 + gases | 172 | 0.165 | 0.0371 | 0.0367 | 0.0364 | -0.0004 (-0.0044 to +0.0033) | no |
| biomass_burning | Kanpur elemental | PM2.5 + gases + BC | 172 | 0.165 | 0.0370 | 0.0367 | 0.0364 | -0.0003 (-0.0039 to +0.0031) | no |
| biomass_burning | Kanpur organic | PM2.5 + gases | 195 | 0.242 | 0.0872 | 0.1271 | 0.1168 | +0.0399 (+0.0325 to +0.0477) | yes |
| biomass_burning | Kanpur organic | PM2.5 + gases + BC | 195 | 0.242 | 0.0875 | 0.1271 | 0.1168 | +0.0396 (+0.0292 to +0.0508) | yes |
| traffic | Rai IITD (held-out weeks) | Full (12 shipped) | 1083 | 0.161 | 0.0785 | 0.0930 | 0.0899 | +0.0144 (+0.0077 to +0.0213) | yes |
| traffic | Wang IITD | Full (12 shipped) | 1015 | 0.480 | 0.1540 | 0.1649 | 0.1647 | +0.0109 (-0.0079 to +0.0286) | no |
| traffic | Wang MRIU | Full (12 shipped) | 522 | 0.290 | 0.1560 | 0.1289 | 0.1262 | -0.0271 (-0.0498 to -0.0046) | no |
| traffic | Kanpur elemental | PM2.5 + gases | 172 | 0.052 | 0.0344 | 0.0368 | 0.0344 | +0.0024 (-0.0034 to +0.0076) | no |
| traffic | Kanpur elemental | PM2.5 + gases + BC | 172 | 0.052 | 0.0343 | 0.0368 | 0.0344 | +0.0024 (-0.0033 to +0.0077) | no |
| traffic | Kanpur organic | PM2.5 + gases | 195 | 0.104 | 0.0353 | 0.0589 | 0.0571 | +0.0236 (+0.0119 to +0.0357) | yes |
| traffic | Kanpur organic | PM2.5 + gases + BC | 195 | 0.104 | 0.0374 | 0.0589 | 0.0571 | +0.0215 (+0.0092 to +0.0344) | yes |

## 2. Trained on Delhi (Rai), tested on Kanpur

Reference: the same reduced model on Rai's held-out weeks, 1.5x.

| Source | Label | Model | Hours (elevated) | AUC | Elevated calls right | Episodes |
|---|---|---|---|---|---|---|
| biomass_burning | absolute | PM2.5 only | 803 (256) | 0.91 | 48/58 (83%) | 23 |
| biomass_burning | absolute | Gas only | 803 (256) | 0.75 | 9/12 (75%) | 11 |
| biomass_burning | absolute | PM2.5 + gases | 803 (256) | 0.91 | 59/68 (87%) | 28 |
| biomass_burning | share | PM2.5 only | 748 (207) | 0.47 | 0/0 | 0 |
| biomass_burning | share | Gas only | 748 (207) | 0.61 | 0/0 | 0 |
| biomass_burning | share | PM2.5 + gases | 748 (207) | 0.62 | 1/1 (100%) | 1 |
| traffic | absolute | PM2.5 only | 901 (360) | 0.70 | 0/0 | 0 |
| traffic | absolute | Gas only | 901 (360) | 0.82 | 18/18 (100%) | 12 |
| traffic | absolute | PM2.5 + gases | 901 (360) | 0.83 | 25/26 (96%) | 14 |
| traffic | share | PM2.5 only | 852 (314) | 0.52 | 0/0 | 0 |
| traffic | share | Gas only | 852 (314) | 0.72 | 0/3 (0%) | 2 |
| traffic | share | PM2.5 + gases | 852 (314) | 0.75 | 1/1 (100%) | 1 |

### Kanpur, inputs as relative (primary)

| Source | Label | Key | Elevated >= | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Transfers |
|---|---|---|---|---|---|---|---|---|---|
| biomass_burning | absolute | elemental | 1.25x | PM2.5 only | 141 (55) | 0.86 | 4/4 (100%) | 2 |  |
| biomass_burning | absolute | elemental | 1.25x | Gas only | 141 (55) | 0.93 | 0/0 | 0 |  |
| biomass_burning | absolute | elemental | 1.25x | PM2.5 + gases | 141 (55) | 0.90 | 6/6 (100%) | 2 |  |
| biomass_burning | absolute | elemental | 1.5x | PM2.5 only | 113 (27) | 0.90 | 5/6 (83%) | 3 | no |
| biomass_burning | absolute | elemental | 1.5x | Gas only | 113 (27) | 0.96 | 1/1 (100%) | 1 | no |
| biomass_burning | absolute | elemental | 1.5x | PM2.5 + gases | 113 (27) | 0.94 | 8/9 (89%) | 4 | no |
| biomass_burning | absolute | elemental | 2.0x | PM2.5 only | 89 (3) | 0.92 | 0/1 (0%) | 1 |  |
| biomass_burning | absolute | elemental | 2.0x | Gas only | 89 (3) | 1.00 | 0/0 | 0 |  |
| biomass_burning | absolute | elemental | 2.0x | PM2.5 + gases | 89 (3) | 0.95 | 0/1 (0%) | 1 |  |
| biomass_burning | absolute | organic | 1.25x | PM2.5 only | 179 (81) | 0.91 | 1/1 (100%) | 1 |  |
| biomass_burning | absolute | organic | 1.25x | Gas only | 179 (81) | 0.96 | 0/0 | 0 |  |
| biomass_burning | absolute | organic | 1.25x | PM2.5 + gases | 179 (81) | 0.95 | 6/6 (100%) | 2 |  |
| biomass_burning | absolute | organic | 1.5x | PM2.5 only | 162 (64) | 0.91 | 6/6 (100%) | 3 | no |
| biomass_burning | absolute | organic | 1.5x | Gas only | 162 (64) | 0.97 | 1/1 (100%) | 1 | no |
| biomass_burning | absolute | organic | 1.5x | PM2.5 + gases | 162 (64) | 0.96 | 10/10 (100%) | 3 | no |
| biomass_burning | absolute | organic | 2.0x | PM2.5 only | 140 (42) | 0.92 | 7/7 (100%) | 3 |  |
| biomass_burning | absolute | organic | 2.0x | Gas only | 140 (42) | 0.97 | 0/0 | 0 |  |
| biomass_burning | absolute | organic | 2.0x | PM2.5 + gases | 140 (42) | 0.95 | 7/7 (100%) | 2 |  |
| biomass_burning | share | elemental | 1.25x | PM2.5 only | 110 (24) | 0.51 | 0/0 | 0 |  |
| biomass_burning | share | elemental | 1.25x | Gas only | 110 (24) | 0.63 | 0/0 | 0 |  |
| biomass_burning | share | elemental | 1.25x | PM2.5 + gases | 110 (24) | 0.66 | 0/0 | 0 |  |
| biomass_burning | share | elemental | 1.5x | PM2.5 only | 93 (7) | 0.43 | 0/0 | 0 | no |
| biomass_burning | share | elemental | 1.5x | Gas only | 93 (7) | 0.61 | 0/0 | 0 | no |
| biomass_burning | share | elemental | 1.5x | PM2.5 + gases | 93 (7) | 0.67 | 0/0 | 0 | no |
| biomass_burning | share | organic | 1.25x | PM2.5 only | 160 (62) | 0.44 | 0/0 | 0 |  |
| biomass_burning | share | organic | 1.25x | Gas only | 160 (62) | 0.10 | 0/0 | 0 |  |
| biomass_burning | share | organic | 1.25x | PM2.5 + gases | 160 (62) | 0.10 | 0/0 | 0 |  |
| biomass_burning | share | organic | 1.5x | PM2.5 only | 139 (41) | 0.50 | 0/0 | 0 | no |
| biomass_burning | share | organic | 1.5x | Gas only | 139 (41) | 0.13 | 0/0 | 0 | no |
| biomass_burning | share | organic | 1.5x | PM2.5 + gases | 139 (41) | 0.09 | 0/0 | 0 | no |
| biomass_burning | share | organic | 2.0x | PM2.5 only | 115 (17) | 0.58 | 0/0 | 0 |  |
| biomass_burning | share | organic | 2.0x | Gas only | 115 (17) | 0.20 | 0/0 | 0 |  |
| biomass_burning | share | organic | 2.0x | PM2.5 + gases | 115 (17) | 0.19 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.25x | PM2.5 only | 159 (73) | 0.55 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.25x | Gas only | 159 (73) | 0.76 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.25x | PM2.5 + gases | 159 (73) | 0.74 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.5x | PM2.5 only | 150 (64) | 0.56 | 0/0 | 0 | no |
| traffic | absolute | elemental | 1.5x | Gas only | 150 (64) | 0.78 | 0/0 | 0 | no |
| traffic | absolute | elemental | 1.5x | PM2.5 + gases | 150 (64) | 0.76 | 0/0 | 0 | no |
| traffic | absolute | elemental | 2.0x | PM2.5 only | 136 (50) | 0.56 | 0/0 | 0 |  |
| traffic | absolute | elemental | 2.0x | Gas only | 136 (50) | 0.81 | 1/1 (100%) | 1 |  |
| traffic | absolute | elemental | 2.0x | PM2.5 + gases | 136 (50) | 0.78 | 4/4 (100%) | 3 |  |
| traffic | absolute | organic | 1.25x | PM2.5 only | 179 (81) | 0.87 | 0/0 | 0 |  |
| traffic | absolute | organic | 1.25x | Gas only | 179 (81) | 0.87 | 0/0 | 0 |  |
| traffic | absolute | organic | 1.25x | PM2.5 + gases | 179 (81) | 0.90 | 0/0 | 0 |  |
| traffic | absolute | organic | 1.5x | PM2.5 only | 168 (70) | 0.89 | 0/0 | 0 | no |
| traffic | absolute | organic | 1.5x | Gas only | 168 (70) | 0.90 | 0/0 | 0 | no |
| traffic | absolute | organic | 1.5x | PM2.5 + gases | 168 (70) | 0.93 | 0/0 | 0 | no |
| traffic | absolute | organic | 2.0x | PM2.5 only | 149 (51) | 0.91 | 0/0 | 0 |  |
| traffic | absolute | organic | 2.0x | Gas only | 149 (51) | 0.93 | 0/0 | 0 |  |
| traffic | absolute | organic | 2.0x | PM2.5 + gases | 149 (51) | 0.95 | 1/1 (100%) | 1 |  |
| traffic | share | elemental | 1.25x | PM2.5 only | 158 (72) | 0.68 | 0/0 | 0 |  |
| traffic | share | elemental | 1.25x | Gas only | 158 (72) | 0.57 | 0/0 | 0 |  |
| traffic | share | elemental | 1.25x | PM2.5 + gases | 158 (72) | 0.74 | 0/0 | 0 |  |
| traffic | share | elemental | 1.5x | PM2.5 only | 139 (53) | 0.68 | 0/0 | 0 | no |
| traffic | share | elemental | 1.5x | Gas only | 139 (53) | 0.59 | 0/0 | 0 | no |
| traffic | share | elemental | 1.5x | PM2.5 + gases | 139 (53) | 0.73 | 0/0 | 0 | no |
| traffic | share | elemental | 2.0x | PM2.5 only | 120 (34) | 0.35 | 0/0 | 0 |  |
| traffic | share | elemental | 2.0x | Gas only | 120 (34) | 0.65 | 0/0 | 0 |  |
| traffic | share | elemental | 2.0x | PM2.5 + gases | 120 (34) | 0.72 | 0/0 | 0 |  |
| traffic | share | organic | 1.25x | PM2.5 only | 173 (75) | 0.23 | 0/0 | 0 |  |
| traffic | share | organic | 1.25x | Gas only | 173 (75) | 0.90 | 0/0 | 0 |  |
| traffic | share | organic | 1.25x | PM2.5 + gases | 173 (75) | 0.80 | 0/0 | 0 |  |
| traffic | share | organic | 1.5x | PM2.5 only | 152 (54) | 0.22 | 0/0 | 0 | no |
| traffic | share | organic | 1.5x | Gas only | 152 (54) | 0.93 | 0/0 | 0 | no |
| traffic | share | organic | 1.5x | PM2.5 + gases | 152 (54) | 0.85 | 0/0 | 0 | no |
| traffic | share | organic | 2.0x | PM2.5 only | 131 (33) | 0.85 | 0/0 | 0 |  |
| traffic | share | organic | 2.0x | Gas only | 131 (33) | 0.96 | 0/0 | 0 |  |
| traffic | share | organic | 2.0x | PM2.5 + gases | 131 (33) | 0.90 | 0/0 | 0 |  |

### Kanpur, inputs as levels (unit assumption)

| Source | Label | Key | Elevated >= | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Transfers |
|---|---|---|---|---|---|---|---|---|---|
| biomass_burning | absolute | elemental | 1.25x | PM2.5 only | 141 (55) | 0.86 | 36/50 (72%) | 8 |  |
| biomass_burning | absolute | elemental | 1.25x | Gas only | 141 (55) | 0.93 | 0/0 | 0 |  |
| biomass_burning | absolute | elemental | 1.25x | PM2.5 + gases | 141 (55) | 0.90 | 36/43 (84%) | 9 |  |
| biomass_burning | absolute | elemental | 1.5x | PM2.5 only | 113 (27) | 0.90 | 23/42 (55%) | 9 | no |
| biomass_burning | absolute | elemental | 1.5x | Gas only | 113 (27) | 0.96 | 1/1 (100%) | 1 | no |
| biomass_burning | absolute | elemental | 1.5x | PM2.5 + gases | 113 (27) | 0.94 | 24/34 (71%) | 8 | no |
| biomass_burning | absolute | elemental | 2.0x | PM2.5 only | 89 (3) | 0.92 | 3/22 (14%) | 6 |  |
| biomass_burning | absolute | elemental | 2.0x | Gas only | 89 (3) | 1.00 | 0/0 | 0 |  |
| biomass_burning | absolute | elemental | 2.0x | PM2.5 + gases | 89 (3) | 0.96 | 3/13 (23%) | 4 |  |
| biomass_burning | absolute | organic | 1.25x | PM2.5 only | 179 (81) | 0.91 | 52/63 (83%) | 9 |  |
| biomass_burning | absolute | organic | 1.25x | Gas only | 179 (81) | 0.96 | 0/0 | 0 |  |
| biomass_burning | absolute | organic | 1.25x | PM2.5 + gases | 179 (81) | 0.95 | 52/52 (100%) | 8 |  |
| biomass_burning | absolute | organic | 1.5x | PM2.5 only | 162 (64) | 0.91 | 50/68 (74%) | 9 | no |
| biomass_burning | absolute | organic | 1.5x | Gas only | 162 (64) | 0.97 | 1/1 (100%) | 1 | no |
| biomass_burning | absolute | organic | 1.5x | PM2.5 + gases | 162 (64) | 0.95 | 50/56 (89%) | 8 | yes |
| biomass_burning | absolute | organic | 2.0x | PM2.5 only | 140 (42) | 0.92 | 34/52 (65%) | 10 |  |
| biomass_burning | absolute | organic | 2.0x | Gas only | 140 (42) | 0.97 | 0/0 | 0 |  |
| biomass_burning | absolute | organic | 2.0x | PM2.5 + gases | 140 (42) | 0.95 | 32/36 (89%) | 8 |  |
| biomass_burning | share | elemental | 1.25x | PM2.5 only | 110 (24) | 0.49 | 0/0 | 0 |  |
| biomass_burning | share | elemental | 1.25x | Gas only | 110 (24) | 0.63 | 0/0 | 0 |  |
| biomass_burning | share | elemental | 1.25x | PM2.5 + gases | 110 (24) | 0.66 | 0/0 | 0 |  |
| biomass_burning | share | elemental | 1.5x | PM2.5 only | 93 (7) | 0.43 | 0/0 | 0 | no |
| biomass_burning | share | elemental | 1.5x | Gas only | 93 (7) | 0.60 | 0/0 | 0 | no |
| biomass_burning | share | elemental | 1.5x | PM2.5 + gases | 93 (7) | 0.67 | 0/0 | 0 | no |
| biomass_burning | share | organic | 1.25x | PM2.5 only | 160 (62) | 0.56 | 0/0 | 0 |  |
| biomass_burning | share | organic | 1.25x | Gas only | 160 (62) | 0.10 | 0/0 | 0 |  |
| biomass_burning | share | organic | 1.25x | PM2.5 + gases | 160 (62) | 0.07 | 0/0 | 0 |  |
| biomass_burning | share | organic | 1.5x | PM2.5 only | 139 (41) | 0.50 | 0/0 | 0 | no |
| biomass_burning | share | organic | 1.5x | Gas only | 139 (41) | 0.12 | 0/0 | 0 | no |
| biomass_burning | share | organic | 1.5x | PM2.5 + gases | 139 (41) | 0.08 | 0/0 | 0 | no |
| biomass_burning | share | organic | 2.0x | PM2.5 only | 115 (17) | 0.58 | 0/0 | 0 |  |
| biomass_burning | share | organic | 2.0x | Gas only | 115 (17) | 0.20 | 0/0 | 0 |  |
| biomass_burning | share | organic | 2.0x | PM2.5 + gases | 115 (17) | 0.21 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.25x | PM2.5 only | 159 (73) | 0.55 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.25x | Gas only | 159 (73) | 0.76 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.25x | PM2.5 + gases | 159 (73) | 0.74 | 0/0 | 0 |  |
| traffic | absolute | elemental | 1.5x | PM2.5 only | 150 (64) | 0.56 | 0/0 | 0 | no |
| traffic | absolute | elemental | 1.5x | Gas only | 150 (64) | 0.78 | 0/0 | 0 | no |
| traffic | absolute | elemental | 1.5x | PM2.5 + gases | 150 (64) | 0.76 | 1/1 (100%) | 1 | no |
| traffic | absolute | elemental | 2.0x | PM2.5 only | 136 (50) | 0.56 | 0/0 | 0 |  |
| traffic | absolute | elemental | 2.0x | Gas only | 136 (50) | 0.81 | 0/0 | 0 |  |
| traffic | absolute | elemental | 2.0x | PM2.5 + gases | 136 (50) | 0.78 | 7/7 (100%) | 4 |  |
| traffic | absolute | organic | 1.25x | PM2.5 only | 179 (81) | 0.87 | 0/0 | 0 |  |
| traffic | absolute | organic | 1.25x | Gas only | 179 (81) | 0.88 | 0/0 | 0 |  |
| traffic | absolute | organic | 1.25x | PM2.5 + gases | 179 (81) | 0.90 | 0/0 | 0 |  |
| traffic | absolute | organic | 1.5x | PM2.5 only | 168 (70) | 0.89 | 0/0 | 0 | no |
| traffic | absolute | organic | 1.5x | Gas only | 168 (70) | 0.90 | 0/0 | 0 | no |
| traffic | absolute | organic | 1.5x | PM2.5 + gases | 168 (70) | 0.93 | 1/1 (100%) | 1 | no |
| traffic | absolute | organic | 2.0x | PM2.5 only | 149 (51) | 0.91 | 0/0 | 0 |  |
| traffic | absolute | organic | 2.0x | Gas only | 149 (51) | 0.93 | 0/0 | 0 |  |
| traffic | absolute | organic | 2.0x | PM2.5 + gases | 149 (51) | 0.95 | 4/4 (100%) | 3 |  |
| traffic | share | elemental | 1.25x | PM2.5 only | 158 (72) | 0.68 | 0/0 | 0 |  |
| traffic | share | elemental | 1.25x | Gas only | 158 (72) | 0.57 | 0/0 | 0 |  |
| traffic | share | elemental | 1.25x | PM2.5 + gases | 158 (72) | 0.73 | 0/0 | 0 |  |
| traffic | share | elemental | 1.5x | PM2.5 only | 139 (53) | 0.68 | 0/0 | 0 | no |
| traffic | share | elemental | 1.5x | Gas only | 139 (53) | 0.59 | 0/0 | 0 | no |
| traffic | share | elemental | 1.5x | PM2.5 + gases | 139 (53) | 0.73 | 0/0 | 0 | no |
| traffic | share | elemental | 2.0x | PM2.5 only | 120 (34) | 0.35 | 0/0 | 0 |  |
| traffic | share | elemental | 2.0x | Gas only | 120 (34) | 0.65 | 0/0 | 0 |  |
| traffic | share | elemental | 2.0x | PM2.5 + gases | 120 (34) | 0.72 | 0/0 | 0 |  |
| traffic | share | organic | 1.25x | PM2.5 only | 173 (75) | 0.23 | 0/0 | 0 |  |
| traffic | share | organic | 1.25x | Gas only | 173 (75) | 0.90 | 0/0 | 0 |  |
| traffic | share | organic | 1.25x | PM2.5 + gases | 173 (75) | 0.81 | 0/0 | 0 |  |
| traffic | share | organic | 1.5x | PM2.5 only | 152 (54) | 0.22 | 0/0 | 0 | no |
| traffic | share | organic | 1.5x | Gas only | 152 (54) | 0.93 | 0/0 | 0 | no |
| traffic | share | organic | 1.5x | PM2.5 + gases | 152 (54) | 0.85 | 0/0 | 0 | no |
| traffic | share | organic | 2.0x | PM2.5 only | 131 (33) | 0.85 | 0/0 | 0 |  |
| traffic | share | organic | 2.0x | Gas only | 131 (33) | 0.96 | 0/0 | 0 |  |
| traffic | share | organic | 2.0x | PM2.5 + gases | 131 (33) | 0.90 | 0/0 | 0 |  |

## 3. Does black carbon add burning signal? (inside Kanpur, leave-day-out)

Frozen rule: organic share at 1.5x fails; elemental share at 1.25x fails. **BC adds burning-specific signal: no.**

| Key | Source | Label | Elevated >= | Hours (elevated, days) | PM2.5 only | BC only | PM2.5 + gases | PM2.5 + gases + BC | Gain from BC (95% CI) |
|---|---|---|---|---|---|---|---|---|---|
| elemental | biomass_burning | absolute | 1.25x | 141 (55, 12) | 0.83 | 0.87 | 0.91 | 0.91 | -0.00 (-0.01 to +0.00) |
| elemental | biomass_burning | absolute | 1.5x | 113 (27, 9) | 0.88 | 0.91 | 0.95 | 0.95 | -0.00 (-0.01 to +0.00) |
| elemental | biomass_burning | absolute | 2.0x | 69 (0, 0) | nan | nan | nan | nan | +nan (+nan to +nan) |
| elemental | biomass_burning | share | 1.25x | 110 (24, 8) | 0.15 | 0.22 | 0.49 | 0.48 | -0.01 (-0.05 to +0.02) |
| elemental | biomass_burning | share | 1.5x | 93 (7, 4) | 0.04 | 0.04 | 0.29 | 0.29 | +0.00 (-0.02 to +0.03) |
| elemental | traffic | absolute | 1.25x | 159 (73, 12) | 0.51 | 0.62 | 0.72 | 0.72 | +0.00 (-0.01 to +0.02) |
| elemental | traffic | absolute | 1.5x | 150 (64, 12) | 0.53 | 0.64 | 0.74 | 0.75 | +0.00 (-0.01 to +0.01) |
| elemental | traffic | absolute | 2.0x | 136 (50, 12) | 0.53 | 0.64 | 0.77 | 0.77 | +0.00 (-0.00 to +0.00) |
| elemental | traffic | share | 1.25x | 158 (72, 12) | 0.65 | 0.60 | 0.78 | 0.78 | -0.00 (-0.01 to +0.00) |
| elemental | traffic | share | 1.5x | 139 (53, 12) | 0.65 | 0.60 | 0.76 | 0.76 | -0.01 (-0.01 to +0.01) |
| elemental | traffic | share | 2.0x | 120 (34, 11) | 0.59 | 0.55 | 0.79 | 0.78 | -0.01 (-0.03 to +0.01) |
| organic | biomass_burning | absolute | 1.25x | 179 (81, 10) | 0.88 | 0.94 | 0.97 | 0.97 | +0.01 (-0.00 to +0.01) |
| organic | biomass_burning | absolute | 1.5x | 162 (64, 9) | 0.89 | 0.96 | 0.97 | 0.98 | +0.01 (+0.00 to +0.01) |
| organic | biomass_burning | absolute | 2.0x | 140 (42, 9) | 0.89 | 0.97 | 0.98 | 0.99 | +0.00 (-0.00 to +0.01) |
| organic | biomass_burning | share | 1.25x | 160 (62, 9) | 0.42 | 0.60 | 0.85 | 0.84 | -0.00 (-0.01 to +0.01) |
| organic | biomass_burning | share | 1.5x | 139 (41, 8) | 0.25 | 0.55 | 0.87 | 0.86 | -0.01 (-0.03 to +0.00) |
| organic | biomass_burning | share | 2.0x | 115 (17, 5) | 0.25 | 0.42 | 0.76 | 0.67 | -0.09 (-0.17 to +0.06) |
| organic | traffic | absolute | 1.25x | 179 (81, 9) | 0.85 | 0.87 | 0.87 | 0.86 | -0.01 (-0.02 to +0.00) |
| organic | traffic | absolute | 1.5x | 168 (70, 9) | 0.87 | 0.89 | 0.91 | 0.90 | -0.00 (-0.01 to +0.00) |
| organic | traffic | absolute | 2.0x | 149 (51, 8) | 0.90 | 0.92 | 0.94 | 0.93 | -0.00 (-0.01 to +0.01) |
| organic | traffic | share | 1.25x | 173 (75, 10) | 0.75 | 0.81 | 0.87 | 0.87 | -0.00 (-0.01 to +0.00) |
| organic | traffic | share | 1.5x | 152 (54, 9) | 0.77 | 0.83 | 0.92 | 0.92 | -0.00 (-0.01 to +0.00) |
| organic | traffic | share | 2.0x | 131 (33, 7) | 0.83 | 0.92 | 0.96 | 0.96 | -0.00 (-0.01 to +0.01) |
