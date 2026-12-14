# Paper plan: hourly source calls from routine monitors, with abstention

Status (2026-12-12): benchmark table built (`attribution/validation/BENCHMARK_REPORT.md`). 4-page draft in `paper/main.tex` (PDF built by the `Build paper PDF` workflow), figure from `paper/make_figure.py`, references in `paper/refs.bib` (each resolved via Crossref or Zenodo; two Crossref mismatches fixed by hand).

## Outside critique and stress tests (2026-12-14): read this first
An independent critique (Shaurya pasted it 2026-12-14) asked for counts, baselines and leakage checks. `attribution/validation/stress.py` -> `STRESS_REPORT.md` answers them. What changed:

1. **The headline numbers were class-balanced.** 97.5% / 100% / 88.4% / 99.3% mixed "elevated" calls with the easy "not elevated" calls. Counting only elevated calls, what a card shows, burning (Rai-trained LR, 0.95) is: Rai held-out 81/90 (90%, CI 82-95%, 29 episodes), Wang IITD 79/79 (17 episodes), ASAP 36/45 (80%), MRIU 18/20 (90%, CI 70-97%, 5 episodes). Traffic: Rai 84/86 (98%), Wang IITD 84/84, MRIU 75/127 (59%).
2. **For burning, PM2.5 alone nearly matches the full model.** PM2.5-only LR has AUC 0.91 on Rai (full model 0.91) and elevated calls 45/51 (88%). Its edge is coverage (the full model makes 90 calls on Rai vs 51), not precision. The burning label tracks "it is a polluted hour" a lot. Chemistry without PM levels still reaches AUC 0.84-0.91, so there is some source signal, but the claim must be stated as "predicting elevated burning factors", not "identifying burning".
3. **Traffic is where chemistry matters.** PM-only makes almost no traffic calls (AUC 0.70-0.78), while chemistry without PM reaches AUC 0.81-0.88. But traffic fails at MRIU (75/127).
4. **Without Rai's hours:** Wang IITD burning 49/49, traffic 46/46. ASAP burning drops to 21/30 (70%), and 3/9 on days Rai never covers.
5. **Train on 2018, test on Rai 2019 (now in code):** pooled burning at 0.95 gives 66/66 in 10 episodes. Rai-2018-only makes no confident burning call at all. The shipped 0.85 episode rule was chosen on weeks that include 2019, so its 2019 "confirmation" is not independent.
6. **Isotonic-calibrated boosting matches or beats LR** on several keys (Rai burning 52/54, Rai traffic 67/67), so "LR wins on calibration" is withdrawn.
7. **Shipped model `pooled-v2` was refit on all keys including Rai 2019,** after the 2019 test, so any further 2019 claim is in-sample.
8. **Label mapping:** Rai traffic = the "Non-exhaust" factor (brake, tyre and road elements), not exhaust. Rai is PM10 elements (Xact). Wang = Traffic1+Traffic2 and SFC1+SFC2 (VOC). ASAP = "Biomass burning" only. A harmonisation table is still to write.

Fixed now: card wording changed from "95%+" to "about 9 in 10" (`answer_key.text`). Still to do before any submission: rewrite `paper/main.tex` around elevated-call counts with intervals, the PM-only baseline, and the narrower claim; episode-level CV; label threshold sensitivity (1.25x, 2x); spatial radius sensitivity.

## Burning signal or dirty air? (protocol frozen in commit bdb394f before the run; `SIGNAL_REPORT.md`)
All planned comparisons are reported. LR trained on Rai only, cutoff 0.95, thresholds 1.25 / 1.5 / 2.0x.

- **Burning, absolute labels:** PM2.5 alone matches the full model's AUC (0.91 vs 0.91 Rai, 0.91 vs 0.95 Wang IITD, 0.78 vs 0.79 ASAP, 0.96 vs 0.97 MRIU). Gas-only is weaker and transfers badly (MRIU 19/46 calls right).
- **Burning, share labels** (factor's fraction of its own PMF solution): every model is near or below chance (AUC 0.16 to 0.66) and makes almost no confident calls. PM2.5 is *inversely* related to burning share at Wang IITD (AUC 0.20): on the dirtiest hours, burning's fraction falls. **Kaun cannot tell when burning is a bigger part of the mix.**
- **Burning, matched PM:** almost every confident burning call sits in the top PM2.5 tercile. Inside it, the full model beats PM-only on Rai (AUC 0.73 vs 0.65) and Wang IITD (0.90 vs 0.74), ties on ASAP (0.70) and is close at MRIU (0.91 vs 0.88). There is some chemistry signal at equal PM, but it is modest.
- **Traffic is the opposite.** Gas-only equals the full model (AUC 0.87 vs 0.86 Rai, 0.91 vs 0.90 Wang IITD), and PM-only cannot call traffic at all. The signal survives share labels (full model AUC 0.78 Rai with 27/28 calls right, 0.89 Wang IITD with 23/24) and the top PM tercile (gas-only 0.89). It still fails at MRIU (absolute 75/127; share 14/44).
- **So the source-specific result is traffic near IIT Delhi, carried by NO2, CO, SO2 and O3.** The burning call is mostly "burning mass is up, as on most polluted winter hours".
- ASAP share of CPCB PM2.5 (the secondary, unit-compatible check) agrees: AUC 0.45 to 0.62, no usable calls.

## The claim (one sentence)
Routine regulatory monitors (CPCB hourly PM, CO, NO2, SO2), with no XRF or VOC instrument, can say when
biomass burning or traffic is elevated, if the model is allowed to say "unsure": trained on one measured
source-apportionment dataset, it holds up on three it never saw.

## Why it is new (the cross-field part)
Source apportionment (PMF on Xact XRF / PTR-MS) is accurate but needs a lab instrument at one site.
Selective classification (a model that abstains below a confidence cutoff) comes from ML reliability work.
Applying it here turns 54 cheap stations into a source sensor that is right when it speaks, and
says how often it speaks (coverage).

## Contributions
1. A benchmark: 4 published answer keys (Rai 2020 Xact, Wang 2020 PTR-MS at IITD and MRIU, ASAP-Delhi PMF)
   paired hour-by-hour with CPCB data at the nearest stations. Code + pairing public.
2. The comparison table: ratio rule vs logistic regression vs random forest vs gradient boosting,
   AUC / balanced accuracy / selective precision and coverage, trained on Rai only.
3. Evidence beyond the table: Rai 2019 temporal hold-out (`NCR_REPORT.md`), 2020 lockdown direction check
   (`LOCKDOWN_REPORT.md`), and the honest negative: the first rule-based engine failed a blind test (`BLIND_REPORT.md`).

## Headline numbers (from BENCHMARK_REPORT.md, all out-of-sample)
- Burning, logistic regression: AUC 0.91 (Rai held-out weeks), 0.95 (Wang IITD), 0.79 (ASAP), 0.97 (MRIU).
  At 0.95 confidence: 97.5% / 100% / 88.4% / 99.3% precision at 40% / 32% / 22% / 42% coverage.
- Traffic, logistic regression: AUC 0.86 / 0.90 / 0.79 (Rai / Wang IITD / MRIU); selective 97.0% / 99.1% / 80.5%.
- The classic single-ratio rule: AUC 0.53 to 0.63, and NO2/PM for traffic points the wrong way at IITD (0.36).
- Gradient boosting has the highest coverage but its 0.95 calls are much less precise (poorly calibrated
  confidence): a finding for the paper, not a tuning target.

## Threats to validity (write these in, do not hide them)
- Wang IITD and ASAP share the site and part of the hours with Rai (439 of 983 and 138 of 327 hours): on those
  hours they test **label transfer** across instruments, not new air. MRIU (different site) and Rai 2019 (different year) are the cleaner hold-outs.
- All keys are winter, south Delhi / Faridabad. Nothing says it works in summer or in other cities.
- Factor definitions differ between keys (ASAP waste burning sits in a chloride factor).
- About 16 settings were tried on Rai weeks for the shipped cutoffs (`NCR_REPORT.md`); the benchmark itself
  used fixed defaults and a protocol written before running.
- Only burning and traffic are validated. Dust and industry are not claimed.

## Related work to read and cite (verify every reference before it goes in)
- Answer keys: Rai et al. 2020 (Sci. Total Environ. 742, 140332); Wang et al. 2020 (Zenodo 3931977);
  ASAP-Delhi (Zenodo 19713313); Gani et al. 2019 (ACP 19, 6843-6859).
- Closest prior work found: "Real-Time Source Apportionment of Particulate Matter from Low-Cost Particle
  Sensors Using Machine Learning" (Aerosol Science and Engineering, 2024). No code link found for it or for
  any of the 25 related low-cost-sensor papers in the scan: our public repo is a difference.
- Closest prior work (IIT Kanpur, Tripathi group): Chakraborty et al. 2026, "A framework for dynamic hyper-local
  source apportionment using low-cost sensors for real-time policy action", **published** in Atmospheric
  Measurement Techniques 19, 8077-8122 (3 Dec 2026), doi 10.5194/amt-19-8077-2026 (was the EGUsphere preprint).
  Supervised ML trained on PMF contributions, spatial and temporal transfer, several algorithms: the broad
  "real-time ML source apportionment" claim is taken. Our distinct angle is routine regulatory monitors +
  abstention + several independent instruments. Read in full before any rewrite.
- Selective classification: El-Yaniv and Wiener 2010 (JMLR); Geifman and El-Yaniv 2017 (NeurIPS).
- TODO: CSE / SAFAR / DSS source-share reports for the policy framing.

## Where to submit
- **arXiv first** (physics.ao-ph, cross-list cs.LG). New authors need a personal endorsement from an
  established author in that domain (policy updated 2026-01-21: https://blog.arxiv.org/2026/01/21/attention-authors-updated-endorsement-policy/,
  https://info.arxiv.org/help/endorsement.html). Natural endorser and co-author: Dr Shahzad Gani (IIT Delhi CAS).
- Climate Change AI workshop: the NeurIPS 2026 edition has passed (https://www.climatechange.ai/events/neurips2026).
  No 2027 call is published yet: watch https://www.climatechange.ai/events. No date until it is official.
- Student science fairs (IRIS / ISEF track) use the same work; dates come from the organiser only.

## Found while drafting
- At MRIU (6-10 km from its input stations) traffic precision falls as the cutoff rises: confidence does not
  transfer there. Supports the engine's rule of naming traffic only within 5 km of IIT Delhi.

## Next steps
1. Read the closest prior paper and 5 cited-by papers; fill Related work.
2. Draft 4 pages (CCAI workshop length): intro, data pairing, method, the table, threats.
3. Send the draft to Dr Gani with the outreach email: ask for feedback and, if he thinks it is ready, arXiv endorsement.
4. Post to arXiv with the repo link and the exact commit that produced the table.

## Benzene/toluene and dominance (2026-12-14, `attribution/validation/BTX_REPORT.md`)

- Protocol frozen and committed before the run (`btx.py` docstring).
- Availability: only R K Puram has BTX near IIT Delhi in winter 2018, Sirifort and Sri Aurobindo Marg in 2019. DL018 and DL026 report identical 2018 benzene (one stream is a copy), so MRIU has no usable BTX. Toluene levels jump about 10x between winters, so features are anomalies against each station's trailing week.
- Result: BTX does not add burning signal by the pre-set rule (needed +0.05 AUC and >= 0.70 on Rai and one more key). Absolute, Rai, UP 1.5: Full 0.93, Full + BTX 0.94. Share stays near chance with BTX.
- Dominance (target C) is untestable with Rai as the training key: burning is never Rai's largest factor. In Wang's VOC solution burning is largest on 464 of 1041 hours, in ASAP's on 61 of 424, so a dominance test needs a protocol that trains on a key where it happens.
- Paper framing: this is a measurement limit of the routine network for burning, not a modelling gap.
