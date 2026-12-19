# Registry of the transit feeds for the relational stratum, 2026-12-19

Built by `tools/gtfs_views.py` from the 29 structurally usable feeds of
`verification/evidence/acquisition_gtfs_2026-12-19/`; checked by `tools/relational_loadability.py`. The views stay
outside the tracked tree (`data/experimental/gtfs_mdb_*`); `experimental_views.json` holds the SHA-256 and row counts of
every table and the measured orphan share of each declared relation. The registry is separate from the earlier one, whose
counts feed published numbers.

- 29 groups in the relational stratum, one per provider (best reading of independence; 16 download hosts is the cautious
  reading). Every feed has all three declared relations with a share of orphans of at most 1 percent (none above).
- All 29 load through the executor's relational loader (the key relation is trips to routes). 15 meet the registered floor
  for a relational unit and all 29 meet the small-source floor; the floors are `meets_floor` of the protocol engine.
- The feeds are coverage, not reserve: `protected_reserve` is false in every fact, because the confirmatory contrasts are
  defined on tabular and time-series units.

What this does and does not change. It adds 29 groups and up to 29 curators to the relational stratum, whose recommended
target of 36 groups was already met by group count; the open deficit was in catalogued source families (25 of 36). All 29
new feeds share one schema family (GTFS) and exporter conventions, so they add curators and geography but not structural
diversity: the stratum still rests on one schema family for most of its groups, which is a limitation to state wherever the
relational result is reported. Nothing here executes a detector; the unit approval and the authorization record are still
needed before any evaluation, and the relational unit remains provisional until its amendment.
