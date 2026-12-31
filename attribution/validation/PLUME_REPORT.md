# Plume test result: PASS

Rules were fixed in PLUME_RULES.md before any score. Scored once, on 31 December 2026, NO2 only.

**From space, the air downwind of the two power plants at Jharli, Jhajjar holds more NO2 than the air upwind.**

| Check | Needed | Got |
|---|---|---|
| Usable days | 30 | 80 |
| Decoys with enough days | 20 | 62 |
| Mean downwind minus upwind | above zero | 3.4e-05 mol/m2 |
| Lower end of 95% interval | above zero | 3.0e-05 mol/m2 |
| Decoys beaten | 95% | 100% |
| Shuffled winds beaten | 95% | 100% |

Median decoy: -8e-07 mol/m2, close to zero.

## What this does and does not show

- It shows that this site emits NO2 that is visible as a downwind plume, winter 2021-22.
- It does **not** show the site's share of Delhi's PM2.5, nor that it broke any limit.
- The two plants cannot be told apart.
- It is one winter, five years ago. It says nothing about today.
- Large power plants are known NO2 sources. The value is a working method, not a surprise.

## Data gaps

150 daily files were read for 151 days. 16 January 2022 failed to read (IndexError). Days with cloud, wind
under 2 m/s or thin coverage gave no value. SO2 was not scored.

## Repeat it

    python -m attribution.validation.plumes fetch CACHE_DIR NO2
    python -m attribution.validation.plumes score CACHE_DIR NO2
