**Out of date.** Results are now in PLUME_REPORT.md and PLUME_REPORT_2.md. Kept as the record of the first attempt.

# Plume test status: NOT SCORED

No plume result exists yet, for or against any plant.

- The data opens with no key. Real NO2 maps over Delhi NCR were read from the public `meeo-s5p` bucket for 13 days, 1 Oct 2021 onward.
- What blocked it: time. Reading ran at about 13 days a minute, and the rule needs 30 usable days. The score was not run on 13.
- Next: `python -m attribution.validation.plumes fetch DIR NO2` (about 12 minutes for all 151 days, resumes if stopped), then `score DIR NO2`. Needs `tifffile`.
- SO2, Dadri and Panipat: not started.

NO2 and SO2 show who emits, not any site's share of Delhi's PM2.5.
