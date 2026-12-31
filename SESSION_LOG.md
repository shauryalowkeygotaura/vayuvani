# Session log

## 2026-11-01: Plan A "Kaun?" built end to end (offline)

**Built** (`attribution/`, wired and called from `attribution/run.py`):
- Ingest: OpenAQ v3 hourly (all six pollutants, unit-normalised), CPCB via data.gov.in (optional key, auto cross-checked against OpenAQ), Open-Meteo wind + boundary layer (live + archive), NASA FIRMS VIIRS/MODIS 300 km, time-of-day traffic prior.
- Engine: spike detector (7-day same-hour median + MAD), delta-ratio fingerprints, wind sector + CBPF, regional/local split with upwind-fire cone, NMF factors, confidence grading with caps.
- Publish: static JSON feed, Leaflet page (`public/index.html`, SRI hashes verified from the npm tarball), GitHub Pages deploy; "Kaun?" voice line appended in `advisory/generator.py` (template, no LLM).
- Routing: agency map, SVG evidence packs, `complaint_queue` with one-tap GitHub Actions approval; nothing is ever sent automatically.
- Validation: backtest report vs CSE seasonal shares, Diwali 2025 / stubble window, DSS (when a CSV is supplied), sub-grid spike count.
- Infra: `supabase/kaun_schema.sql`, `.github/workflows/kaun.yml` (hourly at :17, checkpoint via actions/cache), `kaun-approve.yml`, pre-flight gate, checkpoint, exit codes 0/1/75.

**Verified:** `python -m pytest attribution -q` = 45 passed. Synthetic end-to-end run recovers all four injected spike types (traffic, burning, dust, industry) with the right top source; noise spikes grade low.

**Not verified / blocked:**
- Zero live API calls: this cloud session's network policy blocked api.openaq.org, firms.modaps.eosdis.nasa.gov, api.open-meteo.com, data.gov.in and the Supabase host. Parsers are written against documented formats and tested on fixtures only.
- `kaun_schema.sql` not applied to Supabase.
- CPCB key: `CPCB_API_KEY` was empty in the session. Whether data.gov.in `pollutant_avg` is a concentration or a sub-index is unverified; the runner guards with a cross-check.
- Pre-existing failures in `pipeline/` tests (3), unrelated to this work: `test_pm25_severe` expects 500 for 400 ug/m3 (the breakpoint table gives 460), and two cleaner tests expect a `timestamp` key.

**Next step:** run `supabase/kaun_schema.sql`, add the GitHub secrets, enable Pages (Source: GitHub Actions), dispatch "Kaun hourly attribution" once, then run the Oct-Nov 2025 backfill and the backtest.

## 2026-11-01 (session 2): reorg, phone line, autonomous reporting, multi-variable fusion, first live data

**Goal change (Shaurya):** anyone can call, hear AQI + where it comes from; reports go to departments autonomously.

**Built**
- Repo reorganised: `reporting/` (out of attribution), `voice/`, `api/`, `supabase/migrations/00N_*.sql`, `legacy/` (n8n), `requirements.txt` (webhook, stdlib) vs `requirements-engine.txt`, root `pyproject.toml` pytest config. Old 15-min cron retired to manual (it shared the OpenAQ key's 60/min limit).
- `public/data/now.json`: NAQI per station (24 h / 8 h means, >= 16/24 h, >= 3 pollutants incl. PM).
- Phone line: VAPI webhook (`voice/vapi.py`, Vercel `api/vapi.py`), tools `get_air_quality` and `report_pollution`, gazetteer + Nominatim geocoding, Hindi/English templates, caller numbers hashed. `voice/assistant.json` + `voice/setup_vapi.py`.
- Autonomous reporting: `reporting/citizen.py` (caller clusters), `reporting/digest.py` (one email per agency per day, SMTP), `kaun-report.yml` daily. Gated: `KAUN_AUTO_SEND=1`, verified recipients only, caps, kill switch, no double-send. CLAUDE.md rule updated to match.
- Fusion source model (`attribution/engine/fusion.py`): 8 evidence terms over 5 sources incl. new "secondary"; new station variables NO, NOx, RH, temperature; per-pollutant CBPF; OSM upwind land use (`ingest/landuse.py`); station-measured wind preferred over modelled.
- NEXT step 1 done (pipeline tests fixed; PM2.5 severe ceiling unverified, test narrowed). Step 5 done (second signals, station wind). Step 6 alert done.

**Verified LIVE this session (network partly opened)**
- OpenAQ, Open-Meteo, FIRMS reachable. Real-response fixtures saved in `attribution/ingest/fixtures/`. Live 8-day ingest into a local store: 54 stations, 6,681 station-hours, 5,282 station-wind hours, 327 fires; engine + publish ran end to end; city median NAQI 296 (33 fresh stations).
- Live-API bugs found and fixed: dead locations with null datetimeLast; duplicate sensors per pollutant (old dead + new); low-cost non-monitor sites; hours run :30-:30 UTC; partial-coverage hours; OpenAQ data lags 2-3.5 h (stale threshold raised to 4 h).
- Finding: rule-based fingerprints called 43/69 spikes "biomass" because post-monsoon air is fine-dominated everywhere. Added station-relative fine fraction and the secondary class; full fusion with RH/NO pending the second live run (see below).

**Blocked / not verified**
- Supabase: 502 from upstream (project likely paused). data.gov.in: connection reset. Overpass, cpcb.nic.in, dpcc.delhigovt.nic.in, traffic.delhipolice.gov.in: blocked here. So: no DB writes, land use is fixture-only, agency emails unverified (all `verified: false`).
- No VAPI/SMTP credentials: phone line and email sending tested with fakes only.

**First live snapshot with full fusion (local store, 2026-11-01 ~08:00 UTC, NOT validated)**
- Variable coverage over 8 days: PM2.5 93%, PM10 88%, NO2 94%, SO2 79%, CO 91%, O3 93%, NO 92%, RH 78%, temp 71%. Land use: none (Overpass blocked here; fills in CI).
- 79 spike windows in the last 48 h across 54 stations. Top source: biomass/garbage burning 36, regional background 19, traffic 12, dust 6, industry 4, secondary 2. Confidence: high 3, medium 49, low 27.
- Before fusion (rules only) the same data gave biomass 43/69. Changes that moved it: station-relative fine fraction, the RH/secondary term, NO fraction, rebalanced fingerprint weight, and "transported smoke" now needing >= 2 m/s steady 24 h wind (it fell from 11 to 0 in this stagnant window, which matches CSE's small stubble share but proves nothing).
- Live data bugs found: OpenAQ CPCB "nox" sensors mislabelled (ppb tag, values ~1000x low, inconsistent with NO + NO2), so they are dropped and NO fraction comes from NO and NO2.
- Phone answers on the live feed: 0-3 ms from the gazetteer, 433 ms with a Nominatim lookup.
- Did NOT merge PR #1: Supabase is down (502), so the hourly cron on master would fail its pre-flight every hour and open alert issues. Merge after the Supabase project is restored and migrations 002-004 are run.

## 2026-11-07 (local laptop): first full live hourly run, KAUN_STORE=local

- Supabase project was DELETED (NXDOMAIN); Shaurya is creating a new one. Old "VayuVani AQI Pipeline" workflow disabled on master (it was green while every write failed).
- Pre-flight fix (058d5fe): skips Supabase under KAUN_STORE=local; unreachable project gives a fix message, not a traceback.
- Live run: exit 0. 54 OpenAQ stations, 311 station-hours (window 2026-11-06 18:00 to 11-07 03:00 UTC), 1,512 Open-Meteo wind hours, 549 FIRMS fires. 0 attributions: expected, the spike detector needs the 7-day baseline, so run the backfill first.
- **Slow ingest:** OpenAQ took ~14 min for a 9-hour window (per-sensor calls under the 60/min key limit). The hourly CI job must fit inside its timeout: check `timeout-minutes` in kaun.yml and consider fetching only new hours per sensor.
- **Overpass:** overpass-api.de returned 406 for every station, then timeouts; mirrors (private.coffee, kumi.systems) returned 429/timeouts. Cause not confirmed. Added an identifying User-Agent to `attribution/http.py` (OSM etiquette; Nominatim already had one). Land use degrades gracefully (0 refreshed, 54 due). Suggest: mirror fallback list + POST queries + cache land use for 30 days (it barely changes).
- Decisions 2026-11-05 in NEXT.md still apply (Pipecat phone, report board primary).

## 2026-11-13 (local laptop): kaun-0.2, the cause engine

Shaurya's ask: "pin point exactly what is causing the pollution, other than just cars; not location but the cause; autofill all forms; see progress; expand from Delhi to India."

- **Root bug found on live data:** `SupabaseStore.select` paged with OFFSET and no ORDER BY, so Postgres returned heap-ordered pages that overlapped: 832 duplicate rows out of 5,832 wind rows loaded, ~15% missing. 34 of 86 spike windows therefore had no wind at all, which silently disabled the land-use and wind-signature terms and left `sector` null on 85% of cards. Fixed (order by the natural key), test added.
- **Land-use v2** (`attribution/ingest/landuse.py`): more source types (works, kilns, crematoria, depots, highway construction), 2 km neighbourhood totals, named features with distance/bearing, Overpass mirrors tried in turn with POST (overpass-api.de 502s most of the day; z.overpass-api.de answers in ~25-45 s), `python -m attribution.ingest.landuse snapshot` writes `fixtures/landuse_delhi-ncr.json` and fills the store. Bawana check: industrial Sectors 1-4 at 0.9-2.4 km N/NE, Pragati-III gas plant 3.0 km NE, Ramky WtE 3.1 km NE.
- **Fusion:** calm-air branch of the land-use term (neighbourhood vs fleet mean). **Regional profile** (`regional.regional_profile`): mechanism from city-mean wind (< 1.5 m/s) and mixing-height ratio (< 0.6) or upwind fires + carrying wind; composition from the fingerprint + humidity terms on the city-median excess. **Cause block** (`attribute.build_cause`) and new summaries. Routing via `agencies.routing_source` (local part >= 40%).
- **Live result (12 Nov, 70 windows, before land-use v2 grids existed):** every window `stagnation` (wind 0.3-0.5 m/s, mixing height 50-95% of normal); cause tops: traffic 43, burning 25, dust 1, industry 1; e.g. Ashok Vihar "~65% region-wide: stagnant air trapped the city's own emissions (wind 0.5 m/s, mixing height 68% of normal); the shared air looks like traffic exhaust 63% + burning 37%; ~35% local: burning (calm air: close by)".
- **Regions:** `regions.py`, `KAUN_REGION`, migration 005 (`attributions.cause`, `kaun_stations.region`, applied via the Management API), workflow input; only the Delhi run deploys Pages.
- **Command center:** KAUN tab shows the cause block with candidate sites and map links; CPCB's form is dead so "fill" opens CPGRAMS / UP Jansunwai / Delhi PGMS; extension + userscript + bookmarklet v2 fill any portal form by field identity (one write per field, never captcha/OTP/password/file, nothing submitted), payload survives the login redirect for 2 h. Verified in Chromium on pgportal.gov.in/Registration.
- 136 tests pass. PR #4 opened; `gh pr merge` is blocked by the local permission classifier, so Shaurya merges.

**Honest limits added to docs/KAUN.md:** regional composition is a mix estimate; OSM candidates are places to look, not accusations; calm air gives no direction.

**Not done / next:** Oct-Nov 2025 backfill (Step 4); Pipecat phone (Step 10); report board (Step 11); a second region needs its own 7-day baseline; the portals are login-gated so the extension cannot be tested past the registration page without Shaurya's account.

## 2026-11-18/19: blind test, CO bug, London answer key

- Blind test (`attribution/validation/blind.py`): local source calls agree with no independent witness in Delhi (twins 34% = chance). Factor labels made station-relative (PR #6, merged).
- CO bug: OpenAQ's CPCB CO is mg/m3 tagged "ppb"; all Delhi CO was ~1000x low. Fixed + 11,506 rows corrected in Supabase (SQL via Management API, `co < 0.05` guard).
- London AURN answer key (13 sites, 2014-2023): current method 58% on 55 events; learned absolute ratios 78-91% held-out; toluene/benzene ~97% (21 burning hours). London model does not transfer to Delhi (99% burning).
- CPCB CCR serves BTX/NH3 behind captcha + encrypted API: not scraped. Added BTX/NH3 to the DPCC RTI draft. Answer-key requests (Gani email, RTI) are a P1 handoff in the command center.
- PR #7 open (CO fix + London tests). Next: Delhi labels -> Delhi-calibrated model with abstention.

## 2026-11-20: Delhi answer key, measured-source check wired
- Built `attribution/validation/delhi_rai.py`: IIT Delhi Xact PMF factors (Rai 2020) vs CPCB hourly at 3 nearby stations.
- Per-source "elevated?" models with abstention reach 95%+ on held-out weeks for burning (97.4%) and traffic (97.0%).
- Wired `attribution/engine/answer_key.py` into the engine: Delhi cards name a source only at >= 95%, else "unsure"; scope stated.
- Verified: 143 tests pass; end-to-end replay 23/23 calls matched measured sources (in-sample).
- Next: get a second answer key (another site/season) to test transfer beyond IIT Delhi; BTX/NH3 would lift dust and industry.

## 2026-11-20 (later): more answer keys
- `attribution/validation/more_keys.py`: shipped model scored on Wang 2020 VOC PMF (IIT Delhi, MRIU Faridabad) and ASAP-Delhi PMF (IIT Delhi). Untrained, out-of-sample.
- IIT Delhi VOC key: 84/84 traffic, 79/79 burning. MRIU: burning 18/20, traffic 75/127. ASAP burning 36/45 (definition gap: waste burning in its chloride factor).
- Engine change: outside 5 km of IIT Delhi only burning is named; traffic suppressed. 144 tests pass.
- Next: Faridabad/Gurugram keys with closer monitors; any key outside south Delhi.

## 2026-11-23
- Repo made public after a full-history secret scan. README cut to 16 lines.
- `validation/ncr.py`: pooled answer keys and 3h episodes. Burning model is now `pooled-v2` with a 0.85 cutoff for spikes of 3h or more. 2018->2019 test: 99.2% right, 69% coverage (was 40%). Traffic unchanged.
- `validation/lockdown.py`: traffic calls fell at 29/39 NCR stations in the 2020 lockdown.
- Next: NCR-wide answer keys (Gani email, DPCC RTI); stubble/dust event labels.

## 2026-12-12: paper benchmark (from an IG reel on getting student research cited)
- `attribution/validation/benchmark.py` + `BENCHMARK_REPORT.md`: ratio rule vs logit / RF / HGB, trained on Rai 2020 only, scored on held-out Rai weeks + Wang IITD, ASAP, Wang MRIU (unseen). Burning logit AUC 0.91/0.95/0.79/0.97; traffic 0.86/0.90/0.79. Single-ratio rule 0.36-0.63. HGB: most coverage, worst 0.95 precision (calibration).
- Caveat written into `docs/PAPER.md`: Wang IITD and ASAP share hours with Rai (label transfer, not new air); MRIU + Rai 2019 are the clean hold-outs.
- `docs/PAPER.md`: claim, contributions, threats, related work, arXiv endorsement (personal endorser needed since 2026-01-21 policy; Dr Gani is the natural one), CCAI 2027 call not published yet.
- 148 tests pass. PR #11 (files uploaded via gh API; local `paper-benchmark` commit 1361f7e is the same content, git push hung).
- Next: read the closest prior paper (Aerosol Sci. Eng. 2024, real-time SA from low-cost sensors), draft 4 pages, send to Dr Gani with the outreach email.

## 2026-12-12 (later): paper draft
- `paper/main.tex` (4 pages + refs), `paper/refs.bib` (13 refs resolved via Crossref/Zenodo; Crossref mis-matched Geifman 2017 and El-Yaniv 2010, fixed by hand), `paper/make_figure.py` -> `fig_coverage.pdf`. PDF built by `.github/workflows/paper.yml` (green), copy in vault `Deliverables/vayuvani-paper-draft-2026-12-12.pdf`.
- New finding: at MRIU traffic precision falls as the cutoff rises (confidence does not transfer 6-10 km away). Overlap with Rai training: Wang IITD 439/983 h, ASAP 138/327 h (stated in Limitations).
- PR #11 and #12 merged.
- Dr Gani already replied 25 Nov (Notes/todos.md): end of semester, asked to email again in early March 2027 in the SAME thread. The new-thread Gmail draft was deleted; send the paper then, as the reply, with the MRIU/away-from-IITD results as the new thing.

## 2026-12-21: paper rewritten around the narrower claim (uncommitted, branch `kanpur-soot-baseline`)
- `paper/main.tex`, Figure 1, `docs/PAPER.md`, `docs/KAUN.md`: elevated-call counts with episode intervals, PM2.5-only and gas-only controls, average mix, Kanpur (did not pass), black carbon (no gain).
- Withdrawn: "MRIU traffic precision falls as the cutoff rises" (class-balancing artefact; see `docs/PAPER.md`).
- Verified: table cells match the reports; citations, refs and table columns check out; validation tests pass. Not verified: PDF compile (CI does it on push).
- Next: push to build the PDF, proofread it, then episode-level CV and radius sensitivity.

## 2026-12-26: finish pass
- Found: OpenAQ has had no Indian station data since 05:00 UTC 25 Dec, while hourly runs stayed green. Runs now skip dead stations, the site says the feed is down, and the workflow opens an issue. The CPCB fallback needs a real key.
- Built: Oct-Nov 2025 backtest (84,089 station-hours, 2,596 spikes), PM2.5 outlook with a live score, gap refill from the archive, report board, share pages, new Hindi/English site with near-me and browser voice, second cron slot with a guard.
- Fixed: Noida, Ghaziabad and Faridabad spikes were routed to Delhi agencies. Tests could write fake pages into `public/` just before CI published it; tests are now walled off from the site folder and the network.
- Honest negatives: farm-fire smoke rule cannot fire in winter; the outlook is not proven better than "same as the last day".
- Verified: full test suite; full run on live reads with writes held in memory (715 attributions, 558 cards, 11 min including a one-time refill); pages checked in Chrome at phone and desktop size. Voice input was not tested with a real microphone.
- Next: data.gov.in key, then the wind-aloft smoke test.

## 2026-12-26 (later): exact places and farm smoke
- Built: places that keep burning (satellite heat, coordinates, dates, right state's agency, queued report when hot again), farm smoke from 925 hPa wind, FIRMS key masking in logs.
- Rules were committed before scoring. Round 1 failed on all three parts. Round 2 on unseen years: burning places pass (23 of 28), farm smoke passes as a ranking only (0.56 on 14 days).
- Failed and dropped: linking a station's reading to a named site, on PM2.5 and SO2.
- Snapshot today: 43 places, 8 hot in the last 48 h, 28 of them in Haryana. The busiest had heat on 109 nights in a year (28.74381, 76.9282, Bahadurgarh).
- Next: a field photo at two or three of these spots, and verified agency addresses.

## 2026-12-26 (evening): fires pinned to about 20 m
- PR #21 merged (contains #20). Live hourly run 51938385326 passed: 43 burning places on the site.
- Built: every new Sentinel-2 image is scanned for open fires, shown on the reports page and queued for approval.
- Two designs failed on unseen seasons (roofs). The third compares a spot with its own past and passed on Oct-Nov 2023 and Apr-May 2025: 40 of 40 against 0 of 20 in a blind look, 10.1 times the same-day VIIRS matches, ground darker after at 84% against 47%.
- Not possible with free data: 5 m accuracy, night fires, naming the owner.
- Next: photograph 10 pins.

## 2026-12-26 (night): factories
- PR #23 merged; live run 51951048416 passed with 640 exact fires on the site.
- Checked brick kilns: the satellites used here show no more heat on kilns than 1 km away, even in the legal season. No kiln reports.
- Built: named factories over their own chimney limit, from the public DPCC and HSPCB pages. First live read: 163 units reporting, 1 over at that moment, 32 silent for a week or more. A GitHub runner can reach both sites.
- PR #24 merged. Live run 51956008257 passed: factory step 67 s, 163 units reporting, 0 listed, 32 silent. The run took 17 minutes because OpenAQ was slow (about 10 of them).
- Tightened the Haryana time limit: it is now checked before every request, not only between factories.
- Next: look at the first day of names for false alarms before approving any factory report.

## 2026-12-31: would a complaint trial on burning places work?
- No, not with these places: at 26 weeks the best design finds a halving about 1 time in 3 (needs 8 in 10). See docs/BURNING_TRIAL.md.
- A quarter of places drop by about two thirds with no report, so one before-and-after story proves nothing.
- Next: Shaurya decides whether to report every place with no hold-out. Nothing was filed.
