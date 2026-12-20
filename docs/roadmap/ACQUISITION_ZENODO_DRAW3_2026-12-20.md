# Third Zenodo draw (2026-12-20)

With the family of three at an effect of 0.10, the cautious reading of the candidate list left a margin of four clusters (146 against 142 required at design effect 1.3). The same seeded shuffle (seed 20261219, rules unchanged,
fixed in `verification/evidence/acquisition_zenodo_draw3_2026-12-20/README.md` before any file was fetched) was therefore read further, from 520 to 900 records. The first 520 entries of the new selection are
identical to the second selection (checked), so 380 records are new. The owner approved outcome-blind acquisition on 2026-12-18. No label, score or detector result was read, and no reserve cluster was opened.

## Result (`verification/evidence/acquisition_zenodo_draw3_2026-12-20/`)

- Fetch: of 900 drawn, 533 are stored, 335 are below the structural rule and 32 failed with parser errors (the failed records were retried once; `fetch_log.jsonl` holds all draws). 219 of the stored tables are new.
- Views: 492 experiment-ready tables after cleaning (the 291 of the earlier draws are reproduced with identical digests; 201 are new). 90 of the new tables meet the registered floor, and all 90 load through the executor's table loader
  (`loadability_new_floor_meeting.json`).
- Content audit (`duplication_audit.json`, `tools/duplication_audit.py`): no candidate shares content with a corpus table beyond one weak pair of three columns (`zenodo_17447571` with `zenodo_3757669`).
- Origin reading of the 90 new tables (`origin_reading.json`, model-assisted, record descriptions only, read through the Zenodo API; no data row read): seven leave the reserve (three simulated datasets, one record from a named
  benchmark collection, one probable copy of a table published elsewhere, two extracts of credentialed or restricted sources). Ten records have no description and are kept as unstated, which this reading cannot resolve.
  Three course exercises join the earlier course block. That leaves 83 tables: 83 clusters on the best reading and 80 additional clusters on the cautious reading.

## Availability for a tabular confirmatory contrast (candidate list of 2026-12-20, `verification/evidence/confirmatory_candidates_2026-12-20/candidate_list.json`)

| Reading | Clusters | Against 107 (single contrast, effect 0.10) | Against 142 (family of three, effect 0.10) | Against 416 (effect 0.05) |
|---|---:|---:|---:|---:|
| Cautious | 225 | +118 | +83 | -191 |
| Best case | 259 | +152 | +117 | -157 |

The earlier list of 177 records is unchanged and remains the digest the first freeze draft cites; the new list is a superset (all 177 groups are present, 83 added). It is still unfrozen. The draft record for the new list is
`confirmatory_freeze_draft_draw3_2026-12-20.json`. The registered 0.05 stays out of reach on both readings.

## Limits

Independence is a metadata reading; ten records are unstated and the creator field can hide a shared laboratory. Time order and upstream licence terms of the new tables are not read. The new tables are not evaluated, and the
tables below the floor and the 32 failures have no evaluation pathway yet. The candidate provenance table (`candidate_provenance_2026-12-20`) covers the earlier list of 177 only.

## Paper, slides and Explorer

No change: none of the three artifacts reports the availability of confirmatory candidates, and the acquired tables are not evaluated. Justified no-change.
