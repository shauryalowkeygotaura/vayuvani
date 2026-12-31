"""
Daily output of power stations, from the National Power Portal's public daily report
(Central Electricity Authority, "Sub-report 2": station by station, million units a day).

    python -m attribution.validation.generation CACHE_DIR OUT.csv 2018-10-01:2019-02-28 ...

Needs xlrd (old .xls files). Resumes: one small JSON per day is kept in CACHE_DIR.
"""

import csv
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import requests

URL = "https://npp.gov.in/public-reports/cea/daily/dgr/{d:%d-%m-%Y}/dgr2-{d:%Y-%m-%d}.xls"
# Coal stations of the northern grid whose names appear in the report.
STATIONS = ["MAHATMA GANDHI TPS", "INDIRA GANDHI STPP", "PANIPAT TPS", "RAJIV GANDHI TPS",
            "YAMUNA NAGAR TPS", "TALWANDI SABO TPP", "ROPAR TPS", "GH TPS (LEH.MOH.)",
            "RAJPURA TPP", "DADRI (NCTPP)", "HARDUAGANJ TPS", "SURATGARH TPS", "KOTA TPS",
            "RIHAND STPS", "SINGRAULI STPS", "UNCHAHAR TPS", "ANPARA TPS", "OBRA TPS",
            "ROSA TPP Ph-I", "TANDA TPS", "KAWAI TPS", "KALISINDH TPS"]
FIELDS = ["capacity_mw", "actual_mu", "year_to_date_mu", "outage_mw"]


def parse(rows, day):
    """Station rows of one report as {name: [capacity, actual, year to date, outage]}."""
    head = {}
    for r in rows[:8]:
        for i, v in enumerate(r):
            t = " ".join(str(v).split()).upper()
            for key, name in (("MONITORED", "capacity_mw"), ("TODAY'S ACTUAL", "actual_mu"),
                              ("CAP. UNDER OUTAGE", "outage_mw")):
                if t.startswith(key):
                    head[name] = i
            if t == "ACTUAL":
                head["year_to_date_mu"] = i
    serial = (day - date(1899, 12, 30)).days
    if len(head) != 4 or not any(v == serial for r in rows[:8] for v in r):
        raise ValueError("report layout or date is not the one expected")
    out = {}
    for r in rows:
        name = " ".join(str(r[0]).split())
        if name in STATIONS and isinstance(r[head["actual_mu"]], float):
            out[name] = [r[head[f]] if isinstance(r[head[f]], float) else None for f in FIELDS]
    return out


def fetch_day(day, cache):
    done = cache / f"{day}.json"
    if done.exists():
        return
    r = requests.get(URL.format(d=day), timeout=60)
    if r.status_code != 200 or r.content[:4] != b"\xd0\xcf\x11\xe0":
        raise ValueError(f"no report: {r.status_code}")
    import xlrd
    sheet = xlrd.open_workbook(file_contents=r.content).sheet_by_index(0)
    got = parse([sheet.row_values(i) for i in range(sheet.nrows)], day)
    done.write_text(json.dumps(got))


def main(cache, out, spans):
    cache.mkdir(parents=True, exist_ok=True)
    for span in spans:
        a, b = map(date.fromisoformat, span.split(":"))
        for n in range((b - a).days + 1):
            day = a + timedelta(n)
            if (cache / f"{day}.json").exists():
                continue
            try:
                fetch_day(day, cache)
            except Exception as e:  # a missing report is a gap, and is printed
                print(day, "gap:", type(e).__name__, str(e)[:100], flush=True)
            time.sleep(0.3)
        print("done", span, flush=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "station"] + FIELDS)
        for p in sorted(cache.glob("*.json")):
            for name, v in sorted(json.loads(p.read_text()).items()):
                w.writerow([p.stem, name] + [round(x, 2) if x is not None else "" for x in v])


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3:])
