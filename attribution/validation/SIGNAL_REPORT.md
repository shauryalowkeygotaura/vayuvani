# Burning signal or dirty air? (protocol frozen 2026-12-14, see signal.py)

Logistic regression trained on Rai only, cutoff 0.95. Elevated calls = what a card would show. Episode CI = Wilson 95% on the number of separate episodes (gap >= 6 h), the honest width. Labels: absolute = factor over its median; share = factor's fraction of its own PMF solution over its median; share_cpcb_pm25 = ASAP factor over CPCB PM2.5 (secondary).

## biomass_burning, absolute label, elevated >= 1.25x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 913 (366) | 0.87 | 32/36 (89%) | 15 | 62%-96% | 15% |
| Rai IITD (held-out weeks) | Gas only | 913 (366) | 0.76 | 15/21 (71%) | 14 | 45%-88% | 5% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 913 (366) | 0.87 | 74/81 (91%) | 28 | 77%-98% | 24% |
| Wang IITD | PM2.5 only | 916 (405) | 0.90 | 34/35 (97%) | 10 | 72%-100% | 14% |
| Wang IITD | Gas only | 916 (405) | 0.88 | 14/14 (100%) | 7 | 65%-100% | 2% |
| Wang IITD | Full (12 shipped) | 916 (405) | 0.94 | 64/64 (100%) | 15 | 80%-100% | 17% |
| ASAP IITD | PM2.5 only | 357 (151) | 0.76 | 19/24 (79%) | 5 | 38%-96% | 7% |
| ASAP IITD | Gas only | 357 (151) | 0.64 | 5/5 (100%) | 3 | 44%-100% | 1% |
| ASAP IITD | Full (12 shipped) | 357 (151) | 0.76 | 35/39 (90%) | 11 | 62%-98% | 12% |
| Wang MRIU | PM2.5 only | 447 (98) | 0.94 | 6/6 (100%) | 2 | 34%-100% | 18% |
| Wang MRIU | Gas only | 447 (98) | 0.86 | 27/51 (53%) | 14 | 27%-73% | 11% |
| Wang MRIU | Full (12 shipped) | 447 (98) | 0.95 | 32/35 (91%) | 6 | 44%-97% | 27% |

## biomass_burning, absolute label, elevated >= 1.5x (primary)

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 803 (256) | 0.91 | 45/51 (88%) | 18 | 67%-97% | 31% |
| Rai IITD (held-out weeks) | Gas only | 803 (256) | 0.81 | 14/22 (64%) | 14 | 39%-84% | 12% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 803 (256) | 0.91 | 81/90 (90%) | 29 | 74%-96% | 43% |
| Wang IITD | PM2.5 only | 841 (330) | 0.91 | 47/48 (98%) | 16 | 81%-100% | 29% |
| Wang IITD | Gas only | 841 (330) | 0.89 | 24/24 (100%) | 10 | 72%-100% | 7% |
| Wang IITD | Full (12 shipped) | 841 (330) | 0.95 | 79/79 (100%) | 17 | 82%-100% | 34% |
| ASAP IITD | PM2.5 only | 327 (121) | 0.78 | 25/32 (78%) | 7 | 36%-92% | 13% |
| ASAP IITD | Gas only | 327 (121) | 0.64 | 14/14 (100%) | 5 | 57%-100% | 7% |
| ASAP IITD | Full (12 shipped) | 327 (121) | 0.79 | 36/45 (80%) | 10 | 49%-94% | 20% |
| Wang MRIU | PM2.5 only | 407 (58) | 0.96 | 9/9 (100%) | 3 | 44%-100% | 44% |
| Wang MRIU | Gas only | 407 (58) | 0.87 | 19/46 (41%) | 14 | 21%-67% | 12% |
| Wang MRIU | Full (12 shipped) | 407 (58) | 0.97 | 18/20 (90%) | 5 | 38%-96% | 50% |

## biomass_burning, absolute label, elevated >= 2.0x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 665 (118) | 0.95 | 41/48 (85%) | 17 | 66%-97% | 49% |
| Rai IITD (held-out weeks) | Gas only | 665 (118) | 0.84 | 9/20 (45%) | 15 | 25%-70% | 19% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 665 (118) | 0.96 | 60/69 (87%) | 22 | 67%-95% | 60% |
| Wang IITD | PM2.5 only | 711 (200) | 0.95 | 41/42 (98%) | 14 | 78%-100% | 45% |
| Wang IITD | Gas only | 711 (200) | 0.94 | 24/24 (100%) | 10 | 72%-100% | 11% |
| Wang IITD | Full (12 shipped) | 711 (200) | 0.98 | 67/67 (100%) | 17 | 82%-100% | 54% |
| ASAP IITD | PM2.5 only | 287 (81) | 0.81 | 21/28 (75%) | 7 | 36%-92% | 24% |
| ASAP IITD | Gas only | 287 (81) | 0.75 | 11/11 (100%) | 5 | 57%-100% | 11% |
| ASAP IITD | Full (12 shipped) | 287 (81) | 0.84 | 33/42 (79%) | 10 | 49%-94% | 34% |
| Wang MRIU | PM2.5 only | 358 (9) | 0.96 | 0/0 | 0 | n/a | 67% |
| Wang MRIU | Gas only | 358 (9) | 0.92 | 8/43 (19%) | 13 | 4%-42% | 34% |
| Wang MRIU | Full (12 shipped) | 358 (9) | 0.99 | 1/1 (100%) | 1 | 21%-100% | 72% |

## biomass_burning, share label, elevated >= 1.25x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 894 (353) | 0.45 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 894 (353) | 0.59 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 894 (353) | 0.60 | 1/1 (100%) | 1 | 21%-100% | 0% |
| Wang IITD | PM2.5 only | 921 (406) | 0.77 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 921 (406) | 0.61 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Full (12 shipped) | 921 (406) | 0.58 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | PM2.5 only | 358 (153) | 0.58 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Gas only | 358 (153) | 0.62 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Full (12 shipped) | 358 (153) | 0.58 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | PM2.5 only | 403 (105) | 0.74 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 403 (105) | 0.37 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Full (12 shipped) | 403 (105) | 0.45 | 0/0 | 0 | n/a | 0% |

## biomass_burning, share label, elevated >= 1.5x (primary)

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 748 (207) | 0.48 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 748 (207) | 0.65 | 1/1 (100%) | 1 | 21%-100% | 0% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 748 (207) | 0.65 | 1/1 (100%) | 1 | 21%-100% | 0% |
| Wang IITD | PM2.5 only | 823 (308) | 0.20 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 823 (308) | 0.66 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Full (12 shipped) | 823 (308) | 0.61 | 2/2 (100%) | 1 | 21%-100% | 0% |
| ASAP IITD | PM2.5 only | 323 (118) | 0.41 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Gas only | 323 (118) | 0.61 | 1/1 (100%) | 1 | 21%-100% | 0% |
| ASAP IITD | Full (12 shipped) | 323 (118) | 0.61 | 0/1 (0%) | 1 | 0%-79% | 1% |
| Wang MRIU | PM2.5 only | 319 (21) | 0.16 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 319 (21) | 0.34 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Full (12 shipped) | 319 (21) | 0.29 | 0/0 | 0 | n/a | 1% |

## biomass_burning, share label, elevated >= 2.0x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 608 (67) | 0.55 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 608 (67) | 0.71 | 0/0 | 0 | n/a | 1% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 608 (67) | 0.64 | 1/2 (50%) | 2 | 9%-91% | 5% |
| Wang IITD | PM2.5 only | 661 (146) | 0.19 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 661 (146) | 0.70 | 1/1 (100%) | 1 | 21%-100% | 1% |
| Wang IITD | Full (12 shipped) | 661 (146) | 0.63 | 3/5 (60%) | 3 | 21%-94% | 2% |
| ASAP IITD | PM2.5 only | 262 (57) | 0.42 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Gas only | 262 (57) | 0.57 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Full (12 shipped) | 262 (57) | 0.55 | 0/1 (0%) | 1 | 0%-79% | 1% |

## biomass_burning, share_cpcb_pm25 label, elevated >= 1.25x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| ASAP IITD | PM2.5 only | 352 (147) | 0.54 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Gas only | 352 (147) | 0.61 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Full (12 shipped) | 352 (147) | 0.56 | 0/0 | 0 | n/a | 0% |

## biomass_burning, share_cpcb_pm25 label, elevated >= 1.5x (primary)

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| ASAP IITD | PM2.5 only | 319 (114) | 0.45 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Gas only | 319 (114) | 0.62 | 1/1 (100%) | 1 | 21%-100% | 0% |
| ASAP IITD | Full (12 shipped) | 319 (114) | 0.57 | 0/2 (0%) | 1 | 0%-79% | 1% |

## biomass_burning, share_cpcb_pm25 label, elevated >= 2.0x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| ASAP IITD | PM2.5 only | 264 (59) | 0.51 | 0/0 | 0 | n/a | 0% |
| ASAP IITD | Gas only | 264 (59) | 0.58 | 1/1 (100%) | 1 | 21%-100% | 0% |
| ASAP IITD | Full (12 shipped) | 264 (59) | 0.55 | 0/2 (0%) | 1 | 0%-79% | 2% |

## traffic, absolute label, elevated >= 1.25x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 962 (421) | 0.69 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 962 (421) | 0.85 | 75/76 (99%) | 26 | 87%-100% | 16% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 962 (421) | 0.84 | 73/75 (97%) | 31 | 84%-99% | 16% |
| Wang IITD | PM2.5 only | 940 (437) | 0.65 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 940 (437) | 0.89 | 46/46 (100%) | 17 | 82%-100% | 7% |
| Wang IITD | Full (12 shipped) | 940 (437) | 0.88 | 68/68 (100%) | 23 | 86%-100% | 9% |
| Wang MRIU | PM2.5 only | 472 (148) | 0.80 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 472 (148) | 0.77 | 86/138 (62%) | 20 | 39%-78% | 35% |
| Wang MRIU | Full (12 shipped) | 472 (148) | 0.77 | 84/135 (62%) | 21 | 41%-79% | 29% |

## traffic, absolute label, elevated >= 1.5x (primary)

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 901 (360) | 0.70 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 901 (360) | 0.87 | 86/88 (98%) | 29 | 83%-99% | 24% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 901 (360) | 0.86 | 84/86 (98%) | 35 | 85%-99% | 25% |
| Wang IITD | PM2.5 only | 889 (386) | 0.67 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 889 (386) | 0.91 | 66/66 (100%) | 22 | 85%-100% | 12% |
| Wang IITD | Full (12 shipped) | 889 (386) | 0.90 | 84/84 (100%) | 27 | 88%-100% | 13% |
| Wang MRIU | PM2.5 only | 443 (119) | 0.83 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 443 (119) | 0.80 | 76/130 (58%) | 20 | 39%-78% | 40% |
| Wang MRIU | Full (12 shipped) | 443 (119) | 0.79 | 75/127 (59%) | 21 | 37%-76% | 31% |

## traffic, absolute label, elevated >= 2.0x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 809 (268) | 0.74 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 809 (268) | 0.90 | 97/100 (97%) | 30 | 83%-99% | 36% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 809 (268) | 0.89 | 85/87 (98%) | 31 | 84%-99% | 34% |
| Wang IITD | PM2.5 only | 825 (322) | 0.70 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 825 (322) | 0.94 | 83/83 (100%) | 23 | 86%-100% | 24% |
| Wang IITD | Full (12 shipped) | 825 (322) | 0.94 | 92/92 (100%) | 27 | 88%-100% | 18% |
| Wang MRIU | PM2.5 only | 406 (82) | 0.88 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 406 (82) | 0.85 | 60/110 (55%) | 21 | 32%-72% | 49% |
| Wang MRIU | Full (12 shipped) | 406 (82) | 0.84 | 57/104 (55%) | 21 | 37%-76% | 37% |

## traffic, share label, elevated >= 1.25x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 954 (416) | 0.51 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 954 (416) | 0.71 | 26/35 (74%) | 12 | 47%-91% | 4% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 954 (416) | 0.76 | 36/37 (97%) | 22 | 78%-99% | 8% |
| Wang IITD | PM2.5 only | 825 (320) | 0.59 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 825 (320) | 0.75 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Full (12 shipped) | 825 (320) | 0.85 | 20/20 (100%) | 11 | 74%-100% | 4% |
| Wang MRIU | PM2.5 only | 446 (156) | 0.21 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 446 (156) | 0.78 | 6/8 (75%) | 3 | 21%-94% | 2% |
| Wang MRIU | Full (12 shipped) | 446 (156) | 0.68 | 23/47 (49%) | 14 | 27%-73% | 11% |

## traffic, share label, elevated >= 1.5x (primary)

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 852 (314) | 0.51 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 852 (314) | 0.73 | 19/26 (73%) | 9 | 45%-94% | 3% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 852 (314) | 0.78 | 27/28 (96%) | 20 | 76%-99% | 11% |
| Wang IITD | PM2.5 only | 658 (153) | 0.57 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Gas only | 658 (153) | 0.83 | 0/0 | 0 | n/a | 0% |
| Wang IITD | Full (12 shipped) | 658 (153) | 0.89 | 23/24 (96%) | 12 | 76%-100% | 6% |
| Wang MRIU | PM2.5 only | 387 (97) | 0.19 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 387 (97) | 0.80 | 5/9 (56%) | 6 | 19%-81% | 2% |
| Wang MRIU | Full (12 shipped) | 387 (97) | 0.70 | 14/44 (32%) | 16 | 14%-56% | 11% |

## traffic, share label, elevated >= 2.0x

| Answer key | Model | Hours (elevated) | AUC | Elevated calls right | Episodes | Episode CI | Call rate |
|---|---|---|---|---|---|---|---|
| Rai IITD (held-out weeks) | PM2.5 only | 718 (180) | 0.49 | 0/0 | 0 | n/a | 0% |
| Rai IITD (held-out weeks) | Gas only | 718 (180) | 0.78 | 8/12 (67%) | 8 | 31%-86% | 6% |
| Rai IITD (held-out weeks) | Full (12 shipped) | 718 (180) | 0.79 | 27/31 (87%) | 20 | 64%-95% | 19% |
| Wang MRIU | PM2.5 only | 329 (39) | 0.91 | 0/0 | 0 | n/a | 0% |
| Wang MRIU | Gas only | 329 (39) | 0.91 | 4/15 (27%) | 7 | 8%-64% | 5% |
| Wang MRIU | Full (12 shipped) | 329 (39) | 0.78 | 11/44 (25%) | 17 | 10%-47% | 15% |

## Matched PM: within PM2.5 terciles (threshold 1.5x)

If PM level were the whole story, AUC inside a tercile would fall to about 0.5.

| Source | Label | Answer key | Model | Tercile | Hours (elevated) | AUC | Elevated calls right | Episodes |
|---|---|---|---|---|---|---|---|---|
| biomass_burning | absolute | Rai IITD (held-out weeks) | PM2.5 only | 1 | 268 (1) | 0.69 | 0/0 | 0 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | PM2.5 only | 2 | 267 (54) | 0.70 | 0/0 | 0 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | PM2.5 only | 3 | 268 (201) | 0.65 | 45/51 (88%) | 18 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | Gas only | 1 | 268 (1) | 0.95 | 0/1 (0%) | 1 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | Gas only | 2 | 267 (54) | 0.69 | 1/5 (20%) | 4 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | Gas only | 3 | 268 (201) | 0.73 | 13/16 (81%) | 10 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | Full (12 shipped) | 1 | 268 (1) | 0.83 | 0/0 | 0 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | Full (12 shipped) | 2 | 267 (54) | 0.73 | 1/1 (100%) | 1 |
| biomass_burning | absolute | Rai IITD (held-out weeks) | Full (12 shipped) | 3 | 268 (201) | 0.73 | 80/89 (90%) | 29 |
| biomass_burning | absolute | Wang IITD | PM2.5 only | 1 | 281 (12) | 0.83 | 0/0 | 0 |
| biomass_burning | absolute | Wang IITD | PM2.5 only | 2 | 282 (82) | 0.67 | 0/0 | 0 |
| biomass_burning | absolute | Wang IITD | PM2.5 only | 3 | 278 (236) | 0.74 | 47/48 (98%) | 16 |
| biomass_burning | absolute | Wang IITD | Gas only | 1 | 281 (12) | 0.95 | 0/0 | 0 |
| biomass_burning | absolute | Wang IITD | Gas only | 2 | 282 (82) | 0.87 | 4/4 (100%) | 3 |
| biomass_burning | absolute | Wang IITD | Gas only | 3 | 278 (236) | 0.89 | 20/20 (100%) | 10 |
| biomass_burning | absolute | Wang IITD | Full (12 shipped) | 1 | 281 (12) | 0.98 | 0/0 | 0 |
| biomass_burning | absolute | Wang IITD | Full (12 shipped) | 2 | 282 (82) | 0.83 | 0/0 | 0 |
| biomass_burning | absolute | Wang IITD | Full (12 shipped) | 3 | 278 (236) | 0.90 | 79/79 (100%) | 17 |
| biomass_burning | absolute | ASAP IITD | PM2.5 only | 1 | 109 (14) | 0.72 | 0/0 | 0 |
| biomass_burning | absolute | ASAP IITD | PM2.5 only | 2 | 110 (37) | 0.53 | 0/0 | 0 |
| biomass_burning | absolute | ASAP IITD | PM2.5 only | 3 | 108 (70) | 0.70 | 25/32 (78%) | 7 |
| biomass_burning | absolute | ASAP IITD | Gas only | 1 | 109 (14) | 0.58 | 0/0 | 0 |
| biomass_burning | absolute | ASAP IITD | Gas only | 2 | 110 (37) | 0.60 | 1/1 (100%) | 1 |
| biomass_burning | absolute | ASAP IITD | Gas only | 3 | 108 (70) | 0.65 | 13/13 (100%) | 6 |
| biomass_burning | absolute | ASAP IITD | Full (12 shipped) | 1 | 109 (14) | 0.68 | 0/0 | 0 |
| biomass_burning | absolute | ASAP IITD | Full (12 shipped) | 2 | 110 (37) | 0.65 | 1/1 (100%) | 1 |
| biomass_burning | absolute | ASAP IITD | Full (12 shipped) | 3 | 108 (70) | 0.70 | 35/44 (80%) | 11 |
| biomass_burning | absolute | Wang MRIU | PM2.5 only | 2 | 135 (3) | 0.85 | 0/0 | 0 |
| biomass_burning | absolute | Wang MRIU | PM2.5 only | 3 | 136 (55) | 0.88 | 9/9 (100%) | 3 |
| biomass_burning | absolute | Wang MRIU | Gas only | 2 | 135 (3) | 0.75 | 0/8 (0%) | 8 |
| biomass_burning | absolute | Wang MRIU | Gas only | 3 | 136 (55) | 0.73 | 19/36 (53%) | 13 |
| biomass_burning | absolute | Wang MRIU | Full (12 shipped) | 2 | 135 (3) | 0.78 | 0/0 | 0 |
| biomass_burning | absolute | Wang MRIU | Full (12 shipped) | 3 | 136 (55) | 0.91 | 18/20 (90%) | 5 |
| biomass_burning | share | Rai IITD (held-out weeks) | PM2.5 only | 1 | 250 (87) | 0.45 | 0/0 | 0 |
| biomass_burning | share | Rai IITD (held-out weeks) | PM2.5 only | 2 | 251 (59) | 0.47 | 0/0 | 0 |
| biomass_burning | share | Rai IITD (held-out weeks) | PM2.5 only | 3 | 247 (61) | 0.35 | 0/0 | 0 |
| biomass_burning | share | Rai IITD (held-out weeks) | Gas only | 1 | 250 (87) | 0.66 | 0/0 | 0 |
| biomass_burning | share | Rai IITD (held-out weeks) | Gas only | 2 | 251 (59) | 0.54 | 0/0 | 0 |
| biomass_burning | share | Rai IITD (held-out weeks) | Gas only | 3 | 247 (61) | 0.69 | 1/1 (100%) | 1 |
| biomass_burning | share | Rai IITD (held-out weeks) | Full (12 shipped) | 1 | 250 (87) | 0.70 | 0/0 | 0 |
| biomass_burning | share | Rai IITD (held-out weeks) | Full (12 shipped) | 2 | 251 (59) | 0.58 | 1/1 (100%) | 1 |
| biomass_burning | share | Rai IITD (held-out weeks) | Full (12 shipped) | 3 | 247 (61) | 0.64 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | PM2.5 only | 1 | 275 (17) | 0.28 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | PM2.5 only | 2 | 274 (117) | 0.39 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | PM2.5 only | 3 | 274 (174) | 0.46 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | Gas only | 1 | 275 (17) | 0.87 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | Gas only | 2 | 274 (117) | 0.67 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | Gas only | 3 | 274 (174) | 0.47 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | Full (12 shipped) | 1 | 275 (17) | 0.93 | 0/0 | 0 |
| biomass_burning | share | Wang IITD | Full (12 shipped) | 2 | 274 (117) | 0.66 | 2/2 (100%) | 1 |
| biomass_burning | share | Wang IITD | Full (12 shipped) | 3 | 274 (174) | 0.40 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | PM2.5 only | 1 | 108 (35) | 0.53 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | PM2.5 only | 2 | 108 (32) | 0.51 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | PM2.5 only | 3 | 107 (51) | 0.35 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | Gas only | 1 | 108 (35) | 0.60 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | Gas only | 2 | 108 (32) | 0.64 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | Gas only | 3 | 107 (51) | 0.61 | 1/1 (100%) | 1 |
| biomass_burning | share | ASAP IITD | Full (12 shipped) | 1 | 108 (35) | 0.52 | 0/1 (0%) | 1 |
| biomass_burning | share | ASAP IITD | Full (12 shipped) | 2 | 108 (32) | 0.62 | 0/0 | 0 |
| biomass_burning | share | ASAP IITD | Full (12 shipped) | 3 | 107 (51) | 0.67 | 0/0 | 0 |
| biomass_burning | share | Wang MRIU | PM2.5 only | 2 | 106 (4) | 0.44 | 0/0 | 0 |
| biomass_burning | share | Wang MRIU | PM2.5 only | 3 | 106 (17) | 0.32 | 0/0 | 0 |
| biomass_burning | share | Wang MRIU | Gas only | 2 | 106 (4) | 0.50 | 0/0 | 0 |
| biomass_burning | share | Wang MRIU | Gas only | 3 | 106 (17) | 0.46 | 0/0 | 0 |
| biomass_burning | share | Wang MRIU | Full (12 shipped) | 2 | 106 (4) | 0.59 | 0/0 | 0 |
| biomass_burning | share | Wang MRIU | Full (12 shipped) | 3 | 106 (17) | 0.27 | 0/0 | 0 |
| traffic | absolute | Rai IITD (held-out weeks) | PM2.5 only | 1 | 302 (68) | 0.54 | 0/0 | 0 |
| traffic | absolute | Rai IITD (held-out weeks) | PM2.5 only | 2 | 301 (111) | 0.50 | 0/0 | 0 |
| traffic | absolute | Rai IITD (held-out weeks) | PM2.5 only | 3 | 298 (181) | 0.66 | 0/0 | 0 |
| traffic | absolute | Rai IITD (held-out weeks) | Gas only | 1 | 302 (68) | 0.86 | 2/2 (100%) | 2 |
| traffic | absolute | Rai IITD (held-out weeks) | Gas only | 2 | 301 (111) | 0.79 | 18/18 (100%) | 16 |
| traffic | absolute | Rai IITD (held-out weeks) | Gas only | 3 | 298 (181) | 0.89 | 66/68 (97%) | 20 |
| traffic | absolute | Rai IITD (held-out weeks) | Full (12 shipped) | 1 | 302 (68) | 0.79 | 6/7 (86%) | 6 |
| traffic | absolute | Rai IITD (held-out weeks) | Full (12 shipped) | 2 | 301 (111) | 0.82 | 21/21 (100%) | 18 |
| traffic | absolute | Rai IITD (held-out weeks) | Full (12 shipped) | 3 | 298 (181) | 0.88 | 57/58 (98%) | 25 |
| traffic | absolute | Wang IITD | PM2.5 only | 1 | 297 (78) | 0.60 | 0/0 | 0 |
| traffic | absolute | Wang IITD | PM2.5 only | 2 | 296 (131) | 0.51 | 0/0 | 0 |
| traffic | absolute | Wang IITD | PM2.5 only | 3 | 296 (177) | 0.58 | 0/0 | 0 |
| traffic | absolute | Wang IITD | Gas only | 1 | 297 (78) | 0.95 | 3/3 (100%) | 2 |
| traffic | absolute | Wang IITD | Gas only | 2 | 296 (131) | 0.87 | 14/14 (100%) | 11 |
| traffic | absolute | Wang IITD | Gas only | 3 | 296 (177) | 0.89 | 49/49 (100%) | 18 |
| traffic | absolute | Wang IITD | Full (12 shipped) | 1 | 297 (78) | 0.92 | 9/9 (100%) | 7 |
| traffic | absolute | Wang IITD | Full (12 shipped) | 2 | 296 (131) | 0.89 | 25/25 (100%) | 16 |
| traffic | absolute | Wang IITD | Full (12 shipped) | 3 | 296 (177) | 0.90 | 50/50 (100%) | 17 |
| traffic | absolute | Wang MRIU | PM2.5 only | 1 | 148 (8) | 0.65 | 0/0 | 0 |
| traffic | absolute | Wang MRIU | PM2.5 only | 2 | 148 (23) | 0.64 | 0/0 | 0 |
| traffic | absolute | Wang MRIU | PM2.5 only | 3 | 147 (88) | 0.59 | 0/0 | 0 |
| traffic | absolute | Wang MRIU | Gas only | 1 | 148 (8) | 0.64 | 3/13 (23%) | 10 |
| traffic | absolute | Wang MRIU | Gas only | 2 | 148 (23) | 0.69 | 11/40 (28%) | 17 |
| traffic | absolute | Wang MRIU | Gas only | 3 | 147 (88) | 0.76 | 62/77 (81%) | 14 |
| traffic | absolute | Wang MRIU | Full (12 shipped) | 1 | 148 (8) | 0.62 | 3/13 (23%) | 9 |
| traffic | absolute | Wang MRIU | Full (12 shipped) | 2 | 148 (23) | 0.68 | 11/40 (28%) | 18 |
| traffic | absolute | Wang MRIU | Full (12 shipped) | 3 | 147 (88) | 0.78 | 61/74 (82%) | 13 |
| traffic | share | Rai IITD (held-out weeks) | PM2.5 only | 1 | 284 (120) | 0.47 | 0/0 | 0 |
| traffic | share | Rai IITD (held-out weeks) | PM2.5 only | 2 | 285 (91) | 0.54 | 0/0 | 0 |
| traffic | share | Rai IITD (held-out weeks) | PM2.5 only | 3 | 283 (103) | 0.43 | 0/0 | 0 |
| traffic | share | Rai IITD (held-out weeks) | Gas only | 1 | 284 (120) | 0.71 | 0/0 | 0 |
| traffic | share | Rai IITD (held-out weeks) | Gas only | 2 | 285 (91) | 0.78 | 1/2 (50%) | 2 |
| traffic | share | Rai IITD (held-out weeks) | Gas only | 3 | 283 (103) | 0.81 | 18/24 (75%) | 8 |
| traffic | share | Rai IITD (held-out weeks) | Full (12 shipped) | 1 | 284 (120) | 0.67 | 13/13 (100%) | 11 |
| traffic | share | Rai IITD (held-out weeks) | Full (12 shipped) | 2 | 285 (91) | 0.77 | 10/11 (91%) | 10 |
| traffic | share | Rai IITD (held-out weeks) | Full (12 shipped) | 3 | 283 (103) | 0.86 | 4/4 (100%) | 3 |
| traffic | share | Wang IITD | PM2.5 only | 1 | 220 (61) | 0.65 | 0/0 | 0 |
| traffic | share | Wang IITD | PM2.5 only | 2 | 219 (48) | 0.52 | 0/0 | 0 |
| traffic | share | Wang IITD | PM2.5 only | 3 | 219 (44) | 0.52 | 0/0 | 0 |
| traffic | share | Wang IITD | Gas only | 1 | 220 (61) | 0.82 | 0/0 | 0 |
| traffic | share | Wang IITD | Gas only | 2 | 219 (48) | 0.91 | 0/0 | 0 |
| traffic | share | Wang IITD | Gas only | 3 | 219 (44) | 0.88 | 0/0 | 0 |
| traffic | share | Wang IITD | Full (12 shipped) | 1 | 220 (61) | 0.86 | 11/12 (92%) | 9 |
| traffic | share | Wang IITD | Full (12 shipped) | 2 | 219 (48) | 0.89 | 10/10 (100%) | 6 |
| traffic | share | Wang IITD | Full (12 shipped) | 3 | 219 (44) | 0.92 | 2/2 (100%) | 2 |
| traffic | share | Wang MRIU | PM2.5 only | 1 | 129 (9) | 0.38 | 0/0 | 0 |
| traffic | share | Wang MRIU | PM2.5 only | 2 | 129 (19) | 0.32 | 0/0 | 0 |
| traffic | share | Wang MRIU | PM2.5 only | 3 | 129 (69) | 0.37 | 0/0 | 0 |
| traffic | share | Wang MRIU | Gas only | 1 | 129 (9) | 0.67 | 0/0 | 0 |
| traffic | share | Wang MRIU | Gas only | 2 | 129 (19) | 0.70 | 0/1 (0%) | 1 |
| traffic | share | Wang MRIU | Gas only | 3 | 129 (69) | 0.77 | 5/8 (62%) | 5 |
| traffic | share | Wang MRIU | Full (12 shipped) | 1 | 129 (9) | 0.56 | 3/11 (27%) | 8 |
| traffic | share | Wang MRIU | Full (12 shipped) | 2 | 129 (19) | 0.67 | 5/22 (23%) | 12 |
| traffic | share | Wang MRIU | Full (12 shipped) | 3 | 129 (69) | 0.77 | 6/11 (55%) | 8 |
