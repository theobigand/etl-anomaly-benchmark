# Generic detectors on real processing faults from PUDL releases (#521, 2026-12-27)

Protocol `docs/roadmap/PUDL_DETECTOR_PROTOCOL_2026-12-27.md`, committed before any detector run. Retrospective and
exploratory. Output: `verification/evidence/pudl_detectors_2026-12-27/report.json`; per-seed measures in the durable
store. ROC AUC, mean of five seeds (chance 0.5):

| Incident | Faulty rows | Missing count | Column profile | Isolation forest | Nearest neighbour |
|---|---:|---:|---:|---:|---:|
| cash-flow row metadata | 4% | 0.99 | 0.89 | 0.90 | 0.70 |
| metering column map | 17% | 0.77 | 0.62 | 0.26 | 0.30 |
| record linkage nulled identifiers | 0.2% | 0.30 | 0.67 | 0.68 | 0.78 |
| owner replaced by operator | 14% | 0.43 | 0.63 | 0.59 | 0.61 |
| swapped balances | 76% | 0.34 | 0.50 | 0.41 | 0.50 |
| allocation to retired generators | 4% | 0.47 | 0.32 | 0.28 | 0.38 |
| **mean** | | 0.550 | 0.605 | 0.521 | 0.545 |

## Reading, as registered

- **Negative result.** No arm averages above 0.605. Each finds one or two incidents of six (AUC at least 0.7). Owner replaced,
  swapped balances and allocation are found by none.
- The faults that were found show themselves as **missing values** (cash-flow metadata, metering). Counting
  missing values did as well as or better than the learned detectors there.
- Faults that put **valid values in the wrong place** (owner for operator, one balance for the other) stay near
  chance, in line with the synthetic near-failure on swapped categories.
- Several values are **well below 0.5**: the faulty rows look more ordinary than the correct ones, so ranking by
  unusualness points the wrong way.
- Where 76% of rows are faulty, "rank the unusual rows" is not a meaningful task; a batch-level or release-level
  check is the sensible one.

## Limits

One producer, one domain, six incidents chosen by a rule applied to its release notes; no interval and no ranking
of arms. Labels are differences between two releases. No domain rule and no comparison with the previous release
was tested here. A later [release comparison](pudl_release_diff_results_2026-12-27.md) found that five of the six faults were
already in the previous release.
