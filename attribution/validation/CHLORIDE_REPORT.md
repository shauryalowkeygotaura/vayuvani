# Is the ASAP-Delhi chloride factor burning?

Rai-only model (never saw ASAP-Delhi), IIT Delhi, Jan-Feb 2018. Rules and control are in `chloride.py`.

| Counted as burning | Clear hours | Base rate | Called elevated | Right | Precision (95% by day) | Days with calls | Called not (right) | Spearman |
|---|---|---|---|---|---|---|---|---|
| biomass | 327 | 37% | 45 | 36 | 80% (52% to 95%) | 11 | 21 (95%) | 0.45 |
| chloride | 337 | 40% | 36 | 27 | 75% (42% to 97%) | 9 | 22 (100%) | 0.48 |
| biomass + chloride | 310 | 38% | 46 | 38 | 83% (64% to 93%) | 12 | 20 (100%) | 0.58 |
| secondary (control) | 318 | 37% | 49 | 19 | 39% (12% to 64%) | 11 | 26 (92%) | 0.09 |

Of the 9 confident calls that were wrong on biomass, chloride was elevated in 5 and at or below its median in 0.

Rank correlation between factors: biomass-chloride 0.08, biomass-secondary -0.10, chloride-secondary -0.03.
