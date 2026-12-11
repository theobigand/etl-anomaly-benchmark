# Study X1: descriptor, diversity, influence and stability analysis of the exposed archives (registered 2026-12-11, before any analysis)

Purpose `exploratory`; evidence class exploratory, hypothesis-generating. Not confirmatory. X1 runs no detector, injects no fault, reads no label and opens no reserved cluster.
It re-analyses the stored per-cluster outputs of E1, E1b, E3, E4 and F1 (E2 for the structural protocols, descriptively). It does not change the confirmatory protocol,
the D-15 sizing, the registered families, the lock or the reserve, and its numbers are never used to size or to select anything confirmatory.
Issue: ST-02 (milestone M09); it feeds AI-01 and AI-02 (M08) as feasibility evidence only.

## What influenced this plan (disclosure)

The headline outcomes of E1 to E4 and F1 are known to the author of this plan: the sign of rule-minus-ML depends on the mechanism, fusion does not beat the leave-one-cluster-out member, one curator
dominates E3. These findings motivate the questions. They do not select the descriptors: the descriptor list below is fixed from the corpus schema and the retrospective of 2026-12-10 and
uses no per-cluster outcome. Every result of X1 is therefore a hypothesis for a future, outcome-blind study, not a test.

## Questions

1. Moderators. Within each registered arm, which label-free source descriptors go with the per-cluster contrast (rule minus ML recall at the registered alert budget)? Reported as rank correlations and group differences with intervals.
2. Diversity. How diverse is the evaluated corpus: effective number of domains and curators, maximum share, Kish effective sample size, and coverage of descriptor strata? (The coverage instrument proposed by the council of 2026-11-21.)
3. Influence and stability. Does each arm's sign and magnitude survive removal of the largest curator, of each domain, and of each single cluster (leave-one-out)?
4. Selector feasibility. Does a label-free descriptor rule choose the better family per cluster with lower regret than "always rules" and "always ML" under leave-one-cluster-out and leave-one-curator-out? Feasibility only; no tuning on outcomes beyond the registered model list.
5. Missingness. Do failed, timed-out or inapplicable participations depend on the descriptors?

## Population and exclusions

Clusters with an evaluated participation in E1, E1b, E3, E4 or F1 per `verification/evidence/coverage/corpus_disposition_2026-12-06.json`. Excluded: every cluster of the confirmatory reserve (23 unexposed, 9 outcome-exposed),
every group without an evaluated participation, and anything outside the stored outputs. One value per cluster and arm: repeated participations of a cluster are aggregated before any analysis (median of its participations, registered here).
E1/E3 (budget 1 percent) and E4 (budget 10 percent, profile `small_source`) are different quantities: analyses run within study, and cross-study statements use sign and rank only, never differences of magnitudes.

## Registered descriptors (label-free, computed from the registered views or the registry)

Number of units (log scale), number of columns, share of numeric, categorical and text columns, missing-cell share, column cardinality summary (median, maximum), duplicate-row share, protocol,
category, domain, curator, size bucket (quartiles of units), registered timestamp availability. Excluded by design: any descriptor derived from labels (natural prevalence, class balance), because a deployed selector
cannot use them. Injected prevalence is design-determined (k) and enters only as a covariate in the size analyses of E4.

## Models and multiplicity

- Moderators: Spearman rank correlation of each numeric descriptor with the per-cluster contrast, bootstrap over clusters (2,000 resamples, fixed seed 20261211), and for each categorical descriptor the difference of medians between levels with at least 5 clusters.
- Curator and domain dependence: a random-intercept model for curator (Gaussian, restricted maximum likelihood) as a sensitivity analysis next to cluster-robust intervals; reported, not selected.
- Multiplicity: Holm within the family of descriptors per arm and study; across arms results are descriptive. No result is called significant outside its Holm family.
- Diversity: effective number as the inverse Simpson index; Kish n_eff = (sum w)^2 / sum w^2 with the weights the cluster weights used by E1 to E4.
- Selector feasibility: leave-one-cluster-out and leave-one-curator-out with a shallow decision tree and a regularised logistic model on the registered descriptors; regret = oracle-best family contrast minus chosen-family contrast, compared with the two constant policies; intervals by cluster bootstrap.
- Missingness: failed and timed-out participations are counted in explicit denominators per arm; association with descriptors by the same rank and group statistics.

Everything else (additional descriptors, models, subsets) requires an amendment dated before it is run; analyses not listed here are labelled unregistered in any report.

## Outputs and synchronisation

A machine-readable report and a results note under `verification/studies/`, regenerated by one command. Any claim derived from it enters the paper, the deck and the Explorer from the shared facts (`research/publication_facts.py`) in the same cycle, labelled post hoc and exploratory, with the denominators above.
New executable code lives in a governed `research/` module with a risk-tier entry, a focused mutation record and tests written first.

## Stop conditions

Stop and record the reason if: any reserved cluster appears in an input; fewer than 30 clusters remain in an arm (that arm is described, not modelled); an input fingerprint differs from its registered value (a replay, not a restamp, is needed).

## Erratum, 2026-12-11 (before any analysis)

The exclusion paragraph counts the confirmatory reserve as "23 unexposed, 9 outcome-exposed" clusters. In `group_coverage_matrix_2026-12-06.json` the reserve is 23 groups
(`reserved_holdout`) in 22 clusters plus 9 outcome-exposed groups in 9 clusters. The exclusion rule is unchanged: every cluster that holds a reserved group is excluded. Only the count was wrong.

## Amendment A1, 2026-12-11 (before any association of a descriptor with a contrast)

Written after the first X1 run (which used only committed registry metadata and showed that descriptor coverage, not the method, blocked questions 1, 4 and 5) and before any
descriptor was extracted from a view. The plan, the 30-cluster gate, the exclusions and the multiplicity rule are unchanged. This amendment only fixes definitions the plan left open.
No per-cluster outcome was consulted to choose them.

1. E4 enters as its own study. Its per-cluster contrasts are exported from the durable store (the stored run results, no detector is run) and analysed within the `small_source` profile (budget 10 percent).
   E4 is never pooled with E1 and E3 (budget 1 percent); cross-study statements use sign and rank only. The export is checked against the committed E4 report (identical aggregate) and, for E1 and E3, against
   the committed per-cluster differences of the E3 extension report.
2. Descriptors are computed for P-TAB groups only, by the registered loader of the executor (`load_real`), which verifies the view digests and never reads a column whose name matches the ground-truth vocabulary.
   They are label-free and use only the table prefix the loader reads (rows read are recorded next to registry units).
   - `log10_units`: log10 of the registry units of the group. `columns`: columns after the ground-truth filter.
   - `share_numeric`, `share_categorical`, `share_text`: numeric dtype; non-numeric (or boolean) with at most half of its values distinct; other non-numeric.
   - `missing_share`: share of null cells. `duplicate_share`: share of fully duplicated rows.
   - `log10_card_median`, `log10_card_max`: log10(1 + distinct values) per column, median and maximum.
   - `has_time`: whether the registered time-column rule finds a timestamp column.
   - A cluster takes the median of its groups. Categorical descriptors are `category` (registry stratum), `domain` and `curator` (registry source attributes). A level is analysed when it holds at least five clusters of the arm.
3. Moderators: Spearman with the registered bootstrap and Holm over the numeric descriptors of an arm. Categorical: for the levels with at least five clusters, the difference between the largest and
   the smallest level median, with a label-permutation p-value (2,000 permutations, seed 20261211) and Holm over the categorical descriptors of the arm.
4. Kish effective sample size: weights are the number of complete participations of each cluster in the arm (the registered analyses weight clusters equally, so over clusters Kish equals n and says nothing;
   over participations it measures how unequal the evidence per cluster is). Both are reported.
5. Selector: label-free numeric descriptors only; models fixed to a decision tree (depth 2, at least 3 clusters per leaf) and an L2 logistic regression (C = 1, standardised inputs); target "rules at least as good as ML";
   evaluation by leave-one-cluster-out and leave-one-curator-out; regret as defined above against always-rules and always-ML; paired cluster bootstrap interval of the regret difference. A training-majority policy
   is added as a third comparator and labelled unregistered.
6. Missingness: per study and protocol, the attempt logs give attempted, completed and failed participations with the recorded reason. Descriptors exist only for P-TAB, so association with descriptors is estimable
   only for P-TAB; where every attempted group completes, that is reported and no association is fitted.

## Erratum to A1, 2026-12-11 (after the first descriptor extraction, before any association was read)

1. A1 says it was written before any descriptor was extracted. A shape probe (rows and columns of every registered P-TAB view through the executor's loader, no association with any contrast) ran before A1 was committed.
   It printed table shapes only. No contrast was read next to a descriptor before A1 and no definition was chosen from it.
2. A1 item 3 split the Holm correction into a numeric and a categorical family. The plan's family is every descriptor of an arm together. The report carries the plan-literal value as `holm_p` (the value to read) and the
   split value as `holm_p_within_kind`, labelled secondary.
3. The curator random-intercept sensitivity model of the plan is implemented as a one-way REML fit (no new dependency; checked against the closed-form ANOVA estimator on balanced data).
4. Leave-one-curator-out selector intervals are reported twice: the registered cluster bootstrap and a bootstrap that resamples the held-out curators, which respects the dependence.
5. The 30-cluster gate for a descriptor and for an arm is an implementation rule fixed before the first run; it is not in the registered text above and is reported as such.
