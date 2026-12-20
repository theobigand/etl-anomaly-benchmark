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

## Download and structure check (same day)

Tool and rules: `tools/gtfs_fetch.py` (rules in its docstring, committed before the download). Raw feeds are stored
outside the tracked tree under `data/acquired/gtfs_mdb/` (gitignored); `fetch_log.jsonl` records address, time, size and
SHA-256 of each feed, and `structure.jsonl` the structural verdict. Feeds change over time: the SHA-256 identifies the
copy that was checked.

- 58 candidates: 50 downloaded, 8 failed and were not retried (3 above the 150 MB limit, 2 certificate errors, 2 HTTP 403,
  1 HTTP 404).
- Of the 50: 29 structurally usable (all five tables, key columns, at least 1,000 trips and 10,000 stop times); 20 below the
  floor; 1 not a zip archive. Median usable feed: 8,300 trips and 160,611 stop times. No usable feed has more than 1 percent
  of stop times without a trip or of trips without a route.
- The 29 usable feeds come from 29 providers in 16 countries and from 16 download hosts. The provider count is the best
  reading of independence, the host count a cautious one (feeds on one portal may share a curator); neither is settled
  by this step.

Amendment (before any other use of the check): the first run read header columns with a plain split on commas, so
quoted headers failed and four feeds were reported as lacking `stop_id`. The header is now read with a CSV reader and a
test pins it. The first pass gave 26 usable feeds, the corrected one 29; the rule itself (tables, key columns, floors) did
not change, and no outcome of any kind was involved.

Not done: upstream licence terms (the licence here is the catalogue's statement), the origin of each agency, time coverage
of each feed, a generic view builder for the relational protocol, the disposition in the registry, and the unit approval
that any evaluation needs.
