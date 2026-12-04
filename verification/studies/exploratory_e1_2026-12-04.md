# Study E1: multi-operator, multi-severity exploratory campaign on unexposed clusters (registered 2026-12-04)

Purpose `exploratory`; evidence class exploratory. Not confirmatory, and not a test of the pilot contrast.

## Research questions

1. Detector family by mechanism: does the rule family (zscore, iqr) versus classical ML (iforest, hbos, ecod, copod, pca, knn, lof)
   contrast depend on the fault mechanism (multiplicative scale, additive shift, level shift of a window, single-point spike)?
2. Severity: how does recall of each detector and family change from low to high severity (recall as a function of severity)?
3. Heterogeneity: across independent clusters, how much of the contrast variance is explained by operator and severity
   versus cluster (variance components), and which cluster properties (rows, columns, missingness, dimensionality) associate with it?
4. Complementarity: on identical injected data, how often do rules and ML each detect faults the other misses (union recall and
   overlap at the 1 percent budget)?
5. Resource limits: runtime and peak memory per detector on the 16 GB machine.

## Population and disposition (outcome-blind, rule fixed before any run)

Unexposed, executor-eligible (loads, at least 1,000 test units) clusters with a P-TAB or P-TS participation: 56 (P-TAB 36, P-TS 20,
no cluster in both). A seeded rank (SHA-256 of `207645263:E1-split:<cluster>`) reserves 40 percent per protocol: **22 clusters are
reserved holdout and are not accessed by E1** (`reserved_holdout.json`); **34 clusters are evaluated** (P-TAB 22, P-TS 12). Within a
cluster with several groups the group with the most test units is used. The pilot's 24 clusters are not reused.

## Arms (versioned operators; one seed per participation, shared by all arms and detectors)

| Protocol | Operator (severity) | Preprocessing |
|---|---|---|
| P-TAB | registered x10 scale; scale x3, x30; additive shift 2 SD, 8 SD of the column | pooled (tabular featurizer) |
| P-TS | registered 6 SD level shift; level shift 2, 12 SD; point spike 4, 16 SD of the series | per-series scaling, fit on training only |

Detectors: the nine of the pilot, all arms. Budget 1 percent, positives max(20, k), floors and rule v2 as in the pilot
(`injection_effective` failures are recorded, never retried silently). 34 participations, 10 arm definitions, 1,530 runs, one
subprocess per run, 900 s timeout, resumable. Seeds identical across arms, so the same units are labelled wherever feasible.

## Analysis plan (exploratory; unadjusted and Holm-adjusted p-values reported separately)

- Unit of inference: the cluster. Within each arm: cluster-level D_c = mean over the arm's participation of
  (rule family mean recall - ML family mean recall); mean, SD, t interval, cluster bootstrap; fixed-membership sensitivity.
- Severity: D_c and per-detector recall by severity within operator; monotonicity reported descriptively.
- Heterogeneity: random-intercept summary by cluster (between-cluster SD per arm), correlation of D_c with log rows and columns
  reported with Spearman and bootstrap interval, no predictive meta-model.
- Complementarity: per participation and arm, recall of the union of rule alerts and ML-family best-detector alerts versus each
  alone; no learned selector is trained in E1.
- Failures, injection ineffectiveness and timeouts are reported by arm and detector; nothing is dropped silently.
- Interpretation boundary: operator-limited; injected anomalies only; 34 clusters; descriptive and hypothesis-generating.

## Holdout disposition audit (verified 2026-12-04)

- The 56 unexposed executor-eligible P-TAB/P-TS clusters were the whole remaining confirmatory-eligible capacity before E1.
  Their split was fixed by the committed spec (16:58) before the first run (17:04); the split rule uses only metadata and the
  seed, never an outcome.
- Verified disjoint by cluster: pilot 24, E1 evaluated 34 (retired from confirmatory eligibility by exploratory exposure),
  E1 reserved 22 (not accessed). No E1 cluster is in the reserved list or in the pilot panel.
- Consequence: the remaining protected capacity is 22 clusters, far below the 416 required by the conservative registered sizing.
  The E1-evaluated clusters must never be presented as untouched evidence in a later confirmatory study. Any confirmatory use of
  the 22 reserved clusters needs its own prospectively registered study; none is authorised by E1.
