# Confirmatory acquisition: status on 2026-12-19

The owner approved confirmatory acquisition on 2026-12-18 under outcome-blind rules (`APPROVED_DECISIONS_2026-12-18.md`). This note states what was done, what the numbers mean for the confirmatory design, and what is still open. Everything below is catalogue metadata and file structure; no label, score or detector result was read.

## What was done

1. **Discovery.** All 3,131 entries of one public catalogue (OpenML) in the size window (1,000 to 2,000,000 rows, 5 to 500 columns) were logged with a decision and a reason (`verification/evidence/acquisition_2026-12-18/discovery_log.jsonl`). 1,869 met the fixed rules: open or research licence, not from the UCI repository (whose tables already dominate the corpus), not already in the registry.
2. **Two filtering amendments**, written before any file was downloaded: generated data (artificial, synthetic, simulated, network samples), raw image tables, files above 500,000 rows, resampled copies of known benchmarks and repeated members of one upload family were removed. 523 families remained.
3. **Seeded draw** (seed 20261218): 100 candidates for the protected reserve and 50 for exploratory use (`selection.json`).
4. **Download and structure check.** 149 of the 150 were stored (one no longer exists); 137 meet the structural rule (at least 1,000 rows and four usable columns): 90 reserve and 47 exploratory. Nine files are not parquet and three are too small.
5. **Provenance rule.** Candidates whose description names a known benchmark collection or package leave the protected reserve (7 of 137), so 84 remain as reserve candidates.

## What this means for the confirmatory design

- The earlier pilot found that the narrow primary contrast had 56 eligible protected clusters against a requirement that depends on the pilot spread; the corpus was short of the requirement (`DELEGATED_DECISIONS_2026-12-04.md`).
- The 84 new reserve candidates are not yet clusters that count. Independence is the binding constraint: for 117 of the 137 the catalogue states no origin, so the number of independent curators is unknown. Two readings bracket it: each table its own curator (best case, 84 added clusters) and all unstated-origin tables as one block (worst case, almost nothing added). The confirmatory analysis already reports the curator-block resampling next to the cluster resampling, so both readings will be shown.
- The executor's size rule was applied by building a separate registry of the new tables (`verification/evidence/confirmatory_registry_2026-12-19/`): 133 tables survive cleaning (81 protected-reserve candidates after the provenance rule, 46 exploratory, 6 flagged by the provenance rule), and 44 of the 81 reserve candidates meet the registered size floor. Under the best-case reading of independence (each table its own cluster) that is 44 clusters added to the 56 eligible earlier, still short of the requirement of the earlier pilot; under the worst-case reading it is far fewer. Nothing here changes the sizing, which stays post-pilot.
- A third reading of independence from the catalogue's creator field does not help: among the 44 reserve candidates that meet the floor the field is blank for 27, and the other 17 distinct strings include uploaders and aggregators rather than curators. Catalogue metadata alone cannot settle independence; the origin has to be read table by table from the description or the upstream source, which is not done.
- The 25 tables outside the reserve that meet the floor were used in an exploratory study (`verification/studies/exploratory_e5_results_2026-12-19.md`); the 81 reserve candidates were not opened.

## What is open

- Wiring the new records into the corpus coverage table and the utilization ledger, so that every acquired table has an explicit disposition.
- Reading each source's upstream licence terms (the licence here is the catalogue statement) and its stated origin when one exists.
- Time order and domain fields are not recorded for the new tables.
- Relational sources (the other priority category) are not touched by this step.

Not claimed: no estimate of detector performance, and no statement that the reserve is large enough.
