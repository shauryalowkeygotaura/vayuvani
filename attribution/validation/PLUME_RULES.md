# Plume rules, written before any result

Question: averaged over many days, does the air downwind of one named power plant hold more NO2 than the air upwind of it, by more than at places with no known large source?

What a pass would mean: that the site emits. **NO2 and SO2 show who emits. They do not show any site's share of Delhi's PM2.5.**

## Fixed in advance

- **Site:** the two adjoining power plants at Jharli, Jhajjar (28.49 N, 76.36 E, typed from memory, good to a few km). Chosen over Dadri because Delhi's own plume often covers Dadri. The two plants cannot be told apart. Panipat only if this one is finished.
- **Days:** 1 Oct 2021 to 28 Feb 2022, whatever days can be read.
- **Gas:** Sentinel-5P OFFL tropospheric NO2, quality 0.75 or better. SO2 (quality 0.5 or better) is secondary, judged alone by the same rule.
- **Wind:** Open-Meteo archive, 100 m, 08 UTC, near the overpass. Days under 2 m/s are dropped.
- **Method:** turn each day so the wind blows along +x, then average (wind rotation: Valin et al. 2013, Geophys. Res. Lett.; Pommier et al. 2013, Geophys. Res. Lett.; Fioletov et al. 2015, Geophys. Res. Lett.).
- **Score:** mean of the box 5 to 35 km downwind, minus the box 5 to 35 km upwind, both 10 km either side of the wind line. At least 10 grid cells in each. One value a day, then the mean of days.
- **Decoys:** a 0.35 degree grid, every point 40 km or more from ten listed large sources and cities, each with its own wind. Other sources may sit near some decoys, which makes the test harder, not easier.

## Pass needs all of

1. 30 or more usable days, and 20 or more decoys with 30 or more days.
2. The 95% bootstrap interval over days stays above zero.
3. The site beats at least 95% of decoys.
4. The site beats at least 95% of 200 runs with its own winds shuffled between days.

Anything else is a FAIL, or NOT ENOUGH DATA if point 1 is missed. No site, season, box or threshold changes after the first score.
