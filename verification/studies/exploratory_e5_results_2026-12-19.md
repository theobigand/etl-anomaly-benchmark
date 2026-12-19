# Results: exploratory study on newly acquired non-UCI tables (2026-12-19)

Evidence class exploratory, not confirmatory. Registration: `verification/studies/exploratory_e5_non_uci_2026-12-19.md` (panel digest in
`verification/evidence/exploratory-e5-non-uci-2026-12-19/panel.json`). Raw runs live in the durable store (`scientific-artifacts/exploratory_e5_2026-12-19/`,
manifest `MANIFEST-e5.sha256`, 6,760 files, verified after the run); the analysis reports are in `analysis/` next to the registration.

## Execution

1,125 of 1,125 planned runs completed (25 tables x 5 arms x 9 detectors), at the registering commit, in three shards of one subprocess per run. In every run
all six integrity checks held (deterministic, fault count, effective injection, input unmodified, non-empty partitions, truth inside the test units). No
run failed, timed out or was dropped. No protected-reserve table was loaded.

## Rule-family minus classical-family recall, per arm (cluster level, 25 clusters)

| Arm | Mean | t interval (95%) | Holm-adjusted permutation p | Earlier panel mean (21 clusters) | Difference and bootstrap interval |
|---|---|---|---|---|---|
| registered, pooled | 0.188 | 0.112 to 0.263 | 0.0003 | 0.125 | +0.063 (-0.054 to 0.177) |
| scale x3 | 0.010 | -0.059 to 0.080 | 0.78 | 0.037 | -0.027 (-0.144 to 0.084) |
| scale x30 | 0.263 | 0.178 to 0.347 | 0.0003 | 0.209 | +0.053 (-0.070 to 0.178) |
| shift 2 SD | -0.058 | -0.092 to -0.023 | 0.0005 | -0.046 | -0.011 (-0.064 to 0.039) |
| shift 8 SD | 0.047 | -0.051 to 0.144 | 0.65 | -0.006 | +0.053 (-0.073 to 0.179) |

## What this supports, and what it does not

- The sign of the per-arm contrast agrees with the earlier first-study panel in four of five arms; the fifth (shift 8 SD) has an interval that includes zero in
  both panels. Every difference between the two panels has an interval that includes zero, so no claim of replication or of equivalence is made, only that the
  earlier pattern is not contradicted on tables from other sources.
- The two arms that carry a clear contrast keep the sign they had: large scale changes favour the rule family, the small shift favours the classical detectors.
  Per-cluster spread is large (standard deviation of the registered arm 0.18), so the means describe a heterogeneous population, not a uniform effect.
- The cluster-level numbers do not depend on the curator reading, because the clusters are the same under both. The curator reading only changes the pooled
  intervals (earlier panel plus this one): treating all tables of unstated origin as one block widens the curator-block interval, for example registered arm
  0.104 to 0.224 under one curator per table against 0.084 to 0.216 under one block, and none of the five pooled conclusions changes sign or crosses zero in a
  way the other reading does not.
- Injected anomalies only, 25 clusters, origin mostly unstated, some tables may derive from benchmark collections the provenance rule could not see.
  Hypothesis-generating; nothing here changes the confirmatory protocol, sizing or reserve.

## Cost per detector (descriptive)

Seconds and peak resident memory of one run, 125 runs per detector (`analysis/cost_per_detector.json`). The runs shared the host with two other shards, so
these are not isolated latency measurements. Median time was between 0.31 s (IQR rule, z-score) and 1.6 s (histogram-based); the nearest-neighbour and
local-outlier detectors had a 95th percentile near 43 to 44 s and a maximum near 61 s on the largest tables, against about 3 to 5 s for the others. Median peak
memory was 222 to 341 MB; the maximum was 1.16 GB. No run approached the 900 s timeout.

## Not done

Fusion analysis, and the update of the paper, slides and Thesis Explorer
from these numbers (tracked as the next step, from shared facts).
