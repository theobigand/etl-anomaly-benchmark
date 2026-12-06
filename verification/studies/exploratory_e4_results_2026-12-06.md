# Exploratory study E4: small sources, results (2026-12-06)

Evidence class: exploratory, not confirmatory. Registration: `verification/studies/exploratory_e4_small_sources_2026-12-06.md`
(committed before the first run). Analysis: `research/e4_analysis.py`; report:
`verification/evidence/exploratory-e4-small-sources-2026-12-06/analysis/e4_report.json`. Raw run outputs and attempt logs are in the
durable artifact store (`scientific-artifacts/exploratory_e4_2026-12-06/`), outside the repository.

## What was run

E4 gives the groups that fall below the registered size floors an exploratory evaluation pathway under a separately labelled
`small_source` profile (fractions 0.5/0.1/0.4, alert budget 10 percent, at least 100 test units, 10 positives and 10 alerts). It is
never pooled with registered-profile results; E4 against E1 and E3 is compared by sign and heterogeneity only. 92 groups were
selected outcome-blind; 3,363 runs were scheduled (rule and machine-learning detectors, registered mechanisms and severities).
The confirmatory lock was not touched: no reserved cluster was scored (23 reserved-holdout groups unchanged).

## Outcome of the schedule

3,363 runs attempted: 3,243 completed, 112 failed and 8 timed out (900 s). Failures are kept in the
denominator and in the attempt logs.

| Protocol | Completed | Injection not possible | Refused below floor | Timeout |
|---|---|---|---|---|
| P-NEST | 504 | 32 | 0 | 8 |
| P-REL | 64 | 8 | 8 | 0 |
| P-SEQ | 200 | 64 | 0 | 0 |
| P-TAB | 2025 | 0 | 0 | 0 |
| P-TS | 450 | 0 | 0 | 0 |

89 groups have at least one completed run; three selected groups have none (`federal_register`, `gtfs_fr_optymo`, `mimic_iv_bidmc`).

## Cluster-level contrasts (rule minus machine learning, recall at the profile budget of 10 percent)

Unit of inference: the provenance cluster. Interval: cluster bootstrap. Holm over the arms of each protocol. The last column compares the
sign with the pooled E1 and E3 contrast of the same arm (descriptive; magnitudes are not comparable because the budget differs).

| Arm | Clusters | Mean | 95 percent interval | Holm p | Sign vs E1+E3 |
|---|---|---|---|---|---|
| P-NEST / registered / 0.0 / path_scoped | 16 | +0.084 | [-0.065, +0.202] | 0.2714 |  |
| P-NEST / registered / 0.0 / pooled | 16 | +0.332 | [+0.133, +0.527] | 0.0128 |  |
| P-NEST / type_change / 1.0 / path_scoped | 16 | +0.153 | [+0.102, +0.203] | 0.0006 |  |
| P-NEST / type_change / 1.0 / pooled | 16 | +0.379 | [+0.240, +0.523] | 0.0008 |  |
| P-REL / registered / 0.0 / pooled | 8 | +0.750 | [+0.620, +0.861] | 0.0078 |  |
| P-SEQ / drop_event / 1.0 / pooled | 11 | +0.037 | [-0.074, +0.132] | 1.0000 |  |
| P-SEQ / drop_event / 3.0 / pooled | 11 | +0.044 | [+0.003, +0.093] | 0.2725 |  |
| P-SEQ / registered / 0.0 / pooled | 3 | -0.089 | [-0.484, +0.299] | 1.0000 |  |
| P-TAB / registered / 0.0 / pooled | 45 | +0.231 | [+0.156, +0.300] | 0.0003 | same |
| P-TAB / scale / 3.0 / pooled | 45 | +0.121 | [+0.056, +0.187] | 0.0015 | same |
| P-TAB / scale / 30.0 / pooled | 45 | +0.267 | [+0.190, +0.339] | 0.0003 | same |
| P-TAB / shift / 2.0 / pooled | 45 | -0.076 | [-0.117, -0.036] | 0.0015 | same |
| P-TAB / shift / 8.0 / pooled | 45 | +0.172 | [+0.090, +0.250] | 0.0003 | same |
| P-TS / level_shift / 12.0 / series_scaled | 10 | +0.140 | [+0.069, +0.205] | 0.0312 | same |
| P-TS / level_shift / 2.0 / series_scaled | 10 | -0.011 | [-0.056, +0.038] | 1.0000 | opposite |
| P-TS / registered / 0.0 / series_scaled | 10 | +0.082 | [-0.018, +0.169] | 0.4160 | same |
| P-TS / spike / 16.0 / series_scaled | 10 | +0.043 | [+0.024, +0.068] | 0.0098 | same |
| P-TS / spike / 4.0 / series_scaled | 10 | -0.007 | [-0.088, +0.066] | 1.0000 | same |

Reading. The arm-level pattern of the registered studies reappears on 9 of 10 comparable arms: large multiplicative faults favour the
rules that read the value, small shifts favour the learned models (P-TAB shift 2 SD stays negative with an interval that excludes zero), and
the sign changes with mechanism and severity, so no single ranking holds. The one opposite sign is the P-TS level shift of 2 SD, whose
mean is close to zero in both studies. The P-REL contrast (+0.750 over eight clusters) reflects a ceiling: the native constraint rules
detect the structure the operator breaks. P-NEST shows a size dependence for the pooled type change arm (Spearman rho -0.67 over 16
clusters); P-SEQ contrasts are near zero. These are exploratory estimates with their limitations, not confirmation.

## Corpus coverage after E4

185 of 235 groups (231 clusters) have a completed evaluation, up from 96. The other 50 have a recorded reason
(`utilization/inventory.json`, `utilization/utilization_matrix.md`):
reserved for confirmation 23, reserved and outcome-exposed 9, load failed 6, below the small-source floor 7,
represented by a larger group of the same cluster 2, injection not possible 2, refused below floor 1.
Of the 338 records, 247 sit in groups; 91 are ungrouped and are covered by the same audit.

## Limits

Different profile and budget from the registered studies; the 416-cluster requirement and the 22 usable unexposed clusters are unchanged
(deficit 394). Small sources have few test units, so recall estimates are noisy and the size dependence above is a warning, not a result.
Injected faults only; no natural anomalies are measured. Completed runs of groups whose clusters were already exposed are exploratory
evidence and cannot support confirmation (D-02).
