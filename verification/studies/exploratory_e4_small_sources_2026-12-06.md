# Study E4: the registered arms on sources below the registered size floor (registered 2026-12-06, before any run)

Purpose `exploratory`; evidence class exploratory. Not confirmatory. E4 does not test E1, E2, E3 or F1 and does not change the confirmatory
protocol, sizing or reserve.

## Why this study, and what influenced it

The corpus audit of 2026-12-06 found that 84 groups carry no experimental evidence only because the registered unit floor (1,000 test units
under a 70/15/15 split, about 6,667 units) is not met. The floor protects confirmatory inference; it is not a reason to leave acquired,
structurally compatible sources unused in an exploratory study. E1, E2, E3 and F1 results were known when E4 was designed. They influenced
two choices only: the arms and detectors of E1 and E2 are reused unchanged (no arm, operator, severity or detector is added, dropped or tuned
from any outcome), and the profile below was chosen from structure counts, not from scores. No outcome of any E4 candidate was read.

## Research questions

1. Coverage: do the registered arms run, and with what failure and timeout record, on structurally small sources of every protocol?
2. Heterogeneity: is the rule-minus-ML contrast per arm as source-dependent on small sources as on E1 and E3 sources (descriptive)?
3. Sign recurrence: does the sign of the contrast per arm agree with E1 plus E3 (descriptive only: the budgets differ, see below)?
4. Size dependence: does the contrast move with the number of test units (rank correlation, descriptive)?
5. Cost: runtime and memory per detector on the new sources (operational analysis code unchanged).

## Profile `small_source` (a new, separately labelled profile; results are never pooled with the registered profile)

Split 50/10/40 (train, validation, test) by the protocol's native unit; test floor 100 units; alert budget 10 percent (at least 10 alerts);
injected positives max(10, k). A 1 percent budget cannot be evaluated on 100 test units, so the E1 budget is replaced, not reproduced.
Consequently recall values and the rule-minus-ML contrast of E4 and of E1 or E3 are different quantities and are compared by sign and by
heterogeneity only, never by difference. Injected prevalence follows k, so tables with few test units carry a high injected prevalence.
Secondary budgets 5 percent and 20 percent are computed from the stored scores with the positives fixed (sensitivity, not a primary).

## Population and selection (outcome-blind; rule fixed before any run)

Input: load-only probe rows of the 107 groups whose disposition is descriptive profile only, excluded with evidence, prior-evidence exposed or
represented by a sibling (`scientific-artifacts/probe_unevaluated_2026-12-06.json`, script digest in the study folder README). No detector was
scored, no fault injected, no label read. A participation is selected when its registered view loads, it meets the profile floors
(`protocol_engine.meets_floor`), its cluster is not in the confirmatory reserve, and, within one cluster and protocol, it is the largest group.
Result (`selection.json`): 93 participations in 92 groups and 92 clusters (P-TAB 45, P-REL 10, P-SEQ 11, P-NEST 17, P-TS 10) and 18 blocked
participations, each with its reason (8 load failures, 8 below the profile floor, 2 represented in the cluster by a larger group). The one
group represented by an evaluated sibling (`cincinnati_fire_dispatch`) runs as within-cluster descriptive evidence and does not enter cluster-level
inference. The five prior-evidence exposed and ten previously excluded groups are included; none is a confirmatory candidate under the registered floor.
No cluster of the confirmatory reserve (22 unexposed, 9 outcome-exposed) is touched, and no sibling of a reserved cluster is used.

## Arms, detectors, seeds

Arms: the ten E1 arms for P-TAB and P-TS (series-scaled) and the eight E2 arms for P-SEQ, P-REL and P-NEST, exactly as registered in
`exploratory-e3-new-clusters-2026-12-05` and `exploratory-e2-structural-2026-12-04`. Detectors: the rule family of each protocol and the seven
classical detectors, as in E1 and E2. Owner seed 207645263, one derived seed per participation shared by arms and detectors. 3,363 runs, one
subprocess per run, 900 s timeout, resumable, written straight into the durable store.

## Analysis plan (exploratory; unadjusted and Holm-adjusted p-values separate)

Unit of inference: the cluster. Per protocol and arm: cluster-level rule-minus-ML recall contrast with the existing routines (mean, t interval,
cluster bootstrap, sign-flip permutation, leave-one-curator-out and curator-block bootstrap where curators repeat); Holm over the arms of each
protocol. Heterogeneity: spread and outlier clusters. Recurrence: sign agreement per arm with the E1 plus E3 contrast (descriptive). Size
dependence: Spearman correlation of the per-cluster contrast with test units (descriptive). Failures, timeouts and ineffective injections
are reported by protocol, arm and detector and stay in the denominator. Structural protocols are reported per protocol with their ceilings
disclosed (native constraint rules read the property the operator breaks).

## Interpretation boundary

Injected anomalies only. Small sources give noisy per-cluster estimates; a high injected prevalence is a design property of the profile. Curators
repeat (UCI supplies many groups), so clusters are distinct datasets but not independent curation processes. No universal detector ranking is
claimed, and no result of E4 can serve confirmation.

## Authorization

The `exploratory` entry of the scope registry is rebound to this panel (digest `35583963a60b732f...`); E3 has no scheduled run left. The registry
still lists no confirmatory purpose. The study runs from a snapshot of its registering commit into the durable store.

## Erratum (2026-12-06, before any completed run)

The first launch from the registering commit `7d73ee77` was refused for all 52 attempted runs: the subprocess command line did not carry the
`profile` field, so the executor validated the registered 1 percent budget. No run completed and no data were scored; the attempt log is kept
(`scientific-artifacts/aborted_e4_attempt1_cli_missing_profile_2026-12-06.*`). The fix adds `--profile` to the executor command line and to the
runner (plumbing only; spec, panel, arms, detectors, seeds, profile and analysis plan are unchanged), and the study runs from a snapshot of the
fixing commit recorded in `scientific-artifacts/run-e4.sh`. The panel was already exposed at the first launch (D-02, D-08).
