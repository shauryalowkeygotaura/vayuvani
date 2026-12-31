# Would a complaint trial show that reports stop burning? Not with these places

**Verdict (31 Dec 2026): do not run it as designed.** The idea was to report a random half of the repeat-burning places now and the rest later, then let satellites count. Even after 26 weeks, the best design would notice a halving of burning only about 1 time in 3. The target, fixed beforehand in [BURN_TRIAL_RULES.md](../attribution/validation/BURN_TRIAL_RULES.md), was 8 in 10. So this is not a pre-registration, and nothing has been filed.

**In plain words:** burning would have to fall by about 75% to 85% on average, counting every report the agency ignores, before 26 weeks of satellite data could show it. At 8 weeks it is about 90% or more.

## Why: these places change a lot on their own

Real past dates, nobody reported, 26 weeks, against each place's own pace in the year before:

- A quarter of places fell to 0.35 times their pace or less. A tenth fell to 0.12 times.
- A quarter rose to 1.5 times or more.
- About 1 in 8 had no burning day at all.

**So a "we reported it and it stopped" story proves nothing.** One place in four drops by about two thirds with no report.

## Result

Trials replayed from real start dates (every 4 weeks from December 2023), choosing places only from what was known on that date. This gives 17 to 29 places, not 32, because the list is chosen again each time and circles that overlap are merged (today's list becomes 27). Season, cloud and the natural fall after picking busy places are all in the real dates.

Smallest drop found 80% of the time. First number: every report cuts burning evenly. Second: some places stop fully and the rest ignore it.

| Design | 8 weeks | 12 weeks | 26 weeks | Finds a halving at 26 weeks |
|---|---|---|---|---|
| Simple half and half | 89%, over 90% | 83%, 89% | 74%, 85% | 33%, 27% |
| Paired by burning rate | over 90%, over 90% | 87%, 89% | 78%, 89% | 26%, 24% |
| Stepped, everyone reported | over 90%, over 90% | over 90%, over 90% | 84%, over 90% | 29%, 22% |
| Simple, looser entry (3+ days, 50 to 69 places) | 81%, 85% | 78%, 82% | 68%, 78% | 38%, 41% |
| Stepped, looser entry | over 90%, not run | over 90%, over 90% | 77%, 85% | 29%, 36% |

- With no effect, trials claimed one 2% to 8% of the time. Every usual-entry design stayed at or under the 7% limit.
- Each percentage is from about 100 to 370 replays, so it can be off by 3 to 10 points. No design is close enough to 80% for that to matter. The start dates overlap and cover only three years.
- Regression to the mean is small on average (23.0 burning days a year before, a pace of 22.7 after), probably because detections also grew over these years. For single places it is large, as above. It hits both halves of a random trial alike, so it costs power, not fairness.

Checked afterwards, so weaker evidence: a different test (logs) gave 83% and 70%; merging only within 1 km, as the published list does, gave 73% and 85%. Neither saves it.

## What would make it work (added after the result, exploratory)

1. **About 100 places as busy as these, for 26 weeks.** That finds a halving 94% and 80% of the time. With 60 places it is 77% and 61%. This was simulated by drawing the same places again, so real new places could be worse. Delhi's surroundings do not have 100: it means using the whole Indo-Gangetic plain, with many more agencies.
2. **A year does not rescue 25 places:** still 68% and 82%. A hundred places for a year would show 39% and 48%.
3. **Two-week turns, with a narrower question.** Every two weeks, each place that has just burned gets a coin: report now, or not this turn. Each place is compared over many turns. If a report quiets a place for only two weeks, the looser list (about 60 places) finds a halving 91% and 75% of the time in 26 weeks: near, not a pass. If the effect lasts longer, unreported turns are quiet too and the test goes blind (57% and 48% at four weeks). It cannot answer "does burning stop".

Even these assume a halving. The closest evidence suggests complaints sent privately do less than that (below). Sharing nearby inspectors between reported and unreported places would hide more.

## What to do instead

Report every place, with no hold-out, when Shaurya approves it. Log the date, channel, ticket number and reply for each. That gives an honest result needing no satellites: **how many reports got an answer, how fast, and what the agency said it did.** Show the burning days beside it, never as proof the report worked. Drop or visit first the places marked "Heat?": they may be a legal furnace.

## Ethics

- A delay leaves people breathing smoke, and these places are already known. A delay is only fair if the trial can answer the question. This one cannot, so holding back reports is not justified.
- Were a bigger trial possible, only a stepped order would be defensible: everyone reported within the trial, no wait longer than filing by hand would need anyway, and any fire near homes, a school or a hospital reported at once and left out of the random order. Stepping has a price: it was the weakest design here.
- Fire dates do not show who lit a fire. A report must say "heat was detected here on these dates", name nobody, and ask for a visit. Enforcement can land on waste pickers and night guards burning for warmth.
- People living nearby are affected and were not asked. An ethics board should see any real trial first.

## Official channels, checked 31 Dec 2026

| Where | Places | Channel | Checked |
|---|---|---|---|
| Any, NCR | 32 | SAMEER app (CPCB): register and track an air complaint. CPCB passes it to the agency | [Play Store page](https://play.google.com/store/apps/details?id=com.cpcb) opened, updated 30 Oct 2026. [CPCB's guide](https://www.cpcb.nic.in/air/Citizen_Guideliines_Air_Complaints.pdf) seen only through a search summary, which also lists a web form and aircomplaints.cpcb@nic.in |
| Haryana (HSPCB) | 20 | [CM Window / Jan Samvad](https://cmharyanacell.nic.in/), linked from [HSPCB](https://hspcb.org.in/). The page says to register in person at a counter in the DC or SDM office | Opened. No complaint form was found on HSPCB's front page |
| Uttar Pradesh (UPPCB) | 5 | [Public Grievances form](http://uppcb.com/grievance/Grievances/GrievancesComplaint), linked from [UPPCB](https://uppcb.up.gov.in/en); or [Jansunwai](https://jansunwai.up.nic.in/) | Both opened, nothing sent |
| Delhi, MCD | 4 | MCD 311 app, or call 155305 | Listed on [MCD's site](https://mcdonline.nic.in/portal) |
| Delhi, DPCC | 2 | Green Delhi app | Named on the [Environment Department site](https://environment.delhi.gov.in/). DPCC's own site did not open |
| Rajasthan (RSPCB) | 1 | [Rajasthan Sampark](https://sampark.rajasthan.gov.in/), 181 | Front page opened only |

Agency follows from location only. Four places (3, 10, 15, 20 in the list) are within 1 km of a state border, and Delhi land may belong to another body. Check before filing.

## Earlier work, and what would be new

A quick search, not a full review. Abstracts and summaries were read, not whole papers.

- **China, factory appeals** ([Buntaine and others, American Economic Review 2024](https://www.aeaweb.org/articles?id=10.1257/aer.20221215)): random appeals about factories over the limit. Public social-media appeals cut violations substantially; private ones did "more modest" good. The apps above are private. Nearly 25,000 polluters, against about 30 places here.
- **India, extra inspections** ([Duflo and others, Econometrica 2018](https://www.nber.org/papers/w20590)): inspections of Gujarat plants were doubled at random. More citations, no significant fall in average pollution.
- **Uganda, waste reports** ([Kampala, JPART](https://academic.oup.com/jpart/article/31/1/108/5865790)): residents of 100 neighbourhoods sent 23,856 text reports in about nine months. Informal waste piles did not shrink.
- **Punjab, paying farmers not to burn** ([Jack and others](https://gceps.princeton.edu/wp-content/uploads/2023/03/wp307_Jayachandran-et-al_money_not_to_burn_23mar.pdf)): random, scored by satellite, but it tested payments, not complaints.

**New, if it could be run:** random complaints about open burning in India, scored by satellite and not by the agency's own "resolved" mark. No such trial was found. Random complaints and satellite-scored burning trials each exist already; only the combination is new.
**New now:** the measured size of the problem, that a quarter of repeat-burning places drop by about two thirds unprompted, so before-and-after claims about single places mislead.

## Run it again

`python -m attribution.validation.burn_trial power --fires PATH --weeks 26 --reps 10` (about a minute; `--entry looser`, `more`, `check` and `turns` give the other numbers; fixed seed 20261231). `fires.pkl` is not in the repo: `validation/site_data.py` fetches it.
