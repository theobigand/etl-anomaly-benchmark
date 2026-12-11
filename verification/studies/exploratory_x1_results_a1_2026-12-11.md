# Study X1 results under amendment A1 (2026-12-11), post hoc and exploratory

Plan: `exploratory_x1_descriptor_stability_plan_2026-12-11.md` with Amendment A1 and its erratum. Code: `research/x1_analysis.py`; steps `export`, `descriptors`, `analyse`. Inputs: `exploratory_x1_inputs_2026-12-11.json` (per-cluster contrasts, participations and attempt tables read from the durable store, checked against the committed reports), `exploratory_x1_descriptors_2026-12-11.json` (label-free descriptors of 81 groups from the local registered views). Result: `exploratory_x1_report_a1_2026-12-11.json` (seed 20261211). Supersedes `exploratory_x1_results_2026-12-11.md`, which describes the first, partial run. No detector was rerun, the archive is unchanged, no label was read, no reserved cluster is an input (the stop condition is enforced in code). Contrast = rule minus ML recall at the alert budget; E1, E1b and E3 use 1 percent, E4 uses 10 percent (`small_source`), so E4 is analysed as its own study and never pooled. Nothing here is confirmatory.

## What was done

| Plan question | Outcome |
|---|---|
| 1 Moderators | Done for the modelled P-TAB arms (E1+E3: 35 or 36 clusters; E4: 45), 10 numeric descriptors plus category, domain and curator, bootstrap Spearman intervals, Holm over the whole descriptor family of an arm (plan-literal) and within kind (secondary). Descriptor coverage of the 81 groups is complete (no extraction failure). |
| 2 Diversity | Inverse Simpson over curators and domains, Kish effective size over clusters and over participations. |
| 3 Influence and stability | Leave-one-cluster-out and leave-one-curator-out (and domain) for every modelled arm; one-way random-intercept REML by curator. |
| 4 Selector feasibility | Leave-one-cluster-out and leave-one-curator-out, depth-2 tree and L2 logistic regression against always-rules, always-ML and the train-majority policy, regret with a cluster bootstrap and a curator-block bootstrap. Features are the ten label-free descriptors; no label-derived quantity. |
| 5 Missingness | Attempted clusters without a complete participation in an arm, per arm; an association is estimated only with at least 5 absent and 5 present clusters. In E1+E3 one cluster is absent, in E4 none, so no association is estimable. |

Arms with fewer than 30 clusters (P-TS 13 and 10, P-REL 17 and 8, P-SEQ 2 to 11, P-NEST 2 and 16) are described, not modelled. The 30-cluster gate is an implementation rule stated in the erratum, not a plan threshold. The E1+E3 and E4 cluster sets are different clusters, so there is no overlap to resolve (`cross_study_overlap` is empty).

## Results (registered fault arm; the other P-TAB arms are in the report)

| | E1+E3 (1% budget) | E4 (10% budget) |
|---|---:|---:|
| Clusters | 35 | 45 |
| Mean contrast (rule minus ML) | 0.179 | 0.231 |
| Effective curators (inverse Simpson) | 3.70 | 1.64 |
| Largest curator share | 0.49 | 0.78 |
| Kish n over clusters / participations | 35 / 35 | 45 / 45 |
| Leave-one-curator-out range of the mean | 0.144 to 0.190 | 0.213 to 0.244 |
| Sign survives every removal | yes | yes |
| REML curator ICC (boundary) | 0.029 (no) | 0.0 (yes) |
| REML mean, 95% interval | 0.174, 0.092 to 0.256 | 0.231, 0.157 to 0.304 |

Reading, within limits:

- **Direction.** In both studies rules recall more than the ML detectors at the registered arm on average and the sign is stable to removing any cluster, any curator or any domain. This describes an exposed corpus; it is not a test and not a ranking claim.
- **Moderators.** No numeric descriptor survives the plan-literal Holm family (smallest adjusted p: E1+E3 `has_time` rho -0.39, p 0.020, Holm 0.216; E4 `columns` rho -0.29, p 0.049, Holm 0.543). Nothing is reported as a moderator.
- **Category.** The category difference is nominally significant within kind (E1+E3: 0.31, Holm within kind 0.027; E4: 0.37, 0.019) and not in the plan-literal family (0.162 and 0.114). The conservative reading is the plan-literal one: not supported. Category and curator are partly confounded (one origin supplies 52 of 81 groups), so even the nominal difference cannot be attributed to category.
- **Diversity.** Kish over participations equals the cluster count (one participation per cluster in these arms), so it carries no information beyond the cluster count. Curator diversity is low, markedly in E4 (78 percent from one curator), so the intervals above are conditional on that concentration.
- **Selector.** Against always-rules, a depth-2 tree does no better than the constant rule under leave-one-cluster-out in E4 (regret difference -0.007, 95% interval -0.042 to 0.027) and is not better under leave-one-curator-out in E1+E3 (+0.106; cluster-bootstrap interval 0.043 to 0.173, curator-block interval 0.0 to 0.16, which is the appropriate one when whole curators are held out and reaches zero); the logistic model is not better either. Both beat always-ML. In a corpus where the rule wins on average, a selector that cannot beat the best constant policy shows no feasibility under these descriptors; this does not show that no selector exists, and richer descriptors or more clusters were not tried (this is a feasibility test, not a search).

## Limits

Post hoc and exploratory; exposed corpus; E1+E3 and E4 differ in budget profile and in curator composition and are not comparable cell by cell; the moderator test has low power at 35 to 45 clusters; descriptors are medians over a cluster's groups; the bootstrap and permutation counts (2000) bound the p-value resolution; the REML estimate is implemented without a statistics package and agrees with the closed form on balanced groups (tested) but is not cross-checked against an external implementation.

## Adversarial review (model-assisted, not human, not independent)

The review has two parts. Before the final mutation run, an adversarial pass over the plan, the amendment and the code found and fixed: the missing reserve guard, a missingness population taken from completed arms instead of attempts, a one-way random intercept absent, a Holm family narrower than the plan, a curator-block interval missing for the selector difference, a crash of the influence range when all clusters share one curator, and several unpinned constants. After the final run, a second model-assisted review (an advisor model reading the whole transcript and the committed record) found: the superseded measurement record had been deleted instead of kept (restored, the facts regenerated: focused records total 123, current 108), the margin over the L3 threshold is two mutants and rests on a merged count (a single full rerun on the final source replaced it and gave the same count, 1734 of 1823), the curator-held-out selector difference was quoted with the cluster interval instead of the curator-block interval (corrected above). Remaining caveats are stated above (conservative Holm reading, category and curator dependence, uninformative Kish, separate profiles). The review is a model-assisted check; no human review is claimed.

## Verification and tier

Tests: `research/tests/test_x1_analysis.py` (hand-computed cases, the REML closed form, a synthetic store and tree, the committed inputs, golden pins for the bootstrap and learner settings). Focused mutation of `research/x1_analysis.py` (mutmut 3.8.0, scratch copy): 1734 of 1823 mutants killed, 89 survived, none timed out, raw 95.12 percent, which clears the L3 threshold (95 percent) without any equivalence exclusion (`docs/thesis-remediation/evidence/focused-x1-analysis-a1-2026-12-11/measurement.json`; one full run on the final source, which reproduces the count of an earlier merged measurement exactly; the margin over the 1732 kills needed is two mutants). The survivors are classified by reason and none is marked equivalent; the residual weakness is the registered learner settings and the optimiser bounds. The module is classified L3 because its output could enter a stated result; no value enters `publication_facts.py`, the manuscript, the slides or the Explorer from this study. This measurement is a local development record, not the controller campaign. TEST_FIRST_EXCEPTION (exploratory analysis written from the registered plan, then characterised) stays recorded.

## Deliverable synchronisation

Disposition (revised after review): no change to `publication_facts.py`, the manuscript, the slides or the Explorer. The first version of this section said the module was not certified at its tier; that reason is superseded, because the module now has a focused measurement at L3. The decision rests on the findings themselves:

- What the study supports is descriptive: on the exposed corpus the rule family recalls more than the ML family at the registered arm and the sign survives every cluster, curator and domain removal; curator concentration is high (one curator supplies 78 percent of the E4 clusters). The paper already presents E1 to E4 as exposed-corpus results and states the curator dependence, so these statements add no claim.
- What would be new are negative results (no moderator survives the plan-literal Holm family; a depth-2 tree or a logistic model does not beat the best constant policy; missingness association not estimable). They are limits of a 35 to 45 cluster sample with one dominant curator, not findings about detectors. Putting them in the deliverables as results would invite a ranking or feasibility reading the data cannot carry.
- The registered criteria were not relaxed to reach a publishable result.

Resolving the limitation needs, in order: a larger and more curator-diverse set of clusters (the coverage proposal D-01 and the confirmatory program of M09), the descriptors computed on the new groups before any outcome is read, and the selector rerun with leakage-safe splits on that data. Until then the report and this note are the record; when D-01 data exist, the facts are generated from the report and the paper limitations paragraph is updated in the same cycle.
