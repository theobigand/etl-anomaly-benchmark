# Transit feed discovery for the relational stratum, 2026-12-19

Tool and rules: `tools/gtfs_candidates.py` (rules fixed in its docstring and committed before the run).
Catalogue: Mobility Database `feeds_v2.csv`, downloaded 2026-12-19, SHA-256
`51d688ecd2ecc883a19e335e82d4c91d76f1e9b9bf46a873a9040a897cea9948` (the file is not stored here).
Command: `python -m tools.gtfs_candidates --catalogue feeds_v2.csv --out <dir> --seed 20261219 --count 90 --cap 4`.

- `discovery_log.jsonl`: all 4,799 static GTFS entries with decision and reason (600 meet the rules, 4,199 do not).
- `selection.json`: the 58 candidate providers in 22 countries that the seeded draw yields. The request was 90; the
  per-country cap of 4 and the one-provider rule exhausted the eligible set at 58, so the cap, not the seed, limits it.

Nothing but catalogue metadata was read: no feed was downloaded or opened, no label or outcome exists.
What this does not settle: whether a provider is an independent curator (an agency and a regional aggregator may
publish one source), whether the stated licence permits the intended use (it is the catalogue's statement, not the
upstream terms), and whether a feed meets the structural floor of the relational protocol (next step: download and
structure check, with its own rules fixed beforehand).
