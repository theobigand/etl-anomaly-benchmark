# Results: batch-level variance pilot (2026-12-19)

Evidence class exploratory pilot; it ranks no detector and is not confirmatory evidence. Registration: `verification/pipeline_batch_pilot_addendum_2026-12-19.md`
(approved and committed before any run; panel and authorization in `verification/evidence/batch_pilot_2026-12-19/`). Raw per-group results live in the
durable store (`scientific-artifacts/batch_pilot_2026-12-19/`); the estimation is `verification/evidence/batch_pilot_2026-12-19/estimation.json`
(`tools/batch_pilot_analysis.py`, tested on synthetic files).

## Execution

12 provenance clusters (five already seen by the plumbing pilot, seven fresh), five registered seeds, clean and contaminated arms, the full learned detector
set. All 12 group files were written; no group failed. The run used one sequential runner and, for speed, three further runners on disjoint groups at the
same code; the sequential runner was stopped once the group it was working on (the largest, `cubico_kelmarsh`) was written, and nothing was run twice.

## Result for the sizing question

| Quantity | Value |
|---|---|
| Primary contrast: `constraint_rules` minus `isolation_forest`, recall at the 5 percent budget, mean of 12 clusters | 0.612 (cluster bootstrap 0.544 to 0.681) |
| Between-source SD of that contrast, estimate | 0.129 |
| 95 percent interval for the SD (12 clusters) | 0.091 to 0.218 |
| Confirmatory clusters required at the SD estimate (delta 0.05, one contrast, power 0.80) | 54 |
| Confirmatory clusters required at the upper end of the SD interval (the registered rule) | 152 |
| Clusters left for confirmation | 34 |

**Registered decision: a confirmatory batch contrast is not supported in this stratum.** Even at the point estimate the requirement (54) exceeds the 34
clusters left, so the result does not depend on the conservative end of the interval. The batch study therefore stays exploratory with intervals, and no
confirmatory size is fixed. The unit-level study remains the confirmatory study for the wider corpus.

Sensitivity (planned): without the five exposed groups (7 fresh clusters) the SD estimate is 0.145 and the requirement 69 (point) or 323 (upper); leaving out
any one category changes the SD estimate only between 0.091 (C3 removed) and 0.134. Category-balanced mean contrast 0.551. Secondary contrasts: `constraint_rules`
minus `distribution_distance` 0.387 (SD 0.174) and minus `volume_freshness` 0.610 (SD 0.185), both Holm-adjusted p below 0.001 and needing 278 and 311 clusters at
the upper end.

Variance components of recall (sources x four detectors x 24 mechanism-severity cells): detector 0.081, residual 0.063, source-by-detector 0.020, source 0.004
(none truncated). The within-source intraclass correlation of the primary cell differences is 0.085. Most of the variance is between detectors and residual;
almost none is between sources.

## What this does not say

- The 5 percent budget is a target, not an achieved rate: the achieved false-alert rate on clean test batches is 0.225 for `constraint_rules`, 0.136 for
  `isolation_forest`, 0.295 for `distribution_distance` and 0.063 for `volume_freshness`. The recall contrast therefore compares detectors at different
  false-alert rates and must not be read as a ranking.
- Timestamped numeric tabular loads only, mainly sensor and operational series; 12 clusters, a wide SD interval; injected faults only.

## Not done

Paper, slides and Explorer still describe the batch pilot as not run (to be updated from this note); the proposed units for event windows, relational loads and
document batches; a sensitivity analysis at matched false-alert rate.

## Post hoc: the contrast without an alert threshold (added after the main result)

The registered contrast compares recall at each detector's own alert threshold, and the false-alert rates differ widely (0.225 for the rule, 0.136 for isolation forest),
so a recall gap could be partly a threshold effect. The stored files hold no per-batch scores, so recall at a matched false-alert rate cannot be recomputed. They do hold two
threshold-free summaries per cell, which give the same contrast without any threshold (`threshold_free_post_hoc` in `estimation.json`, same sources, same averaging):

| Summary | Rule minus isolation forest | Between-source SD | Sources positive | Clusters required at the upper SD bound (delta 0.05) |
|---|---:|---:|---:|---:|
| Area under the ROC curve | 0.327 | 0.041 | 12 of 12 | 18 |
| Average precision | 0.416 | 0.047 | 12 of 12 | 22 |

The rule ranks injected batches above clean ones better than isolation forest in every source, so the recall gap is not an artefact of the thresholds. The spread across
sources is also much smaller on these summaries, so a threshold-free contrast would be affordable (18 to 22 clusters against 34 left). That does not change the registered
decision, which names recall at the budget; using a threshold-free metric for a confirmatory batch contrast would be a new, dated amendment before any reserve cluster is opened, and
it would answer a different question (ranking quality, not the recall of a deployed rule). The contrast remains a comparison of two particular detectors on injected faults, not a
ranking of rule-based against machine-learning detection.
