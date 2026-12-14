# Benzene/toluene as a burning signal (protocol frozen 2026-12-14, see btx.py)

## 1. Availability audit

| Site | Station | Winter | Hours | B and T present | Benzene median | Toluene median | Duplicate | Eligible |
|---|---|---|---|---|---|---|---|---|
| IIT Delhi nearest | DL031 | 2018 | 1416 | 79% | 6.55 | 17.37 | no | yes |
| IIT Delhi nearest | DL031 | 2019 | 816 | 3% | 7.85 | 61.50 | no | no |
| IIT Delhi nearest | DL034 | 2018 | 1416 | 0% | nan | nan | no | no |
| IIT Delhi nearest | DL034 | 2019 | 816 | 100% | 8.65 | 32.42 | no | yes |
| IIT Delhi nearest | DL036 | 2019 | 816 | 77% | 4.88 | 28.85 | no | yes |
| MRIU | DL009 | 2018 | 927 | 27% | 1.00 | 0.60 | no | no |
| MRIU | DL026 | 2018 | 925 | 90% | 0.24 | 1.32 | yes | no |

Wang MRIU: no eligible BTX station, so not testable (see protocol).

## 2. Results (identical hours for every model within a key and target)

### absolute, UP = 1.25x

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 778 (318, 45) | 0.88 | 31/36 (86%) | 18% | 62%-96% |
| Rai IITD (held-out weeks) | Gas only | 778 (318, 45) | 0.76 | 19/32 (59%) | 9% | 39%-82% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 778 (318, 45) | 0.88 | 91/100 (91%) | 29% | 77%-98% |
| Rai IITD (held-out weeks) | BTX only | 778 (318, 45) | 0.83 | 50/60 (83%) | 16% | 61%-94% |
| Rai IITD (held-out weeks) | Gas + BTX | 778 (318, 45) | 0.79 | 68/77 (88%) | 19% | 70%-97% |
| Rai IITD (held-out weeks) | Full + BTX | 778 (318, 45) | 0.89 | 110/118 (93%) | 32% | 75%-98% |
| Wang IITD | PM2.5 only | 617 (258, 26) | 0.92 | 28/28 (100%) | 19% | 68%-100% |
| Wang IITD | Gas only | 617 (258, 26) | 0.87 | 11/11 (100%) | 3% | 61%-100% |
| Wang IITD | Full (12 shipped) | 617 (258, 26) | 0.94 | 60/60 (100%) | 27% | 77%-100% |
| Wang IITD | BTX only | 617 (258, 26) | 0.80 | 46/66 (70%) | 15% | 40%-89% |
| Wang IITD | Gas + BTX | 617 (258, 26) | 0.84 | 47/49 (96%) | 11% | 68%-100% |
| Wang IITD | Full + BTX | 617 (258, 26) | 0.93 | 76/77 (99%) | 26% | 76%-100% |
| ASAP IITD | PM2.5 only | 144 (91, 7) | 0.68 | 12/17 (71%) | 12% | 30%-95% |
| ASAP IITD | Gas only | 144 (91, 7) | 0.68 | 2/2 (100%) | 2% | 34%-100% |
| ASAP IITD | Full (12 shipped) | 144 (91, 7) | 0.75 | 31/36 (86%) | 27% | 53%-98% |
| ASAP IITD | BTX only | 144 (91, 7) | 0.64 | 13/19 (68%) | 14% | 23%-88% |
| ASAP IITD | Gas + BTX | 144 (91, 7) | 0.62 | 10/15 (67%) | 11% | 23%-88% |
| ASAP IITD | Full + BTX | 144 (91, 7) | 0.73 | 32/40 (80%) | 29% | 49%-97% |

### absolute, UP = 1.5x

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 687 (227, 32) | 0.92 | 45/52 (87%) | 34% | 64%-95% |
| Rai IITD (held-out weeks) | Gas only | 687 (227, 32) | 0.81 | 15/29 (52%) | 12% | 30%-75% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 687 (227, 32) | 0.93 | 90/100 (90%) | 47% | 71%-96% |
| Rai IITD (held-out weeks) | BTX only | 687 (227, 32) | 0.87 | 59/70 (84%) | 28% | 61%-94% |
| Rai IITD (held-out weeks) | Gas + BTX | 687 (227, 32) | 0.85 | 70/79 (89%) | 31% | 70%-97% |
| Rai IITD (held-out weeks) | Full + BTX | 687 (227, 32) | 0.94 | 107/116 (92%) | 49% | 78%-98% |
| Wang IITD | PM2.5 only | 570 (211, 24) | 0.93 | 38/38 (100%) | 35% | 76%-100% |
| Wang IITD | Gas only | 570 (211, 24) | 0.88 | 20/20 (100%) | 11% | 70%-100% |
| Wang IITD | Full (12 shipped) | 570 (211, 24) | 0.96 | 76/76 (100%) | 47% | 76%-100% |
| Wang IITD | BTX only | 570 (211, 24) | 0.83 | 56/79 (71%) | 25% | 47%-91% |
| Wang IITD | Gas + BTX | 570 (211, 24) | 0.87 | 60/64 (94%) | 24% | 62%-98% |
| Wang IITD | Full + BTX | 570 (211, 24) | 0.95 | 81/82 (99%) | 45% | 74%-100% |
| ASAP IITD | PM2.5 only | 130 (77, 9) | 0.69 | 20/27 (74%) | 22% | 30%-90% |
| ASAP IITD | Gas only | 130 (77, 9) | 0.68 | 9/9 (100%) | 19% | 51%-100% |
| ASAP IITD | Full (12 shipped) | 130 (77, 9) | 0.78 | 33/41 (80%) | 38% | 41%-93% |
| ASAP IITD | BTX only | 130 (77, 9) | 0.65 | 18/24 (75%) | 19% | 30%-90% |
| ASAP IITD | Gas + BTX | 130 (77, 9) | 0.62 | 17/24 (71%) | 19% | 30%-90% |
| ASAP IITD | Full + BTX | 130 (77, 9) | 0.73 | 32/42 (76%) | 38% | 36%-92% |

### absolute, UP = 2.0x

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 568 (108, 27) | 0.95 | 37/42 (88%) | 48% | 60%-96% |
| Rai IITD (held-out weeks) | Gas only | 568 (108, 27) | 0.79 | 9/23 (39%) | 12% | 18%-61% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 568 (108, 27) | 0.95 | 54/64 (84%) | 60% | 65%-95% |
| Rai IITD (held-out weeks) | BTX only | 568 (108, 27) | 0.92 | 31/40 (78%) | 33% | 47%-91% |
| Rai IITD (held-out weeks) | Gas + BTX | 568 (108, 27) | 0.87 | 43/52 (83%) | 36% | 61%-94% |
| Rai IITD (held-out weeks) | Full + BTX | 568 (108, 27) | 0.95 | 64/73 (88%) | 61% | 68%-95% |
| Wang IITD | PM2.5 only | 490 (131, 18) | 0.96 | 30/30 (100%) | 50% | 74%-100% |
| Wang IITD | Gas only | 490 (131, 18) | 0.93 | 15/15 (100%) | 8% | 68%-100% |
| Wang IITD | Full (12 shipped) | 490 (131, 18) | 0.98 | 56/59 (95%) | 61% | 65%-99% |
| Wang IITD | BTX only | 490 (131, 18) | 0.87 | 40/63 (63%) | 29% | 35%-85% |
| Wang IITD | Gas + BTX | 490 (131, 18) | 0.91 | 42/48 (88%) | 26% | 53%-98% |
| Wang IITD | Full + BTX | 490 (131, 18) | 0.97 | 55/59 (93%) | 60% | 67%-99% |
| ASAP IITD | PM2.5 only | 109 (56, 9) | 0.69 | 13/20 (65%) | 22% | 30%-90% |
| ASAP IITD | Gas only | 109 (56, 9) | 0.75 | 6/6 (100%) | 8% | 51%-100% |
| ASAP IITD | Full (12 shipped) | 109 (56, 9) | 0.79 | 26/35 (74%) | 41% | 41%-93% |
| ASAP IITD | BTX only | 109 (56, 9) | 0.68 | 9/15 (60%) | 15% | 23%-88% |
| ASAP IITD | Gas + BTX | 109 (56, 9) | 0.70 | 10/15 (67%) | 16% | 30%-95% |
| ASAP IITD | Full + BTX | 109 (56, 9) | 0.75 | 28/37 (76%) | 42% | 36%-92% |

### share, UP = 1.25x

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 750 (309, 53) | 0.46 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Gas only | 750 (309, 53) | 0.56 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 750 (309, 53) | 0.55 | 1/2 (50%) | 0% | 9%-91% |
| Rai IITD (held-out weeks) | BTX only | 750 (309, 53) | 0.47 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Gas + BTX | 750 (309, 53) | 0.58 | 0/1 (0%) | 0% | 0%-79% |
| Rai IITD (held-out weeks) | Full + BTX | 750 (309, 53) | 0.58 | 5/8 (62%) | 1% | 25%-84% |
| Wang IITD | PM2.5 only | 619 (188, 25) | 0.75 | 0/0 | 0% | 0%-0% |
| Wang IITD | Gas only | 619 (188, 25) | 0.59 | 0/0 | 0% | 0%-0% |
| Wang IITD | Full (12 shipped) | 619 (188, 25) | 0.63 | 0/0 | 0% | 0%-0% |
| Wang IITD | BTX only | 619 (188, 25) | 0.50 | 0/0 | 0% | 0%-0% |
| Wang IITD | Gas + BTX | 619 (188, 25) | 0.52 | 0/1 (0%) | 0% | 0%-79% |
| Wang IITD | Full + BTX | 619 (188, 25) | 0.56 | 0/3 (0%) | 0% | 0%-79% |
| ASAP IITD | PM2.5 only | 139 (69, 7) | 0.56 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Gas only | 139 (69, 7) | 0.69 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Full (12 shipped) | 139 (69, 7) | 0.68 | 0/0 | 0% | 0%-0% |
| ASAP IITD | BTX only | 139 (69, 7) | 0.53 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Gas + BTX | 139 (69, 7) | 0.54 | 0/1 (0%) | 1% | 0%-79% |
| ASAP IITD | Full + BTX | 139 (69, 7) | 0.53 | 0/0 | 0% | 0%-0% |

### share, UP = 1.5x

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 629 (188, 41) | 0.44 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Gas only | 629 (188, 41) | 0.64 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 629 (188, 41) | 0.60 | 2/5 (40%) | 2% | 15%-85% |
| Rai IITD (held-out weeks) | BTX only | 629 (188, 41) | 0.43 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Gas + BTX | 629 (188, 41) | 0.63 | 0/1 (0%) | 0% | 0%-79% |
| Rai IITD (held-out weeks) | Full + BTX | 629 (188, 41) | 0.60 | 6/11 (55%) | 4% | 25%-84% |
| Wang IITD | PM2.5 only | 551 (120, 21) | 0.20 | 0/0 | 0% | 0%-0% |
| Wang IITD | Gas only | 551 (120, 21) | 0.65 | 0/0 | 0% | 0%-0% |
| Wang IITD | Full (12 shipped) | 551 (120, 21) | 0.68 | 0/0 | 0% | 0%-0% |
| Wang IITD | BTX only | 551 (120, 21) | 0.60 | 0/0 | 0% | 0%-0% |
| Wang IITD | Gas + BTX | 551 (120, 21) | 0.57 | 0/1 (0%) | 0% | 0%-79% |
| Wang IITD | Full + BTX | 551 (120, 21) | 0.63 | 0/6 (0%) | 1% | 0%-56% |
| ASAP IITD | PM2.5 only | 131 (61, 7) | 0.45 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Gas only | 131 (61, 7) | 0.65 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Full (12 shipped) | 131 (61, 7) | 0.66 | 0/0 | 0% | 0%-0% |
| ASAP IITD | BTX only | 131 (61, 7) | 0.43 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Gas + BTX | 131 (61, 7) | 0.55 | 0/1 (0%) | 1% | 0%-79% |
| ASAP IITD | Full + BTX | 131 (61, 7) | 0.57 | 1/2 (50%) | 2% | 9%-91% |

### share, UP = 2.0x

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 504 (63, 22) | 0.50 | 0/0 | 0% | 0%-0% |
| Rai IITD (held-out weeks) | Gas only | 504 (63, 22) | 0.70 | 0/2 (0%) | 2% | 0%-79% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 504 (63, 22) | 0.57 | 1/3 (33%) | 6% | 6%-79% |
| Rai IITD (held-out weeks) | BTX only | 504 (63, 22) | 0.70 | 0/1 (0%) | 1% | 0%-79% |
| Rai IITD (held-out weeks) | Gas + BTX | 504 (63, 22) | 0.76 | 1/2 (50%) | 4% | 9%-91% |
| Rai IITD (held-out weeks) | Full + BTX | 504 (63, 22) | 0.66 | 4/12 (33%) | 9% | 8%-64% |
| Wang IITD | PM2.5 only | 462 (31, 11) | 0.13 | 0/0 | 0% | 0%-0% |
| Wang IITD | Gas only | 462 (31, 11) | 0.66 | 0/1 (0%) | 2% | 0%-79% |
| Wang IITD | Full (12 shipped) | 462 (31, 11) | 0.69 | 0/5 (0%) | 3% | 0%-56% |
| Wang IITD | BTX only | 462 (31, 11) | 0.73 | 0/0 | 0% | 0%-0% |
| Wang IITD | Gas + BTX | 462 (31, 11) | 0.66 | 0/8 (0%) | 3% | 0%-43% |
| Wang IITD | Full + BTX | 462 (31, 11) | 0.72 | 0/6 (0%) | 3% | 0%-56% |
| ASAP IITD | PM2.5 only | 106 (36, 5) | 0.46 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Gas only | 106 (36, 5) | 0.63 | 1/1 (100%) | 1% | 21%-100% |
| ASAP IITD | Full (12 shipped) | 106 (36, 5) | 0.59 | 1/1 (100%) | 1% | 21%-100% |
| ASAP IITD | BTX only | 106 (36, 5) | 0.39 | 0/0 | 0% | 0%-0% |
| ASAP IITD | Gas + BTX | 106 (36, 5) | 0.55 | 2/3 (67%) | 4% | 21%-94% |
| ASAP IITD | Full + BTX | 106 (36, 5) | 0.50 | 2/3 (67%) | 4% | 9%-91% |

### dominant

- ASAP IITD: 0 tied hours dropped; burning > 50% of the solution total on 1% of hours.
- Rai IITD (held-out weeks): 0 tied hours dropped; burning > 50% of the solution total on 0% of hours.
- Wang IITD: 0 tied hours dropped; burning > 50% of the solution total on 21% of hours.

| Key | Model | Hours (pos, pos episodes) | AUC | Burning calls right | Call rate | Episode 95% CI |
|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | untestable: Rai training rows have 0 positive hours; this key 0 of 910 | | | | | |
| Wang IITD | untestable: Rai training rows have 0 positive hours; this key 228 of 684 | | | | | |
| ASAP IITD | untestable: Rai training rows have 0 positive hours; this key 38 of 156 | | | | | |

## 3. Pre-specified decision

- absolute: BTX does not add burning signal by the frozen rule.
- share: BTX does not add burning signal by the frozen rule.
- dominant: BTX UNTESTABLE (no positive Rai training hours) burning signal by the frozen rule.
