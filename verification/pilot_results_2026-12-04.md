# Unit-level pilot results (study unit-pilot-2026-12-04)

Evidence class: **pilot design evidence, not confirmatory**. Injected anomalies only (one operator per protocol); detectors
fitted on clean training partitions. Machine-readable reports: `verification/evidence/pilot_2026-12-04/analysis/`. Raw run
directories stay local under `experiments/results/`. Analysis code commit: the commit containing this file.

## Execution coverage

| Measure | Original campaign (rule v1) | With registered rule-v2 rerun |
|---|---:|---:|
| Scheduled runs (24 clusters, 26 participations) | 223 | 223 |
| Completed runs | 153 | 197 |
| Failed runs | 68 | 68 attempts kept (44 injection failures superseded by the rerun) |
| Timeouts (900 s) | 2 | 2 |
| Participations with at least one result | 18 | 23 |
| Primary-contrast clusters with valid pairs (P-TAB and P-TS) | 11 | 15 |

Rule v2 (draws that include a no-op unit fall back to units where the operator acts) was registered before the rerun
(`pilot_execution_audit.md`). 18 previously successful runs rerun as a reproducibility check were identical (recall and ground
truth). Failures by reason (original campaign): `injection_effective` 44 (primary: 4 participations, exploratory P-SEQ: 1), missing
declared foreign key 8, no nested path 8, no candidates for the requested positives 8; the two timeouts
are kNN and LOF on `clinicaltrials_gov` P-NEST. The longest completed run took 101 s and the largest peak memory was 2.2 GB, so the 900 s limit censored only the
two exploratory timeouts. Three exploratory participations have no result (`gene_ontology_consortium_annotations` and
`georgia_procurement` P-REL, `mitre_attack_knowledge_base` P-NEST).

Coverage of the merged pilot: protocols P-TAB 11 participations, P-TS 4, P-SEQ 2, P-REL 3, P-NEST 3; 9 detectors (2 rule, 7
classical) plus the unit rule baselines; one fault operator per protocol.

## Primary contrast (P-TAB and P-TS, rule family minus classical-ML family, recall at the 1 percent budget)

| Quantity | Merged (15 clusters) | Original only (11 clusters) |
|---|---:|---:|
| Mean paired difference | 0.044 | 0.078 |
| Between-cluster SD | 0.181 | 0.171 |
| Student t 95% CI | -0.056 to 0.145 | -0.037 to 0.193 |
| Cluster bootstrap 95% CI | -0.044 to 0.133 | |
| Curator-block bootstrap 95% CI | -0.054 to 0.122 | |
| Leave-one-curator-out range of the mean | 0.008 to 0.068 | |
| Sign-flip permutation p / t p | 0.364 / 0.362 | |
| Median / outliers (IQR rule) | 0.013 / none | |
| Curators | 13 | |

Cluster differences range from -0.293 (`nih_research_grants`) to +0.422 (`uci:264`); the sign is not stable across clusters. The
fixed-membership sensitivity (the same seven ML detectors in every participation) gives the same estimate because no ML detector was
lost in the primary protocols. No participation of the primary contrast is missing, so the missing-pair bounds equal the observed
estimate. By protocol (equal-weight participation means): P-TAB rule 0.267 vs ML 0.227, P-TS 0.254 vs 0.199. This is not evidence of a difference: the interval
contains zero and includes differences of both signs beyond the planning effect of 0.05.

Exploratory (not primary, ceiling checks): on P-SEQ, P-REL and P-NEST the deterministic constraint rule reads exactly the structure
the operator breaks (rule 0.85 / 1.00 / 0.85 vs ML 0.50 / 0.03 / 0.48 recall). These numbers describe the harness, not the superiority of
rules, and are not pooled with the primary contrast.

## Operational

Median-scale cost is low: P-TAB runs finish in seconds; kNN and LOF are the slowest (up to 101 s, 1.4 GB). Only
`clinicaltrials_gov` P-NEST kNN and LOF exceeded 900 s. Runtime and memory are recorded per run and are not detection quality.

## Limitations

One operator per protocol (x10 scaling of one column; level shift of 6 SD; adjacent swap; foreign-key break; path removal), so the
estimand is operator-limited and the x10 scaling favours per-column scorers; the pilot SD does not transfer to other operators;
curator dependence (13 curators for 15 clusters) and clusters-as-units with n_eff about 11; injected anomalies only, no natural
labelled anomalies; run-time loader heuristics and a 200,000-row cap; P-TS features pooled across series without per-series scaling;
failures can depend on data properties (missing cells, zero columns) that rule v2 handles, and on detector compute only for the
two timeouts. Generalisation is limited to this curated, unexposed, floor-meeting corpus.
