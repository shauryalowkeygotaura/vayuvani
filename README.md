# VayuVani (वायुवाणी)

Delhi air, and who is dirtying it. Every hour it reads all 54 CPCB/DPCC stations, wind and satellite fires, and suggests a possible source for each PM2.5 spike. Every guess is marked unverified. A second check, built on measured answer keys, speaks only when it is 95% sure and otherwise says "unsure".

Live site (Hindi and English): https://shauryalowkeygotaura.github.io/vayuvani/

Test results, good and bad: [docs/RESULTS.md](docs/RESULTS.md).

How it works and where it fails: [docs/KAUN.md](docs/KAUN.md). Near IIT Delhi it is right about 97% of the time on held-out data. Farther out it is not proven yet.

```bash
pip install -r requirements-engine.txt
python -m pytest
python -m attribution.run demo        # offline, fake data
doppler run -- python -m attribution.run hourly
```

Hourly runs, agency digests and approvals are GitHub Actions in `.github/workflows/`. Database setup: run `supabase/migrations/*.sql` in order.
