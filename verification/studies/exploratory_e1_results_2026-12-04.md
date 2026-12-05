# E1 and E1b results (exploratory, 2026-12-04)

Evidence class: exploratory, not confirmatory. Inference unit: the provenance cluster; detector runs, seeds, operators and
severities are never counted as independent sources. Machine-readable reports:
`verification/evidence/exploratory-e1-2026-12-04/analysis/report.json` (E1 alone) and `report_e1_plus_e1b.json` (E1 with
the E1b amendment re-execution of its P-TS failures). Raw run directories stay local.

## Execution coverage

| | scheduled | completed | failed | note |
|---|---:|---:|---:|---|
| E1 | 1,530 | 1,098 | 432 | 405 integer-dtype P-TS failures (9 clusters), 27 `sffd_fire_incidents` P-TAB (57 faults requested among 11 candidates) |
| E1b | 405 | 405 | 0 | the 405 failed P-TS runs re-executed under the float-series amendment, same arms and seeds |
| Combined | 1,935 attempts | 1,503 | 432 | the 405 E1 failures are superseded by E1b; the 27 P-TAB failures remain |

Clusters with valid results: P-TAB 22 (21 in the arms where `sffd_fire_incidents` has no result; 22 in the shift arms,
which succeeded), P-TS 12 (3 from E1, 9 from E1b). Detectors: zscore and iqr (rule family) and iforest, hbos, ecod, copod,
pca, knn, lof (ML family) on every valid participation. Arms: P-TAB registered x10 scale, scale x3 and x30, shift 2 and 8
column SD; P-TS registered level shift 6 SD, level shift 2 and 12 SD, spike 4 and 16 SD (series-scaled). No reserved
cluster was accessed (disjointness verified in `exploratory_e1_2026-12-04.md`).

## Family contrast per arm (rule mean recall minus classical-ML mean recall; cluster level)

| Arm | n | mean | t 95% | cluster bootstrap 95% | permutation p | Holm over 10 arms | leave-one-curator-out |
|---|---:|---:|---|---|---:|---:|---|
| P-TAB registered x10 | 21 | +0.125 | [+0.024, +0.226] | [+0.041, +0.224] | 0.0098 | 0.078 | [+0.096, +0.144] |
| P-TAB scale x3 | 21 | +0.037 | [-0.066, +0.140] | [-0.046, +0.139] | 0.476 | 0.952 | [+0.005, +0.054] |
| P-TAB scale x30 | 21 | +0.209 | [+0.106, +0.312] | [+0.119, +0.306] | 0.0003 | 0.0035 | [+0.185, +0.238] |
| P-TAB shift 2 SD | 22 | -0.046 | [-0.091, -0.002] | [-0.087, -0.004] | 0.042 | 0.253 | [-0.057, -0.037] |
| P-TAB shift 8 SD | 22 | -0.006 | [-0.105, +0.092] | [-0.095, +0.087] | 0.899 | 0.952 | [-0.029, +0.011] |
| P-TS level shift 6 SD (registered) | 12 | +0.066 | [-0.069, +0.201] | [-0.045, +0.187] | 0.307 | 0.921 | [+0.032, +0.140] |
| P-TS level shift 2 SD | 12 | +0.082 | [-0.035, +0.200] | [-0.010, +0.189] | 0.178 | 0.713 | [+0.047, +0.169] |
| P-TS level shift 12 SD | 12 | +0.109 | [-0.023, +0.241] | [+0.005, +0.228] | 0.090 | 0.449 | [+0.079, +0.142] |
| P-TS spike 4 SD | 12 | -0.073 | [-0.131, -0.016] | [-0.121, -0.024] | 0.020 | 0.137 | [-0.090, -0.043] |
| P-TS spike 16 SD | 12 | +0.111 | [+0.038, +0.185] | [+0.049, +0.172] | 0.007 | 0.066 | [+0.101, +0.154] |

The Holm column corrects the ten arm-wise permutation p-values as one exploratory family. Operators and severities are
analysed separately and are not pooled.

## What the data support

- The sign and size of the rule-minus-ML contrast depend on the fault mechanism and its severity. Large multiplicative
  faults (scale x30) favour the rule family by about 0.21 recall (the only arm that stays below 0.05 after Holm), the
  registered x10 scale by about 0.13 (Holm 0.078), while small scale and large additive shifts show no distinguishable
  difference, and a small additive shift (2 SD) shows a small ML advantage (0.05) that is not significant after correction.
- On P-TS the contrast turns from negative (spike 4 SD, ML slightly better) to positive (spike 16 SD, rules better) as
  severity grows. With 12 clusters and six curators this is suggestive and stays exploratory; the leave-one-curator-out
  ranges have the same sign as the estimate in every arm.
- Outlier clusters exist in several arms (P-TAB: `ademe_dpe`, `nyc_tlc`, `paris_urban_trees`; P-TS level shift 12:
  `cnc_five_axis_milling`, `dwd_germany`, `german_water_demand`, `metropt_porto`), so the contrast is heterogeneous across
  sources and a mean hides that.
- Complementarity (mean over clusters of the share of injected positives found by a rule detector only, an ML detector
  only, both, or neither, over all rule x ML pairs, equal budget per detector): "neither" is the largest share in most arms
  (0.36 to 0.83 for P-TAB, 0.18 to 0.68 for P-TS), and rule-only exceeds ML-only wherever rules lead the contrast. These shares
  are descriptive overlaps of per-detector alert sets, not the recall of a combined detector (a union of two alert sets
  exceeds the common 1 percent budget).

## What they do not support

- No claim of rule superiority or equivalence. The z-score and IQR rules read value magnitude directly, which is exactly what
  a multiplicative or large level fault changes; the large positive contrasts therefore describe those operators, not
  detection of natural anomalies in general.
- A confidence interval that contains zero is not evidence of equivalence.
- Nothing here is confirmatory: the clusters were selected for exploration and the 22 reserved clusters were not touched.
- Runtime and memory were not analysed in this note.
