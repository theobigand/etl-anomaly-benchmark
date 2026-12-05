# F1 results: common-budget reciprocal-rank fusion (exploratory, 2026-12-05)

Evidence class: exploratory, not confirmatory. Registration: `exploratory_fusion_f1_2026-12-05.md` (commit f6b64f58, sha256
07f2c59c...5499); analysis code frozen in commit 09bde97f before any real score was read; no registered element was changed after
the first outcome. Machine-readable report: `verification/evidence/exploratory-fusion-f1-2026-12-05/fusion_report.json`. Inputs:
replayed E1 and E1b scores (integrity manifest recorded in the report). Inference unit: the provenance cluster (P-TAB 21 to 22,
P-TS 12). Injected anomalies only; batch top-k setting; not a deployment claim.

## Amendment record (plumbing only, no registered element changed)

The first run used the analysis code of commit 09bde97f. After it, the code was changed in commit ac37498f without touching any
registered estimand, rule or constant: the unused `cluster_of` argument of the report and an unread `group` key were removed, and
the registered "fusion step timed separately" item, which the first run computed but did not write, is now reported per arm
(`fusion_step_median_seconds`, median 0.08 to 0.11 s per participation-arm, scores already in memory). The analysis was rerun on
the committed code: every other field of the JSON is identical to the first run (verified by a full structural comparison); the
first-run file is kept in the durable store as `fusion_report_f1_2026-12-05_first_run.json`. The committed report is the rerun.

## Integrity

167 participation-arms, all complete (nine detectors each), none excluded. Recomputing all 1,503 stored alert sets under the
registered SHA-256 tie rule gave 0 mismatches. Tie blocks are large (up to about 100 times k), so the average-rank rule for fusion
matters; it is applied as registered.

## Co-primary: fusion minus each member at the same k (mean over 14 pairs, then over clusters)

Cluster bootstrap 95 percent interval; Holm over 20 permutation p-values.

| Arm | n | vs rule member | vs ML member |
|---|---:|---|---|
| P-TAB registered x10 | 21 | -0.036 [-0.099, +0.019] | +0.089 [+0.051, +0.132], Holm 0.005 |
| P-TAB scale x3 | 21 | -0.012 [-0.071, +0.038] | +0.026 [-0.011, +0.071] |
| P-TAB scale x30 | 21 | -0.089 [-0.152, -0.030], Holm 0.19 | +0.120 [+0.079, +0.165], Holm 0.001 |
| P-TAB shift 2 SD | 22 | +0.029 [+0.001, +0.057] | -0.017 [-0.033, -0.001] |
| P-TAB shift 8 SD | 22 | +0.013 [-0.044, +0.066] | +0.006 [-0.035, +0.051] |
| P-TS level shift 6 SD | 12 | -0.003 [-0.057, +0.046] | +0.063 [-0.008, +0.135] |
| P-TS level shift 2 SD | 12 | -0.011 [-0.054, +0.020] | +0.072 [+0.005, +0.153] |
| P-TS level shift 12 SD | 12 | -0.040 [-0.087, -0.000] | +0.069 [-0.002, +0.144] |
| P-TS spike 4 SD | 12 | +0.049 [+0.021, +0.079], Holm 0.14 | -0.024 [-0.064, +0.012] |
| P-TS spike 16 SD | 12 | -0.046 [-0.076, -0.014], Holm 0.35 | +0.066 [+0.022, +0.103], Holm 0.23 |

Only two of the 20 contrasts survive Holm at 0.05: fusion beats the ML member in the two large-scale P-TAB arms (x10, x30). In those
arms the rule member is the stronger one, so this is fusion recovering part of the gap to the better member, not exceeding it.

## Secondary

- Fusion minus the member average is small and positive in every arm (+0.006 to +0.030); the interval excludes zero in 3 of 10 arms.
  It is a low bar: any combination of two members lies between them when the members differ much.
- Fusion minus the member selected without the evaluated cluster's labels (leave one cluster out) is negative in all ten arms and
  excludes zero in 7: a fixed choice of the generally stronger member within an arm beat the fusion. Fusion minus the member
  chosen with hindsight (oracle, not a fair comparator) is negative in all arms, -0.05 to -0.18.
- Family fusions (rule x2, ML x7, all nine) exceed their members' mean by up to +0.13, driven by the ML family; the nine-detector
  fusion costs about 5 times the median compute of a pair (about 13 to 16 s against 2.6 to 3.5 s, estimated from member runs, not an
  end-to-end measurement).
- Complementarity at the registered budget: the share of injected units found by exactly one member is large (for example P-TAB
  x30: rule only 0.31, ML only 0.10, both 0.23, neither 0.36), consistent with the E1 finding that the families fail in different
  places, yet fusion at the same k recovers only part of that because the alert budget is fixed.
- Budget sensitivity (descriptive, no tests): the fusion-minus-ML-member contrast is larger at 2k than at k in 8 of 10 arms
  (for example P-TAB x30: +0.234 against +0.120) and mostly smaller in magnitude at k/2; the fusion-minus-rule contrast keeps its
  sign in most arms. The union of the two top-k sets at 2k is in the JSON as a reference only, not a method.

## What the data support

Within these ten operator arms and 34 clusters, rank fusion with a fixed constant behaves as insurance between its members: it
removes most of the loss against the member that is worse in the arm, and gives up most of the gain of the member that is better.
It did not beat a sensibly chosen single member, and no arm shows a fusion gain over both members with an interval that excludes
zero (P-TAB shift 8 SD is positive against both, with intervals spanning zero). This is hypothesis-generating:
the study was designed after E1, it measures injected faults with known mechanism, and the fusion constant and the pairs were not
tuned. The result is consistent with the observed large complementarity but shows it is not recovered at equal alert budget by plain
reciprocal-rank fusion. It does not show that no combination method can; learned or rule-guided prioritisation remain untested.

## Limits

Per-arm analysis assumes the mechanism is known; the batch top-k setting; recall bounded by k over the injected count; the
leave-one-cluster-out member uses other clusters of the same arm, which a deployment would not have for an unseen mechanism;
cost is estimated from member runs. No result here is confirmatory, and none touches a reserved cluster.
