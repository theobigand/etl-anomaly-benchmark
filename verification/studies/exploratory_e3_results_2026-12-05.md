# Study E3 results: the E1 design on 15 new clusters (exploratory, 2026-12-05)

Registration: `exploratory_e3_new_clusters_2026-12-05.md` (commit `ef797422`, before any run). Code: `research/extension_analysis.py` (commit
`b88264ee`, registered here as the analysis plan's implementation) and `research/fusion_analysis.py` unchanged (registration sha256
`07f2c59c...5499`). Raw runs: `scientific-artifacts/exploratory_e3_2026-12-05/`. Reports: `verification/evidence/exploratory-e3-new-clusters-2026-12-05/analysis/`.
Evidence class exploratory; nothing here is confirmatory.

## Execution

675 runs attempted, 675 completed, 0 failed, 0 timeouts (14 P-TAB clusters x 5 arms x 9 detectors, plus `elder_home` x 5 P-TS arms x 9 detectors).
The pilot rule-v1 replay was running at the same time (about one core each on a ten-core machine); no timeout occurred in either study at the time of writing.
75 participations, 0 incomplete, 0 stored-alert mismatches in the fusion reconstruction.

## Rule-family minus ML-family recall, by arm (cluster is the unit; positive means the rule family is ahead)

| Arm (P-TAB) | E3 mean (n=14) | E3 bootstrap 95% | E3 permutation p (unadjusted) | E1 mean | E3 - E1 [bootstrap 95%] | same sign |
|---|---|---|---|---|---|---|
| registered x10 | +0.261 | [+0.155, +0.371] | 0.0004 | +0.125 (n=21) | +0.136 [-0.007, +0.274] | yes |
| scale x3 | +0.084 | [-0.026, +0.201] | 0.19 | +0.037 (n=21) | +0.047 [-0.102, +0.195] | yes |
| scale x30 | +0.363 | [+0.245, +0.469] | 0.0002 | +0.209 (n=21) | +0.154 [+0.003, +0.298] | yes |
| shift 2 SD | -0.068 | [-0.121, -0.011] | 0.038 | -0.046 (n=22) | -0.021 [-0.089, +0.046] | yes |
| shift 8 SD | +0.076 | [-0.011, +0.164] | 0.13 | -0.006 (n=22) | +0.082 [-0.045, +0.206] | no |

The five pooled P-TAB arms (E1 plus E3, 35 or 36 clusters, 13 or 14 curators) have means +0.179, +0.056, +0.271, -0.055 and +0.026 in the order above.
The p-values in this table are unadjusted. Holm over the five P-TAB arms (registered plan; `paired_inference.holm`): registered x10 0.0015, scale x3 0.25,
scale x30 0.0012, shift 2 SD 0.11, shift 8 SD 0.25. Only registered x10 and scale x30 survive; shift 2 SD (unadjusted 0.038) does not.

P-TS (`elder_home` only, one cluster, no interval): rule minus ML is +0.004 (registered), -0.056 (level shift 2), +0.211 (level shift 12),
+0.315 (spike 4) and +0.174 (spike 16); the E1b means over 12 clusters are +0.066, +0.082, +0.109, -0.073 and +0.111 in the same order.
One cluster cannot be compared with those means beyond reporting both.

## Fusion (F1 applied unchanged; Holm family of 10, the five P-TAB arms x two co-primary contrasts)

| Arm | Fusion - ML member [bootstrap 95%] | Holm p | Fusion - rule member [bootstrap 95%] | Holm p | Fusion - leave-one-cluster-out member | Fusion - member average |
|---|---|---|---|---|---|---|
| registered x10 | +0.065 [+0.026, +0.108] | 0.044 | -0.195 [-0.281, -0.113] | 0.004 | -0.253 [-0.327, -0.177] | -0.065 [-0.105, -0.027] |
| scale x3 | +0.013 [-0.033, +0.057] | 1.00 | -0.071 [-0.156, +0.006] | 0.44 | -0.164 [-0.238, -0.094] | -0.029 [-0.063, +0.003] |
| scale x30 | +0.084 [+0.053, +0.120] | 0.001 | -0.279 [-0.378, -0.174] | 0.005 | -0.308 [-0.391, -0.222] | -0.097 [-0.149, -0.047] |
| shift 2 SD | -0.041 [-0.074, -0.007] | 0.23 | +0.026 [+0.002, +0.049] | 0.29 | -0.043 [-0.073, -0.014] | -0.007 [-0.018, +0.002] |
| shift 8 SD | +0.016 [-0.027, +0.056] | 1.00 | -0.060 [-0.127, +0.007] | 0.44 | -0.188 [-0.253, -0.123] | -0.022 [-0.057, +0.010] |

Complementarity on scale x30 (share of injected units): rule only 0.41, both 0.31, neither 0.23, ML only 0.05. Fusion-step median 0.04 s; median cost of the
nine-detector set 6.7 s against 1.2 s for a pair (median peak memory 334 MB against 266 MB).

## What this does and does not show

- The per-arm sign of the rule-minus-ML contrast recurs in four of five P-TAB arms; the one that does not (shift 8 SD) has an E1 mean near zero (-0.006), so
  a sign change there is within what the intervals allow. For the registered and scale x30 arms E3 sits above E1; the scale x30 difference interval just excludes
  zero (unadjusted, one of five), the registered one just includes it. The contrast sizes are heterogeneous (SD 0.11 to 0.22 across clusters), so the means are not stable
  population estimates.
- The F1 findings recur in part. Fusion beats the ML member in registered x10 and scale x30 (as in F1, with smaller gains: +0.065 and +0.084 against +0.089 and +0.120), and
  fusion remains below the leave-one-cluster-out member in all five arms with intervals excluding zero. It does not recur that fusion is at or slightly above the member
  average: in E3 it is below it in the two arms with the larger rule advantage (the interval excludes zero), which is what a fixed-pair fusion would do when one family
  dominates. So the F1 statement that fusion matches a member chosen without outcome information is supported only for the arms where the two families are close.
- All E3 clusters share one curator (`uci`); the 14 P-TAB clusters are distinct datasets, not independent curation processes, so intervals are likely too narrow for any
  population statement. Curator-block bootstrap and leave-one-curator-out are not reported for E3 alone. The fusion report was produced with a derived mapping (each
  cluster its own curator, `analysis/e3_fusion_mapping_per_cluster_curator.json`) because the module's curator checks need at least two curators; the curator fields of that
  report are not meaningful and are not used. The module itself was not changed.
- Injected anomalies only, one budget (1 percent), detector settings as registered; P-TS rests on one cluster.

## Not done

The second registered Holm family (all arms of the pooled E1+E3 analysis, unit the provenance cluster, 10 arms) was computed on 2026-12-06 by `xa.holm_families` from the permutation p-values already in the report; the five-arm family above reproduces the earlier hand computation. Pooled adjusted p: registered x10 and scale x30 below 0.001 (the Monte Carlo permutation gave p = 0, entered at its resolution 1/20,000, so these are bounds), shift 2 SD 0.022, P-TS spike 16 SD 0.026, level shift 12 SD 0.29, all others 0.78 to 0.85. Deviation from the registration ("Pooled: E1 and E3 P-TAB clusters", descriptive): the 10-arm family also contains the five P-TS arms. The registered P-TAB-only family of five arms gives adjusted p 0.00025 (registered x10), 0.00025 (scale x30), 0.0081 (shift 2 SD), 0.31 (scale x3) and 0.46 (shift 8 SD), from the same permutation p-values; the P-TS spike 16 SD result (0.026 in the 10-arm family) is therefore an additional exploratory inference that the plan did not register. The pooled family combines two studies per arm (not across arms), the P-TS arms rest on 13 clusters of which one is from E3, and the pooled analysis was registered as descriptive; the adjusted values are exploratory. The operational analysis of the E3 runs is in `verification/evidence/operational-performance-e3-2026-12-05/`. Not done: the P-TS single-cluster comparison with E1b beyond the descriptive row.
The recurrence layer (E3 minus E1) has bootstrap intervals only and no p-value, so no Holm adjustment applies to it; the registered plan's Holm over the five arms was applied to the E3 permutation p-values above.

## Which arms differ from zero after correction (reconciliation, 2026-12-06)

Three Holm families exist; they answer different questions and none is confirmation.

| Family | Registered | Data | Arms distinguishable from zero after Holm (0.05) |
|---|---|---|---|
| New study | Yes (primary for E3) | E3 clusters only, P-TAB, five arms | registered x10 (0.0015) and scale x30 (0.0012); shift 2 SD (0.11) does not |
| Pooled P-TAB | Yes, descriptive | E1 plus E3 P-TAB clusters, 35 or 36 clusters, five arms | registered x10 and scale x30 (0.00025 each, bounded by the permutation resolution) and shift 2 SD (0.0081); scale x3 (0.31) and shift 8 SD (0.46) do not |
| Ten-arm extension | No | Pooled P-TAB arms plus five P-TS arms (P-TS from 13 clusters, one from E3) | adds P-TS spike 16 SD (0.026) and moves shift 2 SD to 0.022 |

Earlier statements that "only two arms survive" refer to the E3-only family and remain correct for it; the pooled family adds shift 2 SD because
36 clusters give more power than 14 and its sign (negative, ML ahead of the rule) is opposite to the registered x10 and x30 arms. The
ten-arm family is an unregistered exploratory extension and must not be described as the registered analysis.
