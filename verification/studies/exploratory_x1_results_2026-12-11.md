# Study X1 results and review (2026-12-11), post hoc and exploratory

Superseded by `exploratory_x1_results_a1_2026-12-11.md` (amendment A1, full descriptors, E4, REML, selector). Kept unchanged as the record of the first, partial run.

Plan: `exploratory_x1_descriptor_stability_plan_2026-12-11.md` (unchanged). Code: `research/x1_analysis.py`; command `PYTHONPATH=research python -m x1_analysis`; machine-readable result `exploratory_x1_report_2026-12-11.json` (seed 20261211). Inputs are committed per-cluster contrasts (rule minus ML recall at the registered alert budget) of E1, E3 and E2, plus committed registry metadata. No detector was run, no label read, no reserved cluster opened. Nothing here is confirmatory.

## What was and was not feasible

| Plan question | Outcome |
|---|---|
| 1 Moderators | Not estimated. The gate of 30 clusters per arm is met only by five P-TAB arms (E1 and E3 combined, 35 or 36 clusters). The label-free descriptors available in committed metadata cover 19 or 20 of those clusters (units) and 14 (columns, missing-value flag); the remaining descriptors need the registered views on local disk and a descriptor-extraction step that was not built. |
| 2 Diversity | Done for inverse Simpson over curators; the Kish effective sample size is not computed because the cluster weights of E1 to E3 are not committed with the reports. |
| 3 Influence and stability | Done for the five arms (leave-one-cluster-out, leave-one-curator-out). |
| 4 Selector feasibility | Implemented and unit-tested; not evaluated on the corpus, because the single descriptor with the widest coverage (units, 19 or 20 clusters) is below the 30-cluster gate. No statement is made about whether a selector works. |
| 5 Missingness | Not done: failed and timed-out participations are not in the committed reports. |

E4 per-cluster contrasts are not committed (only arm summaries), so E4 is outside X1 until they are exported from the durable store. All other arms (P-TS 13 clusters, P-REL 17, P-SEQ 2 to 4, P-NEST 2) have fewer than 30 clusters and are described only.

## Results (five P-TAB arms; the arms share the same 35 or 36 clusters, so they are not independent)

| Arm (family, severity) | Clusters | Mean contrast | Effective curators | Largest curator share | Leave-one-curator-out range | Sign survives every removal |
|---|---:|---:|---:|---:|---|---|
| registered | 35 | 0.179 | 3.70 | 0.49 | 0.144 to 0.190 | yes |
| scale 3 | 35 | 0.056 | 3.70 | 0.49 | 0.038 to 0.068 | yes |
| scale 30 | 35 | 0.271 | 3.70 | 0.49 | 0.238 to 0.283 | yes |
| shift 2 | 36 | -0.055 | 3.90 | 0.47 | -0.062 to -0.050 | yes |
| shift 8 | 36 | 0.026 | 3.90 | 0.47 | -0.021 to 0.037 | no |

Reading, within limits: the sign of rule minus ML is positive for the registered arm and both scale arms and negative for shift 2, and each is stable to the removal of any single cluster or curator. For shift 8 the sign depends on which curator is removed, so that arm is inconclusive. About half the clusters come from one curator and the effective number of curators is below four of 35 clusters, so every statement is conditional on that concentration. These are descriptions of an exposed corpus, hypotheses for a future outcome-blind study, not tests.

## Adversarial review (model-assisted, not human)

1. Coverage gate. The rule "a descriptor must be known for at least 30 clusters" was fixed in code before any run but is not in the registered plan. It prevents a rank correlation on 19 points being reported as a result; it also means question 1 and 4 yield nothing. Disclosed here rather than relaxed.
2. Repeated participation: the contrasts come from reports that already aggregate participations per cluster; X1 does not re-verify that aggregation.
3. Budget profiles: E1 and E3 share the 1 percent budget and are combined; E2 and P-TS are not pooled with them; E4 (10 percent) is excluded.
4. Dependence: curator assignment is the registered mapping; clusters absent from a mapping are treated as their own curator, which would understate concentration. All 36 clusters of the five arms were checked to be mapped by the study files.
5. Selector design: a one-threshold rule on one descriptor with leave-one-curator-out evaluation is the minimum feasibility test; it cannot support a claim that a richer selector fails.
6. Multiplicity: no moderator family was estimated, so no Holm-adjusted claim exists.
7. Leakage: descriptors are registry facts (units, columns, missing flag); no label-derived quantity (prevalence) is used.
8. Implementation: the module was written before its tests (`TEST_FIRST_EXCEPTION`: exploratory analysis written from the registered plan, then characterised); expected values for Holm, effective numbers, influence and the selector constants were derived by hand and the selector pin only partly (the two constant policies are hand-checked, the selector value is a characterisation pin).

## Verification

`research/tests/test_x1_analysis.py` (17 tests, hand-computable cases, a synthetic evidence tree and the committed inputs) pass. Focused mutation of `research/x1_analysis.py` (mutmut 3.8.0, narrowed run in a scratch copy): 505 of 624 mutants killed (80.9 percent), 119 survived, none timed out. The module is therefore classified L1 (threshold 80 percent), which its measurement meets; the L3 target of 95 percent is not met, and the module must be promoted to L3 and re-measured before any of its values enters `publication_facts.py`. The survivors (mostly in the selector threshold search, bootstrap constants and report assembly, many apparently equivalent, for example initial sentinel values) were not individually reviewed. Its numbers carry that caveat.

## Deliverable synchronisation

No change to the paper, slides or Explorer in this cycle: the result is partial, uncertified at its tier and carries no claim beyond description of an exposed corpus. It enters `research/publication_facts.py` only after the descriptor extraction, the mutation review and the corpus-level reading are complete.

## Next steps

Build the label-free descriptor extraction from the registered views (local, no labels), re-run with the registered gate, export E4 per-cluster contrasts from the durable store, kill or classify the 119 survivors.
