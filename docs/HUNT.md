# Can a student find the site with cheap sensors?

**In simulation, yes for one strong, frequently running site, using one sensor carried on foot or by cycle. No field data exists yet.** Two sensors left either side of the site do not work.

Run: `python -m research.hunt_sim`. One low source (0.3 g/s, on half the time), 150 ug/m3 background, shifting wind, sensor error, two mapped rival sites and one unmapped one. These inputs are assumptions, not Delhi measurements.

## Comparison (150 runs per cell; each score bar set for about 5% false accusations)

| Method | Sensors | Rough cost | Right, 4 h | Right, 8 h | Wrongly accused, 8 h: nothing / mapped rival / unmapped source |
|---|---|---|---|---|---|
| Fixed upwind/downwind pair | 2 | Rs 5,600 | 37% | 49% | 9 / 4 / 5% |
| Pair moved and swapped hourly | 2 | Rs 5,600 | 34% | 36% | 3 / 3 / 3% |
| 3 fixed | 3 | Rs 7,900 | 40% | 68% | 9 / 5 / 5% |
| 5 fixed | 5 | Rs 12,600 | 63% | 81% | 4 / 1 / 5% |
| **Walk an upwind zigzag** | 1 | Rs 3,700 | 80% | 95% | 6 / 1 / 1% |
| Cycle the same path | 1 | Rs 3,700 | 91% | 95% | 6 / 1 / 3% |
| Walk plus fixed reference | 2 | Rs 6,000 | 82% | 93% | 10 / 2 / 2% |
| Cycle plus fixed reference | 2 | Rs 6,000 | 83% | 97% | 5 / 3 / 2% |

- Differences of a few points are chance. Walking and cycling are level at 8 h.
- Just asking "is downwind 10 ug/m3 higher?" with a fixed pair accuses an innocent site 31-34% of the time and finds a guilty one 38%.
- Hours to reach 80% right: walk or cycle 4, five fixed 8, the others not within 8 (reference versions: 4).

## The rule for the field: lead of 6 after 8 hours on foot
Set on separate runs. On 1,000 fresh runs it names a guilty site 87% of the time and wrongly accuses 0.6% (nothing there), 0.2% (mapped rival), 0.1% (unmapped source 150-400 m away).

What the answer depends on most, at that rule (200 runs each):

| If instead | Right | Worst false accusation |
|---|---|---|
| Source runs 20% of the time | 42% | 2.5% |
| Source is a third as strong | 52% | 2.5% |
| Wind direction read 25 degrees wrong | 66% | 0.5% |
| Streets differ by 25 ug/m3, not 8 | 70% | 4% |
| **Another source 50-150 m away, not on the map** | 72% | **9%** |

Sensor scale error matters little (87%), because one sensor is compared with itself. The model has flat ground, no buildings and a perfectly known path. Real streets will be worse.

## One-weekend protocol
1. **Before:** pick one suspect visible from public roads. Walk the area and map every other possible source within 400 m. Two or more within 150 m: pick another site. Write the site list and this rule down, dated, before measuring.
2. **Check the sensor:** run it 2 h beside a public monitor or a second unit. If it does not follow the ups and downs, stop.
3. **Saturday and Sunday, 4 h each:** log every 30 s. Read the wind every 10 min in the open. Each hour, face upwind and walk public paths across the wind at about 350, 200 and 100 m downwind of the site, then 100 m upwind. Repeat. Note passing trucks, fires and whether the site is visibly running.
4. **No go:** rain, wind under 0.5 m/s, or no legal path on both sides.
5. **Score once:** `python -m research.hunt_sim score log.csv sites.csv` (columns are in `score_files`).
6. **Pass:** lead of 6 or more after the full 8 h. Anything less is "not shown", never "innocent". Do not add hours or change sites to get a pass.
7. **After a pass:** repeat on another weekend before telling anyone. Then say "readings fit this site", with the data, to the pollution board. Do not publish a name: an unmapped neighbour can still fool it.

**Safety and consent:** an adult is with you throughout. Fitted N95 mask; stop if you cough, feel dizzy, or the air is bad enough that the adult objects. Daylight only. Public roads only, no trespassing, no standing in traffic. Do not confront workers. Ask before putting anything on private property. No faces, number plates or names in notes. Leave if asked.

## Parts (search listings seen 31 Dec 2026; recheck before buying)
| Part | Price | Source |
|---|---|---|
| Plantower PMS7003 with board and cable | Rs 1,938 | [Robocraze](https://robocraze.com/products/plantower-pms7003-laser-pm2-5-dust-sensor-with-transfer-board-and-cable) |
| ESP32 board | Rs 379 | [Robocraze](https://robocraze.com/products/esp32-development-board) |
| NEO-6M GPS | about Rs 375 | [IndiaMART](https://m.indiamart.com/impcat/gps-modules.html) |
| Handheld wind meter | Rs 988 | [Flipkart](https://www.flipkart.com/pavityaksh-anemometer-wind-speed-meter-digital/p/itmad4af422cb4aa) |
| Power bank, SD card, case, N95, ribbon and compass for wind direction | no price found | not in the costs above |

In a Delhi winter test, raw PMS7003 hourly error was 66-119 ug/m3 against a reference ([arXiv 2504.06615](https://arxiv.org/html/2504.06615v1)). Trust its changes, not its absolute number.
