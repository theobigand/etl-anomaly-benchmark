# Confirmatory design assessment (2026-12-20)

Status: assessment for the freeze record; it opens, freezes, authorizes and runs nothing, and no reserve cluster was read. The owner approved the preparation of the confirmatory package on 2026-12-18
(standing delegation). Tools: `tools/design_assessment.py` (reuses the simulation of `tools/family_sizing.py`; seed 20261221, 1,500 repetitions, clusters in steps of 20, correlation between detector
families 0.5), record `design_assessment_2026-12-20.json`. Exploratory inputs: the neural study (`verification/studies/exploratory_e6_neural_results_2026-12-20.md`) and the tuning study
(`verification/studies/exploratory_e7_tuning_2026-12-20.md`, results note when its analysis is complete).

## 1. Relevance and feasibility are separate

Scientific relevance asks which difference between the families an operator would care about; statistical feasibility asks which difference the corpus can confirm. Nothing in the project establishes that
0.10 recall points is the smallest difference that matters: it is the smallest the available clusters can confirm, and a confirmatory result at 0.10 is inconclusive about smaller differences. The
registered 0.05 stays the registered value; the amendment to 0.10 is a power-driven concession and is not justified retrospectively by any exploratory estimate. The exploratory studies are used for one
thing only: planning standard deviations and the variability of the neural contrasts, which the earlier sizing marked as unmeasured.

## 2. The family-of-three question

The three contrasts (rules minus classical, classical minus neural, rules minus neural) are linearly dependent on the same clusters; "all three equal 0.10" is not a possible state. The registered rule of
the neural study, applied unchanged, gave the variability ratio k = max(sd(b), sd(rn)) / sd(a) = 1.62 on the primary arm, upper 90 percent limit 2.57 (above the rule's 1.5), so the planning basis is
contrast a alone and the other two are secondary. The same rule on the four other arms gave 1.10 to 1.48 (limits 1.22 to 1.77). The measured k is a recall-based proxy of the F1 contrasts of the family and
rests on 24 to 25 exposed clusters; its interval is wide.

## 3. Planning effects and standard deviations

| Quantity | Value | Source and reading |
|---|---|---|
| Effect of interest | 0.05 registered, 0.10 proposed | Registered 2026-12-04; amendment not in force; no exploratory estimate substitutes for it |
| sd of contrast a, pilot | 0.181 (15 clusters) | pilot, recall at 1 percent |
| sd of contrast a, registered planning value | 0.318 = 0.181 x 1.755 | registered rule |
| sd of contrast a, neural study, 25 exposed clusters, five arms | 0.080 (registered arm), 0.113 to 0.326 (injected arms) | exploratory; the registered planning value is at the top of this range |
| Mean of contrast a, neural study | -0.047 (registered arm), -0.043 to -0.263 (injected arms) | descriptive, optimistic best-of-family maxima; direction is rules below classical |
| Standardized effect of a (mean / sd), neural study | 0.59 (registered arm), 0.65 to 1.1 (injected arms) | planning value 0.10 / 0.318 = 0.31 is more demanding than every observed arm |

The exploratory standardized effects exceed the planning value in every arm, so the planning values are conservative by this evidence; they are not used to lower the requirement, because the exploratory
panel is exposed, small (25 clusters) and measures recall at 1 percent with best-of-family maxima, not the F1 contrasts at equal budget.

## 4. Requirements in effective clusters (joint criterion: every contrast with a true non-zero effect rejected together at 0.80)

Effect 0.10, correlation 0.5; sd of a is the planning sd; "single" is contrast a alone at level 0.05; "gate" tests a first and then b and the third contrast by Holm; Holm is Holm over the three.

| sd of a | k | single (a) | gate, equal gaps | gate, only a | Holm joint, equal gaps | Holm joint, only a |
|---|---|---:|---:|---:|---:|---:|
| 0.181 | 1.00 | 40 | 40 | 40 | 40 | 60 |
| 0.181 | 1.62 | 40 | 60 | 80 | 60 | 80 |
| 0.181 | 2.57 | 40 | 140 | 160 | 140 | 160 |
| 0.318 | 1.00 | 100 | 120 | 120 | 120 | 140 |
| 0.318 | 1.62 | 80 | 180 | 220 | 180 | 220 |
| 0.318 | 2.57 | 100 | 420 | 500 | 420 | 500 |

At effect 0.05 only contrast a alone at the pilot sd is feasible (120 effective); at sd 0.318 it needs 320 and the family cannot be sized within 640 once k reaches 1.62.

## 5. Raw clusters, design effect and supply

Raw clusters are effective clusters times the design effect. Supply: the first candidate list has 145 (cautious) to 176 (best case) clusters; the extended list, with the third acquisition draw, 225 to 259. The
empirical design effect is a median of 1.17 and 1.42 for small sources (`DESIGN_EFFECT_EMPIRICAL_2026-12-20.md`); 1.3 stays the registered planning value.

| Design | effective | raw at 1.3 | raw at 1.7 | raw at 2.0 | covered by 225 / 259 |
|---|---:|---:|---:|---:|---|
| single a, effect 0.10, sd 0.318 (analytic 82) | 80 to 100 | 104 to 130 | 136 to 170 | 160 to 200 | yes under all four design effects |
| family joint, sd 0.318, k = 1.62 | 180 to 220 | 234 to 286 | 306 to 374 | 360 to 440 | only at design effect up to about 1.0 to 1.2 (225) or 1.2 to 1.4 (259) |
| family joint, sd 0.181, k = 1.62 | 60 to 80 | 78 to 104 | 102 to 136 | 120 to 160 | yes |
| family joint, sd 0.318, k = 2.57 (upper limit) | 420 to 500 | 546 to 650 | above supply | above supply | no |

Sensitivity of the supply: the cautious count of the extended list ranges from 109 to 225 over a grid of 36 duplication rules and is 152 if every shared uploader, community or creator name of the Zenodo
records counts as a link (`DUPLICATION_RULE_SENSITIVITY_2026-12-20.md`, `ZENODO_LINKAGE_2026-12-20.md`). Under every one of these readings contrast a alone at effect 0.10 is covered at design effect
1.3 (107 to 130 raw); the family at the registered sd is not covered by 152 or fewer clusters, and covered by 225 only when k is at most about 1.6 and the design effect near 1.0 to 1.2. Licensing:
the licence classes in `CANDIDATE_LICENCES_2026-12-20.md` are catalogue statements; clusters whose terms forbid use would reduce the supply by their count, and the condition on origin and licence stays open.

## 6. Recommendation for the freeze record (nothing is frozen)

1. Contrast a alone (rules against classical) is the only confirmatory contrast; the neural contrasts and the third are reported as secondary with their intervals and no confirmatory claim. This follows
   from the rule registered before the neural study and needs no assumption that nothing measures.
2. A gatekeeping or Holm family is not proposed: it fits the supply only if the neural variability is at or below its measured estimate, the planning sd is not the registered one, and the design effect is
   near its lower plausible range; each of the three conditions is unsupported with the data in hand.
3. The effect of 0.10 is stated as a power-driven concession on the registered 0.05, which stays exploratory; the family requirement of 142 is withdrawn (the draft record now carries 286 raw clusters,
   the upper end of the joint family requirement at k = 1.62, as a reference only).
4. The freeze record states which cluster reading it adopts (cautious) and carries the others as sensitivity; the design effect is carried as an assumption with the empirical median beside it.

## 7. Open before any freeze

Origin and licence reading of the listed tables; the dated and signed freeze record; the lift and the bound authorization. None is taken here, and the study stays unopened.

## Limits

Planning, not evidence of effect; standard deviations and k are recall proxies from 24 to 25 exposed clusters; simulation steps of 20 clusters; independence of clusters assumed with a stated design effect;
the Zenodo records' independence rests on stated authors.
