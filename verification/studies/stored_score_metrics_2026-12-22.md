# Threshold-free metrics and label check on the stored mechanism-study runs (post hoc, 2026-12-22)

Exploratory, injected faults, no new run: `tools/stored_score_metrics.py` reads the scores and ground truth of the 1,175 completed runs of the mechanism-sensitivity study (both seeds). Data: `verification/evidence/robustness-extension-2026-12-22/stored_score_metrics.json`. Not registered in advance; descriptive.

**Intended and effective labels coincide.** All 1,175 runs passed `injection_effective`, which refuses a run with any unchanged labelled row. The 155 stored results of the historical column exchange, across all studies, passed it too. No stored result carries an ineffective label, so the intended-versus-effective difference on stored results is zero. This corrects the statement of 2026-12-21 that unchanged labelled rows capped recall: on the tables concerned the engine would refuse the run, not count the row.

**Ranking carries more than budget recall shows.** Prevalence is about 1.16% in every cell, the chance level of average precision.

| Fault | Rules fitted on training rows: AUROC / average precision | Autoencoder: AUROC / average precision |
|---|---|---|
| scale 30 | 0.88 / 0.25 | 0.95 / 0.82 |
| additive shift 4 | 0.84 / 0.22 | 0.83 / 0.29 |
| joint shift 4 | 0.88 / 0.63 | 0.81 / 0.25 |
| exact duplicate | 0.91 / 0.19 | 0.76 / 0.04 |
| near duplicate 0.25 | 0.59 / 0.04 | 0.55 / 0.02 |

Exact duplicates are ranked above chance because the rule baseline has a duplicate check and the engine featurizer a duplicate-count feature. Both flag the copy and its original alike, so precision stays low. Near duplicates are close to chance for every detector. "No detector finds duplicates" therefore holds for near duplicates, and for exact duplicates only at the one percent budget.
