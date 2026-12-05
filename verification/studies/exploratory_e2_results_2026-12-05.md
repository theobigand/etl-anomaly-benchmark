# E2 results: structural protocols (exploratory, executed 2026-12-04 to 2026-12-05)

Evidence class: exploratory, not confirmatory. Inference unit: the provenance cluster. Registration:
`exploratory_e2_structural_2026-12-04.md`. Machine-readable report:
`verification/evidence/exploratory-e2-structural-2026-12-04/analysis/report.json`; raw run directories stay local.

## Execution coverage

296 runs scheduled and attempted: 268 completed, 12 timed out at 900 s, 16 failed. None was dropped from the denominators.

| Cause | Runs | Detail |
|---|---:|---|
| Timeout (pooled P-NEST, all-paths fit) | 12 | `openfoodfacts` 8, `openlibrary` 4; the path-scoped arms of the same clusters completed 32 of 32 |
| Precondition failure, P-SEQ registered swap | 16 | `cincinnati_emergency_communications_calls` ("124 faults requested among 0 candidates") and `tue_travel_claims` ("20 faults requested among 2 candidates"); a data property of these logs: too few traces with two distinct adjacent events. Their `drop_event` arms completed |
| Completed | 268 | P-REL 136 (17 clusters x 8 detectors), P-SEQ 80, P-NEST 52 |

Valid cluster counts: P-REL 17, P-SEQ 4 (drop 1 and 3) and 2 (swap), P-NEST 2.

## P-REL (17 clusters): harness ceiling, not a family comparison

Rule-minus-ML mean recall +0.630 (t 95% [+0.506, +0.755], cluster bootstrap [+0.515, +0.739], permutation p < 0.0001, leave-one-curator-out
[+0.608, +0.685], 8 curators). The rule baseline here is the referential-integrity check, which reads exactly the property the operator
breaks (a foreign key replaced by an absent key). Mean shares of injected links found: rule only 0.63, both 0.20, ML only 0.003,
neither 0.17. This validates the harness (the check finds what it is built to find) and shows that unsupervised detectors on the
engineered link features almost never find it; it is not evidence that rule-based quality control beats ML in general.

## P-SEQ (4 clusters, 2 curators): descriptive only

Rule-minus-ML contrast: drop 1 event +0.127 (t [-0.302, +0.555], bootstrap [-0.087, +0.339], permutation p 0.375), drop 3 events
+0.143 (t [-0.357, +0.643], bootstrap [-0.118, +0.404], p 0.5); Holm over the three analysable arms 0.75. With four clusters
the intervals are wide and the permutation test cannot go below 0.125 per two-sided arm; no inference is drawn. What the runs do
show per cluster: recall depends strongly on the source (`cincinnati_emergency_communications_calls` reaches 0.67 at drop 1 and
1.0 at drop 3 for the rule baseline, knn, lof and ecod; `volvo_it` and `rabobank_ict` stay at or near 0 for most detectors), and
three events removed is easier than one. For the registered swap only `rabobank_ict` and `volvo_it` produced a result; recall is
low for almost every detector (knn 0.07 to 0.25, the rule baseline 0.56 on one cluster and 0 on the other).

## P-NEST (2 clusters): feasibility and operator effect, descriptive only

- Feasibility: the pooled all-paths fit timed out in 12 of 32 runs; the path-scoped fit completed all 32. Recall of the runs where both
  completed is the same or close (type change: `openfoodfacts` 0.7 for the rule baseline and most detectors in both fits;
  `openlibrary` 1.0 in both for the rule baseline), so the scoped fit changes feasibility, not what is detectable, on these two
  clusters. This is two clusters; no general statement about nested data.
- Operators: type change is found by the rule baseline and most detectors (recall 0.7 on `openfoodfacts`, whose ceiling is 0.7, and 1.0
  on `openlibrary`); path removal is found only on `openlibrary` (rule baseline and most scoped detectors 1.0) and not at all on
  `openfoodfacts`, including by the rule baseline. A plausible reading is that removing a field that is already often absent in that
  source is not a violation of the learned structure; I did not test this further.
- iforest and hbos return 0 on several scoped runs, consistent with scores that do not separate a single path.

## Limits

- Two or four clusters per P-NEST and P-SEQ arm cannot support family contrasts, intervals or tests; they describe the harness and
  these sources. Broader P-SEQ and P-NEST coverage is limited by the number of eligible, unexposed clusters (4 and 2 here).
- The constraint-rule baselines are ceilings for the operators that break their property (P-REL link, P-NEST type change); recall of
  1.0 for them is harness validation.
- Injected structural faults say nothing about natural anomalies in these sources.
