# Exact fire pins from Sentinel-2: results

Rules: [SITE_RULES.md](SITE_RULES.md) part D, committed before each round was scored. Run: `python -m attribution.validation.pins_eval viirs|burned|look|spread`.

**Verdict: Kaun can place an open fire to about 20 m, for fires burning at about 11 am under a clear sky.**

| Round | Seasons | Pins | Same-day VIIRS, against moved pins | Ground darker after, pins / moved | Blind look, pins / moved called fire |
|---|---|---|---|---|---|
| 1 | Oct-Nov 2025 | 3,783 | 4.2 times (12 matches), fail | 59% / 48%, fail | not run |
| 2 | Oct-Nov 2024, Apr-May 2026 | 5,587 | 3.7 times (71), fail | 63% / 43%, fail | 19 of 40 / 0 of 19, fail |
| 3 | Oct-Nov 2023, Apr-May 2025 | 719 | **10.1 times (24), pass** | **84% / 47%, pass** | **40 of 40 / 0 of 20, pass** |

Round 1 was fooled by roof edges and painted metal, round 2 by sunlit factory roofs in spring. Round 3 compares each
spot with its own last three clear images: a roof is always bright, burning ground was not.

## How exact
- A pixel is 20 m wide. 472 fixed spots seen on 3 or more days (round 2) sat a median 3 m from their own centre, 90% within 17 m.
- That is repeatability. The image itself can be shifted: Copernicus specifies under 12 m for 95% of cases.
- So the site says "about 20 m". It must not say 5 m. No free satellite image supports that.

## Limits
- The pictures were judged by the assistant that built the detector. Nobody has visited a pin.
- Only 3.3% of pins also have a same-day VIIRS fire within 500 m: most are too small for it, or were out by then.
- One look every 2 to 5 days. Night fires, cloud, thick haze, and fires out by 11 am are missed. The places that burn at
  night on 109 days a year may never show a pin.
- A fire that burns at every pass is dropped along with the roofs.
- A pin is not an owner. Free field outlines (Fields of The World 2025) cover only 32 of 7,818 first-round pins here.
