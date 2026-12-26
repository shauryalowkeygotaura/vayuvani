# Share prediction with local training (EXPLORATORY, post hoc, see share_local.py)

Mean absolute error, lower is better. Trained and tested inside each key with blocked folds. Intervals: day bootstrap of (clock error - other error); above 0 means better than the clock alone.

| Source | Key | Hours | Blocks | Average mix | Clock only | Chemistry | Chemistry + clock | Clock minus chemistry (95% CI) | Clock minus both (95% CI) |
|---|---|---|---|---|---|---|---|---|---|
| biomass_burning | Rai IITD (held-out weeks) | 1083 | 13 | 0.0314 | 0.0315 | 0.0274 | 0.0276 | +0.0041 (+0.0022 to +0.0063) | +0.0039 (+0.0018 to +0.0061) |
| biomass_burning | Wang IITD | 1015 | 8 | 0.2016 | 0.1814 | 0.1236 | 0.1257 | +0.0579 (+0.0426 to +0.0740) | +0.0557 (+0.0415 to +0.0708) |
| biomass_burning | ASAP IITD | 397 | 4 | 0.0964 | 0.0908 | 0.1098 | 0.1094 | -0.0190 (-0.0328 to -0.0062) | -0.0187 (-0.0328 to -0.0060) |
| biomass_burning | Wang MRIU | 522 | 5 | 0.1059 | 0.0829 | 0.0765 | 0.0931 | +0.0064 (-0.0052 to +0.0171) | -0.0102 (-0.0196 to -0.0013) |
| biomass_burning | Kanpur elemental | 172 | 12 | 0.0367 | 0.0394 | 0.0371 | 0.0363 | +0.0023 (-0.0016 to +0.0059) | +0.0031 (-0.0013 to +0.0072) |
| biomass_burning | Kanpur organic | 195 | 11 | 0.1271 | 0.1201 | 0.0872 | 0.0903 | +0.0329 (+0.0213 to +0.0461) | +0.0298 (+0.0182 to +0.0432) |
| traffic | Rai IITD (held-out weeks) | 1083 | 13 | 0.0930 | 0.0809 | 0.0785 | 0.0698 | +0.0024 (-0.0046 to +0.0098) | +0.0111 (+0.0061 to +0.0164) |
| traffic | Wang IITD | 1015 | 8 | 0.1649 | 0.1517 | 0.1540 | 0.1426 | -0.0023 (-0.0206 to +0.0148) | +0.0091 (-0.0061 to +0.0237) |
| traffic | Wang MRIU | 522 | 5 | 0.1289 | 0.1168 | 0.1560 | 0.1619 | -0.0392 (-0.0587 to -0.0183) | -0.0451 (-0.0686 to -0.0212) |
| traffic | Kanpur elemental | 172 | 12 | 0.0368 | 0.0349 | 0.0344 | 0.0324 | +0.0005 (-0.0041 to +0.0041) | +0.0025 (-0.0015 to +0.0061) |
| traffic | Kanpur organic | 195 | 11 | 0.0589 | 0.0546 | 0.0353 | 0.0338 | +0.0192 (+0.0107 to +0.0279) | +0.0207 (+0.0136 to +0.0282) |
