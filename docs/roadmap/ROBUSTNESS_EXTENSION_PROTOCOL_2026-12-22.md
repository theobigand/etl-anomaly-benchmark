# Robustness extension of the mechanism-sensitivity study (exploratory, registered 2026-12-22, not run)

Extends `MECHANISM_SENSITIVITY_PROTOCOL_2026-12-21.md`. Evidence class: controlled injected faults on real tables. Specifications: `verification/evidence/robustness-extension-2026-12-22/study_spec_{primary,replicate}.json` (generator `tools/robustness_spec.py`). Running it needs the usual unit approval, bound authorization record and lifted freeze, and, by the approved decision of 2026-12-22, an independently stored and verified backup first.

## Questions

1. How do the sensitivity curves of the additive and joint shifts continue beyond the two stored levels?
2. How does prevalence change what a fixed alert budget can show?
3. How much does contamination of the training rows change detection, and does it differ between rules and learned detectors?

## Design

Same six exposed tables, three learned detectors (encoded representation, 5,000-row cap), two rule baselines and owner seeds as the parent study, so the same draws are used and the stored runs are the paired base cells. One factor moves at a time; there is no full factorial.

| Factor | Levels (base in parentheses) | Mechanisms | New cells |
|---|---|---|---:|
| Severity | (2, 4 stored), 6, 8 | additive shift, joint shift | 4 |
| Prevalence | (registered count, about 1%), 5%, 10% of test rows | additive shift at 4, missing at random, corrected column exchange | 6 |
| Training contamination | (0), 5%, 10% of training rows, same mechanism, separate draw | same three | 6 |
| Base cell of the corrected column exchange | registered count, clean | corrected column exchange | 1 |

17 cells, 5 detector columns, 6 tables: 510 runs per seed, 1,020 in total. Validation contamination is not a factor: no step of this engine fits or calibrates on the validation rows. Calibration contamination does not exist: alerts are the top of the budget.

Ground-truth definition needs no new run: every labelled row of a completed run has changed (the effectiveness check refuses the run otherwise), so intended and effective labels coincide in every stored result. The `effective` label definition applies to future runs that would otherwise be refused.

## Metrics, fixed in advance

At a fixed budget of k alerts with P positives, recall cannot exceed k / P. At 5% prevalence and a 1% budget the ceiling is 0.2, so a fall in recall with prevalence is arithmetic, not detector weakness.

| Reading | Metric | Used for |
|---|---|---|
| Fixed alert budget | recall divided by its ceiling; precision at the budget | prevalence, contamination |
| Matched prevalence | recall at k = P | severity, contamination |
| Threshold-free | AUROC (primary across prevalence, as it does not depend on the class balance) and average precision (reported with the prevalence, its chance level) | all factors |
| False alerts | share of clean test rows alerted | all factors |

## Analysis

For each factor level: the table-level difference from the base cell, its mean over tables and a 90% cluster bootstrap interval (each table is its own cluster; convenience panel), per detector and for the learned-minus-rules family gap (factor by family interaction), plus the sign agreement of the replicate seed. Material: an AUROC difference of at least 0.05 or a ceiling-scaled recall difference of at least 0.10 with an interval excluding zero. Intervals are descriptive; no tests and no multiplicity adjustment.

## Exclusions and failures

Outcomes follow `campaign_runner.outcome_of`: completed, not applicable, ineffective injection, validator rejected, timeout (900 s), detector failure, error. Only `not applicable` and `ineffective injection` exclude a table from a contrast. A validator rejection is excluded only if it is the predeclared case (the group of the collective shift not being tighter than a random group, not used in this design); any other rejection, and any `error`, stops the analysis until explained. Timeouts and detector failures count as recall 0 (primary), with the complete-pairs reading beside it.
