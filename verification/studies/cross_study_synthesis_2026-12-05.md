# Cross-study synthesis of the exploratory program (2026-12-05)

Evidence class: exploratory throughout. Nothing here is confirmatory; the confirmatory lock stays active (D-15 sizing is not
satisfied: the usable unexposed reserve is 22 clusters, or 31 clusters counting 9 outcome-exposed ones that D-02 excludes from confirmation, against 416 required by the conservative sizing). Every claim names its
unit of inference, its denominator and the study that supports it. Injected anomalies by versioned operators only: no study here
measures detection of natural anomalies. Source of each number: the study notes and the machine-readable reports they cite.

## Corpus and coverage denominators (derivation: `verification/evidence/coverage/corpus_disposition_2026-12-05.json`)

235 provenance groups in 231 clusters, one disposition each (cluster and group counts differ because several groups can share a cluster). The table below is the
2026-12-05 disposition file built by `research/corpus_disposition.py` with the E3 extension and the audit's outcome-exposure class (the 24 `pending_selection` groups became 15 evaluated and 9 reserved but outcome-exposed); the coverage matrix is regenerated from it:

| Disposition | Groups | Clusters | Meaning |
|---|---:|---:|---|
| exploratory_evaluation_e1 | 34 | 34 | executed in E1 (E1b amendment for P-TS) |
| pilot_evidence | 24 | 24 | executed in the pilot |
| exploratory_evaluation_e2 | 23 | 23 | run in E2 (structural protocols; valid results for P-REL 17, P-SEQ 4, P-NEST 2 clusters, descriptive for the last two) |
| represented_by_cluster_sibling | 1 | 1 | planned for the structural study, but its cluster is already represented by an E2 group |
| exploratory_evaluation_e3 | 15 | 15 | the 24 `pending_selection` groups of the probe, evaluated in E3 (14 P-TAB, 1 P-TS) |
| reserved_holdout | 23 | 22 | not scored; unexposed, usable for confirmation |
| reserved_outcome_exposed | 9 | 9 | not scored; reserved by the E3 split rule but outcome-exposed, excluded from confirmation by D-02 |
| prior_evidence_exposed | 5 | 5 | exposed by earlier work |
| descriptive_profile_only | 84 | 82 | below the executor floors; descriptive use only |
| excluded_with_evidence | 17 | 17 | failed load or structural checks, reasons recorded |

Executed groups are therefore a subset of the acquired corpus: the pilot (24), E1 (34), E2 (23) and E3 (15) cover 96 groups; E2 has valid results for
P-REL 17, P-SEQ 4 and P-NEST 2 clusters only. That is not the breadth of 235. Fifteen records remain ungrouped (14 Monash series blocked on unread upstream terms, `openfda_drug_label`
licence-cleared but without a governed view). The historical four datasets receive no special weight in any study here.

## Study ledger (denominators kept separate)

| Study | Scope | Scheduled | Completed | Failed / timed out | Unit |
|---|---|---:|---:|---|---|
| Pilot (rule v1 + rule-v2 rerun) | 24 clusters, 26 participations | 223 | 197 | 68 failures kept (44 superseded by the rerun), 2 timeouts; replayed 2026-12-05 with every committed analysis quantity reproduced exactly | cluster |
| S1 (P-TS per-series scaling) | 4 clusters | 36 | 36 | 0 | cluster |
| E1 | 34 clusters (P-TAB 22, P-TS 12), 10 arms | 1,530 | 1,098 | 432 (405 integer-dtype P-TS, 27 P-TAB `sffd_fire_incidents`) | cluster |
| E1b (E1 amendment) | 9 clusters, 5 P-TS arms | 405 | 405 | 0 | cluster |
| E2 (structural protocols) | P-REL 17, P-SEQ 4, P-NEST 2 clusters | 296 | 268 | 16 failed, 12 timed out | cluster |
| E3 (E1 design on new clusters) | 15 clusters (P-TAB 14, P-TS 1), 10 arms | 675 | 675 | 0 | cluster |
| F1 (fusion, re-ranking only) | 34 clusters, 10 arms | 167 participation-arms | 167 | 0 | cluster |
| F1 applied unchanged to E3 | 15 clusters, 10 arms | 75 participation-arms | 75 | 0 | cluster |
| Operational analysis (replayed attempts) | E1, E1b, E2 | 2,231 attempts | 2,231 classified | 8 censored at 900 s in the replay (the committed E2 report has 12) | run (descriptive) |

## Evidence matrix against the thesis research questions

| RQ | Question (short) | What the evidence supports | What it does not support | Source |
|---|---|---|---|---|
| RQ1 | rule vs ML vs neural detectors, one pipeline | The rule-minus-ML contrast is not one number: it ranges from about +0.21 (scale x30) to about -0.07 (spike 4 SD) across E1 arms; across the 15 primary pilot clusters the merged difference is +0.044 (t 95% [-0.056, +0.145], permutation p 0.364). | any universal ranking; equivalence (an interval that includes zero is not equivalence); neural detectors are not part of the unit-level exploratory program | E1 and pilot results notes |
| RQ2 | which anomaly types per family, robustness to generator, magnitude and real tables | Mechanism and severity decide the sign: large multiplicative faults and large spikes favour value-reading rule detectors, small shifts and small spikes mildly favour ML; P-TS per-series scaling changes individual detectors by more than 0.1 on large clusters in both directions (S1). Constraint rules are ceilings for the structure the operator breaks (P-REL 0.63 gap, P-NEST type change). | natural-anomaly detection; structural protocols beyond 2 to 4 clusters per arm | E1, E1b, S1, E2 |
| RQ3 | operating point and time | At the registered 1 percent budget, "neither detects" is the largest share of injected units in most arms (0.36 to 0.83 P-TAB). Fusion at the same budget (F1) does not exceed a sensibly chosen member. Budget sensitivity at 2k raises fusion-minus-ML gains in 8 of 10 arms (descriptive). | chronological or prevalence-shift effects: not tested by the unit-level program; label-free threshold choice | E1, F1 |
| RQ4 | cost in time and memory | Typical runs are cheap (median 1.0 to 1.6 s per run on a MacBook Air M4 16 GB); P-NEST is the cost outlier (median 14.2 s, peak 6.8 GB) with all 8 replay timeouts in `knn` and `lof` (the original E2 run had 12); runtime tracks units scored (Spearman 0.92 for `zscore`). Fusion of one rule and one ML member costs about 2.6 to 3.5 s (estimated from member runs) and the nine-detector fusion 12.6 to 16.7 s. E3 (675 runs, none failed or timed out) has a median of 0.86 s and a median peak of 271 MB (`verification/evidence/operational-performance-e3-2026-12-05/`). | production-scale guarantees; any ranking by cost alone (Pareto sets are descriptive) | operational analysis, E3, F1 |

## Cross-study findings

1. Heterogeneity dominates the mean. Outlier clusters recur across arms (E1 note); a pooled mean hides sign changes between sources.
2. Fault mechanism is the strongest determinant of which family looks better; this is partly a property of the operators (a z-score or IQR rule
   reads exactly the magnitude a scale or level fault changes). Results describe operators, not detectors in the abstract.
3. Complementarity is large but is not recovered by plain rank fusion at an equal alert budget. F1: fusion removes most of the loss against
   the weaker member and gives up most of the gain of the stronger one; against the member chosen without the evaluated cluster's labels it is
   lower in all 10 arms (interval excludes zero in 7). Only two of 20 co-primary contrasts survive Holm correction. Learned or rule-guided
   combination was not tested and is not excluded.
4. Operational cost is small for classical detectors on tabular and time-series units and large only for neighbour methods on nested pooled paths.
5. Execution outcomes depend on the environment at the margin: the E2 replay completed four P-NEST runs that originally timed out; counts of
   completed runs are environment-dependent, group-level contrasts were unchanged.
6. E3 (15 new clusters, one curator) recurs partly. The per-arm sign of the rule-minus-ML contrast matches E1 in 4 of 5 P-TAB arms (the exception, shift 8 SD, has an E1 mean near zero);
   after Holm over the five arms of the registered new-study family (E3 only) only registered x10 and scale x30 are distinguishable from zero (the registered pooled E1 plus E3 P-TAB family adds shift 2 SD; a ten-arm family that also pools P-TS is an unregistered exploratory extension; see the reconciliation table in the E3 results note). Fusion again beats the ML member in those two arms (smaller gains than in F1) and stays below the
   leave-one-cluster-out member in all five; it does not recur that fusion matches the member average, since it is below it where one family dominates (`exploratory_e3_results_2026-12-05.md`).

## Figure

![Rule minus ML recall per P-TAB arm, E1 against E3](figures/e1_e3_rule_minus_ml_2026-12-05.svg)

Cluster means and 95 percent bootstrap intervals of the rule-minus-ML recall at the 1 percent budget, per P-TAB arm, for E1 (21 to 22 clusters) and E3 (14 clusters, one curator). Source: `verification/evidence/exploratory-e3-new-clusters-2026-12-05/analysis/extension_report_e3_2026-12-05.json`; script: `paper/make_e1_e3_figure.py <repo root> <output stem>`. Exploratory; intervals are unadjusted (Holm results are in the E3 results note).

## Threats to validity

Injected anomalies only; one operator family per arm and severity; per-arm analysis assumes a known mechanism; 34 clusters in E1 (several share a curator, so the effective number of independent
sources is smaller; the 15 primary pilot clusters span 13 curators); studies designed after earlier results (E1b, S1, F1 disclose which results influenced them); exposure retired the pilot, E1 and E2
clusters from confirmatory eligibility; exploratory p-values are unadjusted or Holm-adjusted within the family stated per study; the raw runs of E1,
E1b, E2, S1 and the pilot are reconstructed by replay, not the originals (the pilot replay reproduces every committed analysis quantity exactly; it cannot be checked
byte for byte against the lost files); the 15 E3 clusters share one curator, so their intervals understate between-source variation.

## Negative and inconclusive results retained

No arm shows fusion beating both members with an interval that excludes zero; P-SEQ and P-NEST contrasts cannot be inferred from 2 to 4 clusters; the
15-cluster primary pilot contrast is inconclusive; 12 P-NEST runs timed out under the pooled fit; 59 structural load failures remain excluded.

## Authorization boundary

Confirmatory execution is not authorized. The 31 unevaluated reserved clusters are untouched by scoring, but only 22 are unexposed and usable for confirmation (the 9 added by the E3 split rule are outcome-exposed, D-02); the 15 E3 clusters are exposed and retired
from confirmatory eligibility. No `pending_selection` group remains. The 14 Monash records and `openfda_drug_label` still need upstream terms or a governed view before any use.
No confirmatory claim is made anywhere in this program.

## Review findings and their resolution (model-assisted engineering review, 2026-12-05; fixed 2026-12-06)

The four confirmed defects were fixed test-first: `research/operational_performance.py` now includes timeouts (at the 900 s limit, sized from completed siblings) in the size and scaling lower-bound sections and in the cost front, keeps `missing_artifact` apart from detector failures and in the failure-reason table, and reports a cell made only of failed runs as counts without a distribution; `research/corpus_disposition.py` now treats a reserved cluster as confirmatory capacity only when no group of the cluster is evaluated, ledger-exposed or audit-exposed and the audit describes every group, and otherwise returns `reserved_outcome_exposed` or `reserved_exposure_unknown`. The committed disposition counts are unchanged. One result changed: the P-NEST cost front is `rule_baseline`, not `knn` (4 of 8 `knn` runs time out, so its median runtime is a lower bound of about 470 s, not 9.7 s). The pooled-arm Holm family of E3 was computed on 2026-12-06.
