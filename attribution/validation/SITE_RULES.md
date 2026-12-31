# Pass rules for the smoke detector and the exact-place detector

Written 2026-12-26 and committed before either detector was built or scored.
Results go in SMOKE_REPORT.md and SITES_REPORT.md, pass or fail.

## A. Farm smoke using wind higher up

Method, fixed in advance from physics, no constant fitted to any answer:
- Air is traced back 72 h from Delhi, hourly, through 925 hPa wind (about 750 m up).
- Every satellite fire outside 60 km of Delhi emits from 2 h before to 10 h after it is seen.
  PM2.5 emitted = fire power x 0.368 kg/MJ x 8.3 g/kg.
- A fire adds to the arriving air by a Gaussian of width 15 km + 15% of the distance travelled,
  mixed through 1000 m, with a 48 h lifetime.
- A day is "farm smoke" when the estimate averages 10 ug/m3 or more.

Truth: the share printed in newspapers from the government's DSS model
(`reference/dss_daily.csv`). DSS is a model too, with known faults, so agreeing with it is not
proof. The constants are not adjusted to match it. 2025 decides; 2024 is reported beside it.

Pass, all on 2025:
1. Spearman correlation of daily estimate and DSS share >= 0.5.
2. That correlation beats 95% of placebos (same fires, trajectories rotated about Delhi or
   shifted by 5 or more days).
3. Flagged days: precision >= 80% and recall >= 50% against DSS >= 10%.

If 1 and 2 pass and 3 fails, it may be shown as a ranking ("more or less smoke than usual"),
never as a yes or no.

## B. Exact places that burn (satellite heat)

Method: VIIRS 375 m detections in the station area are grouped into places (within 500 m).
A "repeat place" has heat on 3 or more separate days in the training year.
Train: 1 Dec 2023 to 30 Nov 2024. Test: 1 Dec 2024 to 30 Nov 2025.

Pass:
1. At least 80% of repeat places have heat again within 750 m in the test year.
2. That rate is at least 3 times the rate at placebo places (the same places moved 3 km in 8 directions).

This proves heat at a place on named dates. It does not prove what burned or who did it.

## C. Does a named place make the air worse?

Method: for a place and a station within 10 km, compare the station's excess over the city median
at the same hour when wind blows from the place (within 30 degrees, wind >= 1 m/s) with other hours,
after removing the station's own hour-of-day pattern. The season is split into two halves.
A place is "linked" when the rise is positive and p < 0.05 after false-discovery control (10%) in
the first half, positive with p < 0.05 in the second half, and at 2 or more stations in different
directions. p comes from sliding the wind series against the air series by whole days.

Pass:
1. On placebo places (moved 3 km or more, to spots with no listed site), at most 5% are linked.
2. A synthetic plume of 20 ug/m3 added to the real series at real places is found at least 50% of the time.
3. Real places are linked more often than placebo places.

If C fails, no page or complaint may say a named place caused a station's reading.

## What each result allows

| Result | A complaint may say |
|---|---|
| B only | "Satellites saw heat at these coordinates on these dates. Please inspect." |
| B and C | the above, plus "readings at stations X and Y rise when wind blows from there" |
| neither | nothing about a named place; the "unverified guess" wording stays |

Existing email gates do not change.

---

# Round 2 (written 2026-12-26, after round 1 failed, before touching the years it uses)

Round 1 failed all three parts. Its numbers stay in the reports. What it showed: the smoke
estimate had the right pattern but far too small an amount; places with heat on 5 or more days
came back, places with 3 did not; ten weeks of air data finds a real 20 ug/m3 plume only a third
of the time. Each change below is tested only on years not looked at before.

## A2. Farm smoke
- One change: emissions x 3.4, the published correction for smoke estimated from satellite fire
  power (Kaiser et al. 2012, GFAS, doi:10.5194/bg-9-527-2012). Not fitted here.
- Truth: daily shares printed from SAFAR in Oct-Nov 2021 and 2022 (a different system from DSS).
- Placebos: the daily estimate slid 5 or more days against the truth, and paths rotated 60 degrees or
  more. (Round 1 moved only the fires in time and kept the true wind, so it left most of the
  signal in. That was a badly built placebo; its result still counts as a round 1 fail.)
- Pass: correlation averaged over the two years >= 0.5 and above 95% of placebos. Yes/no flag as in
  round 1 (precision >= 80%, recall >= 50% against a share of 10% or more), and it needs at least 5
  days under 10% to count as tested.

## B2. Places that burn
- A place needs heat on 5 or more separate days in a year, low-confidence detections dropped.
- "Again" now means heat on 3 or more separate days in the next year within 750 m. (Any single
  detection was too easy: random spots managed it 40% of the time.)
- Train 1 Dec 2021 to 30 Nov 2022, test 1 Dec 2022 to 30 Nov 2023.
- Pass: at least 80% again, and at least 3 times the placebo rate.

## C2. Does a place make the air worse?
- Same test and same pass marks as C, on a full unseen year: 1 Dec 2023 to 30 Nov 2024.
- Candidates: the listed sites plus the repeat-heat places.

Changed 2026-12-26, before scoring C2: OpenAQ's archive holds one station for Dec 2023 to Nov 2024,
so the test cannot run on that year. It moves to 1 Mar to 30 Nov 2026 (about 53 stations, not used
by this test before). Repeat-heat places come from 1 Dec 2024 to 30 Nov 2025. Nothing else changes.

## C3. Last attempt, SO2 (written after C2 failed, before running)
C2 on PM2.5 found the fake plume 89% of the time and linked no real place. SO2 comes mostly from
coal, furnace oil and kilns, so one factory should stand out more. Same test, period and pass marks,
with a 10 ug/m3 fake plume. Candidates: industrial, power, kiln, landfill and repeat-heat places only.
This is the third try at the question. If it fails, the claim is dropped, not re-cut.

## D. Exact fire pins from Sentinel-2 (written 2026-12-26, before scoring)
Seen while designing: eight places, 15 Oct to 26 Dec 2026. Deciding data: Oct and Nov 2025, whole NCR box, never opened.
- **Pin:** touching 20 m pixels where band 12 beats band 11 by 1,000 (reflectance x 10,000) and by 1.3 times,
  not in cloud. Pin = heat-weighted centre.
- **D1, real fires:** pins with a same-day VIIRS fire within 500 m, against the same pins moved 3 km in
  eight directions. Pass: at least 5 times more often, and at least 30 pins. Many small fires are too weak for
  VIIRS, so the raw rate is reported but not judged.
- **D2, it burned:** pins on farmland-like ground (band 8A over red above 1.2 before). The next clear image
  within 15 days must be darker in band 8A at the pin than the ring 100 to 200 m away changed. Pass: true for 70% of
  pins, and for no more than 55% of moved pins.
- **Precision claim:** from pins of fixed hot sites seen on 3+ days, the spread of the pin (median distance to
  its own centre). The site may state that figure plus the ESA geolocation error, never 5 m.
- If D1 fails, no pin is published. If only D2 fails, pins are published without the word "field".

### Round 1 result (Oct and Nov 2025): fails
3,783 pins. Same-day VIIRS match 0.3%, 4.2 times the moved pins (needs 5) and only 12 matches. Ground darker
afterwards 59% (needs 70%), moved pins 48%. Pictures showed why: weak pins are roof edges, and about 40% of pins
are painted metal roofs that look the same on every pass.

### Round 2 (written before opening the data: Oct and Nov 2024, Apr and May 2026)
- **Pin:** as before, but band 12 must beat band 11 by 2,000 and be at least twice band 8A at the brightest pixel.
- **D1b:** same-day VIIRS within 500 m at least 5 times the moved pins, with at least 8 matches.
- **D2b:** the pin pixel itself darker in band 8A than its ring, next clear image: at least 65% of 200 pins, and at
  least 12 points above moved pins.
- **D3b, blind look:** 40 random pins shuffled with 20 moved pins, unlabelled heat pictures. At least 36 of the 40
  called fire, at most 2 of the 20. The judge is the same assistant that built the detector, so this is a weak check.
- Published if D1b and D3b pass. Called "burned ground" only if D2b passes too. There is no third round on these seasons.

### Round 2 result (Oct and Nov 2024, Apr and May 2026): fails
5,587 pins. D1b: 71 matches, 3.7 times the moved pins (needs 5). D2b: 63% darker (needs 65%) against 43%.
D3b: 19 of 40 called fire (needs 36), 0 of 19 moved pins (one picture did not load). In spring, factory roofs pass the test, and the same
roofs pass on many days. Useful by-product: 472 spots seen on 3+ days sit a median 3 m from their own centre,
90% within 17 m. That is repeatability, not absolute accuracy.

### Round 3, the last (written before opening the data: Oct and Nov 2023, Apr and May 2025)
- **Pin:** round 2, and the spot must have changed. Against the median of its last 3 clear images within 35 days
  (brightest of 3 by 3 pixels), band 12 is at least 2.2 times as bright, and band 12 minus band 11 was zero or less.
  No clear earlier image, no pin. Set on 100 pictures from Oct and Nov 2025 and Apr and May 2026.
- **D1c, D2c, D3c:** same marks as round 2 (5 times with 8 matches; 65% and 12 points; 36 of 40 and at most 2 of 20).
- Published if D1c and D3c pass; "burned ground" only if D2c passes. If this fails, exact pins are dropped.

---

# Round 3 for farm smoke (written 2026-12-31, before collecting the 2023 shares, downloading 2023 wind or fires, or scoring)

## A3. Does "more or less smoke than usual" hold on a year never used?
2021, 2022, 2024 and 2025 have all been scored already, so Oct-Nov 2025 cannot be a fresh test. **2023 decides.**
- Method: `engine/smoke.py` exactly as shipped (925 hPa wind, no constant changed). Paths for 28 Sep to 30 Nov 2023.
- Fires: NASA FIRMS yearly files for India, 2023, VIIRS S-NPP and NOAA-20 (free, no key), same box as before.
  They leave out Pakistan, which the earlier years included. That is a known difference, not to be corrected after scoring.
- Truth: every daily share of farm fires in Delhi's PM2.5 for Oct-Nov 2023 that a search finds printed with its date,
  from DSS (IITM), saved with its link in `reference/dss2023_daily.csv` and committed before scoring. If two figures exist for
  a day, the measured or later one is used over a forecast. No day is dropped after scoring. DSS is a model,
  so agreement is not proof.
- Placebos: the daily estimate slid 5 to 25 days either way (42), and paths rotated 60 to 300 degrees in steps of 30 (9).
- **Pass, all three:** (1) at least 12 days; (2) Spearman >= 0.5; (3) above 95% of the 51 placebos.
  Fewer than 12 days: untested, whatever the figure. Otherwise any miss is a fail.
- Also reported, not judged: the chance (one-sided permutation p) and a 95% interval. The yes/no flag failed and is not retried.

## A3b. Secondary: 100 m wind against 925 hPa
- Same fires, days and code; only the wind changes (Open-Meteo `wind_speed_100m`, `wind_direction_100m`, same source and grid).
- 100 m counts as better only if its Spearman is at least 0.10 higher and the 95% interval of the difference
  (days resampled 5,000 times) is above zero. Otherwise "no difference shown", and 925 hPa stays.
- This can never rescue a failed A3.

Truth collected 2026-12-31, before scoring: 20 days. All figures were read from search extracts of the articles, not the
pages themselves. Days with only a forecast made the day before or earlier are left out, because it is not that day's
share (23 and 24 Oct, 9, 19 and 20 Nov). Truth was picked before any 2023 smoke estimate existed.
