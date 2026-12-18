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
- The structural rule is weaker than the executor's: a candidate counts only after the executor builds its units and finds enough of them. That check is the next step and may remove more.

## What is open

- Wiring the new records into the corpus coverage table and the utilization ledger, so that every acquired table has an explicit disposition.
- Building executor views for the 84 and checking unit counts.
- Reading each source's upstream licence terms (the licence here is the catalogue statement) and its stated origin when one exists.
- Time order and domain fields are not recorded for the new tables.
- Relational sources (the other priority category) are not touched by this step.

Not claimed: no estimate of detector performance, and no statement that the reserve is large enough.
