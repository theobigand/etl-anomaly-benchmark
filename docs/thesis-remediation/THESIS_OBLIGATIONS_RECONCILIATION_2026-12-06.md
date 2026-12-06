# Thesis 02 to 07 obligations: reconciliation of the unchecked tasks (2026-12-06)

Evidence class: repository audit of the canonical checklists against the implementation, tests, protocols and archived results in
this repository. Model-assisted classification; it is not an independent review and it is not scientific attestation. No experiment
was run, no confirmatory data were read, no requirement was weakened and the confirmatory lock stays active.

An unchecked box is not an unfinished task, and an existing file is not a fulfilled criterion. Each unchecked task of the volumes
04 to 13 received one disposition and the evidence behind it. A box is ticked only for **Completed with existing evidence**;
every other task stays unticked and carries its disposition inline in both the canonical volume and the tracking issue.

## Dispositions

| Code | Meaning | Tasks |
|---|---|---:|
| DONE | Completed with existing evidence | 67 |
| SUP | Superseded by a documented decision | 4 |
| LIM | Scientifically justified limitation or future work | 94 |
| LOCK | Blocked by the confirmatory lock or by missing authorization | 4 |
| OWN | Requires an owner decision | 13 |
| NA | Not applicable (condition not met) | 7 |
| OPT | Optional extension outside the mandatory scope | 13 |
| REV | Requires owner review of the private manuscript | 28 |
| | Total unchecked tasks audited | 230 |

`T381` to `T387` appear in volumes 12 and 13; they are counted once, under volume 13. No task needed new implementation: every gap
is either an experiment that was never run (a new experiment, not authorized in this phase), a decision that belongs to the owner,
or work blocked by the freeze and the confirmatory lock.

By volume:

| Volume | DONE | SUP | LIM | LOCK | OWN | NA | OPT | REV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 04-statistical-validity | 9 | 1 | 3 | 0 | 0 | 4 | 0 | 0 |
| 05-thresholds | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 06-fair-comparisons | 6 | 0 | 19 | 0 | 0 | 0 | 0 | 0 |
| 07-fault-injection | 15 | 0 | 20 | 0 | 0 | 0 | 0 | 0 |
| 08-hybrids-and-ablations | 4 | 0 | 25 | 0 | 0 | 0 | 1 | 0 |
| 09-temporal-and-cost | 20 | 0 | 17 | 0 | 0 | 2 | 0 | 0 |
| 10-imrad-synthesis | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 28 |
| 11-reproducibility-and-publication | 11 | 0 | 2 | 1 | 4 | 0 | 0 | 0 |
| 12-extensions-and-gates | 1 | 0 | 6 | 1 | 1 | 0 | 12 | 0 |
| 13-pipeline-level-study | 0 | 0 | 2 | 2 | 8 | 1 | 0 | 0 |

## Issue acceptance criteria

Every tracking issue of Thesis 02 to 07 carries the same five criteria. They stay unchecked while any task of the issue is unticked
without a closed disposition; this pass does not close or weaken any of them.

| Issue | Open tasks before | Ticked now | Limitation or future work | Owner decision, lock or review | Not applicable, optional or superseded |
|---|---:|---:|---:|---:|---:|
| #93 | 17 | 9 | 3 | 0 | 5 |
| #94 | 1 | 0 | 0 | 0 | 1 |
| #95 | 25 | 6 | 19 | 0 | 0 |
| #96 | 35 | 15 | 20 | 0 | 0 |
| #97 | 30 | 4 | 25 | 0 | 1 |
| #98 | 39 | 20 | 17 | 0 | 2 |
| #99 | 31 | 1 | 0 | 28 | 2 |
| #100 | 18 | 11 | 2 | 5 | 0 |
| #102 | 10 | 0 | 0 | 0 | 10 |
| #103 | 11 | 1 | 6 | 2 | 2 |
| #131 | 13 | 0 | 2 | 10 | 1 |

Issues without task boxes (#80 to #84) keep their own definitions of done: #83 is largely covered by
`verification/evidence/validity/summary.md` (ten seeds, label rules, Holm-corrected tests, 80 source groups) but its paper-claims
clause belongs to the private manuscript; #80 (tuning), #81 (isolated real-dataset timings) and #82 (replay at the registering
commit) need new runs; #84 needs a second machine, which needs the owner's authorization to transfer the repository.

Platform issues #140, #266 and #269 keep only criteria that depend on the lock: a confirmatory result needs 416 independent clusters
and 22 are usable and unexposed (`verification/d15_feasibility_review_2026-12-06.md`); the exploratory program covers 96 of 235 groups
and every other group has an explicit disposition (`verification/corpus_disposition_audit_2026-12-06.md`).

## Task identifiers beyond T415 (recommendation for #200, not applied)

`research/roadmap_tasks.py` requires `T001` to `T415` and then contiguous identifiers (`T416` to `T437` exist today). The next free
thesis requirement is therefore `T438`, and any gap above `T415` is a validation error. Lines that do not start with `T` are ignored.

| Option | Rule | Consequence |
|---|---|---|
| A (recommended) | Thesis requirements continue as `T438`, `T439`, and so on, added only by an owner-approved amendment. Maintenance work uses a separate series `M001`, `M002`, in `docs/maintenance/`, never in the thesis volumes. | No renumbering, no collision, the validator keeps working, and a reader can tell a requirement from upkeep by the first letter. |
| B | All new work continues in the `T` series, with a label (`scope:thesis` or `scope:maintenance`) to distinguish it. | One series, but a maintenance task would enter the contiguous thesis count and the 'every requirement is closed' reading. |
| C | A year-based series (`M2027-001`). | Sorts by time, but is longer and gives no benefit at this scale. |

Choosing A needs no code change. Adopting any option is an owner decision; this document records it as a recommendation only.

## Addendum (2026-12-06, after exploratory study E4): no new thesis requirement proposed

Exploratory study E4 (issue #285) raised exploratory coverage from 96 to 185 of 235 groups. The sentence above that gives 96 describes
the state before E4 and is kept as written. E4 answers no existing T-task differently and adds no obligation the thesis must meet: it
is an exploratory extension tracked by #285, `verification/studies/exploratory_e4_small_sources_2026-12-06.md` and its execution
erratum. Recommendation: do not add `T438` for E4. If the owner adopts option A, the next thesis requirement, if one ever arises, is
`T438`; E4-related maintenance (manifest, mutation records, Explorer) belongs to the `M` series. Not applied: this is an owner decision.

## Per-task dispositions


### 04-statistical-validity

| Task | Disposition | Evidence or reason |
|---|---|---|
| T128 Report effect sizes for primary comparisons. | DONE | median paired differences with source-clustered intervals: `verification/evidence/validity/summary.md`; `research/paired_inference.py` |
| T131 Define a region of practical equivalence if equivalence is claimed. | NA | no equivalence claim is made; `verification/validity_study.md` V3 states that failure to reject is not read as equivalence |
| T133 Optionally estimate posterior superiority and practical-equivalence probabili... | NA | optional; no Bayesian analysis was performed |
| T134 Do not attribute Bayesian probabilities to Wilcoxon signed-rank tests. | NA | no Bayesian probability is reported, so none can be attributed to a Wilcoxon test |
| T135 Check baycomp assumptions against source dependence and repeated seeds. | NA | baycomp is not used |
| T137 Define primary comparisons before inspecting new outcomes. | DONE | primary comparisons fixed before the runs: `verification/pilot_protocol_v1.md`, `verification/d15_application_2026-12-04.md`, dated protocols |
| T139 Add source_id to result records. | DONE | `source_id` is carried by `research/source_clustered.py` and the coverage records (`research/coverage_matrix.py`) |
| T149 Revise Table III and statistical conclusions from corrected analyses. | SUP | the original Table III was replaced when the manuscript was redesigned around the registered program; corrected analysis: `verification/evidence/validity/summary.md` |
| T150 Add precision, recall, and F1 where operationally relevant. | DONE | median precision, recall, F1 and false-positive rate per budget: `research/alert_budget_summary.py`, `docs/thesis-remediation/ALERT_BUDGETS_2026-11-11.md` |
| T151 Add false-positive rate. | DONE | median precision, recall, F1 and false-positive rate per budget: `research/alert_budget_summary.py`, `docs/thesis-remediation/ALERT_BUDGETS_2026-11-11.md` |
| T152 Add false alerts per 1,000 rows. | LIM | false-positive rate and realized alert rate are reported; a per-1,000-row presentation is a unit conversion that no table currently carries |
| T153 Add precision at a fixed alert budget. | DONE | budgets 0.5 %, 1 %, 2 %, 5 %, 10 %: `docs/thesis-remediation/ALERT_BUDGETS_2026-11-11.md` |
| T154 Measure recall across several alert budgets. | DONE | budgets 0.5 %, 1 %, 2 %, 5 %, 10 %: `docs/thesis-remediation/ALERT_BUDGETS_2026-11-11.md` |
| T155 Compare methods under equivalent operating constraints when possible. | DONE | `docs/thesis-remediation/MATCHED_ALERT_T167_2026-11-11.md` (`research/matched_alert.py`) |
| T156 Define duplicate detection at row, pair, or group level. | LIM | the deduplication rule is defined and measured at row level (`verification/typed_injection_results.md`, 3.5 % false alarms on originals); pair and group level removal accounting was not built |
| T157 Measure incorrect row removals during deduplication. | LIM | the deduplication rule is defined and measured at row level (`verification/typed_injection_results.md`, 3.5 % false alarms on originals); pair and group level removal accounting was not built |
| T158 Keep row-level metrics distinct from batch/window-level drift metrics. | DONE | row, window and batch estimands are separate and never pooled: `docs/thesis-remediation/DESIGN_DECISION_2026-11-21.md`, principle 2 |

### 05-thresholds

| Task | Disposition | Evidence or reason |
|---|---|---|
| T172 Promote oracle and label-free results into the main tables. | SUP | `docs/thesis-remediation/EVIDENCE_CLAIM_AUDIT_2026-11-11.md` kept the task open on pool evidence; the registered design carries both threshold regimes (F3) and the audited pool numbers stay descriptive |

### 06-fair-comparisons

| Task | Disposition | Evidence or reason |
|---|---|---|
| T174 Retain GE-Generic with the current limited rule suite. | DONE | the generic Great Expectations suite is unchanged in the registry: `verification/full_registry_results.md` |
| T175 Add GE-Domain-Oracle with explicit domain constraints. | LIM | an oracle suite written from explicit domain knowledge was not built; the nearest baseline learns its constraints from training data (`verification/schema_rules.md`), which is not an oracle |
| T176 Retain ML-Numeric-Only with the original preprocessing. | DONE | numeric-only pool preprocessing is retained unchanged in the archived pool runs (`verification/labelled_pool.md`) |
| T177 Add ML-Encoded with categorical features and format indicators. | LIM | the mixed-schema carrier encodes categories (`verification/typed_mixed.md`, one-hot up to 20 levels, frequency encoding beyond) but has no format indicators (T195) |
| T178 Use identical datasets, partitions, and injections across the four conditions. | LIM | the four-condition design was not executed as specified (it depends on T175); no archived run; a new run would be a new experiment, which this phase does not authorize |
| T179 Compare all six fault types separately. | LIM | the four-condition design was not executed as specified (it depends on T175); no archived run; a new run would be a new experiment, which this phase does not authorize |
| T180 Measure false positives and costs for all four conditions. | LIM | the four-condition design was not executed as specified (it depends on T175); no archived run; a new run would be a new experiment, which this phase does not authorize |
| T181 Document the domain knowledge available to each condition. | LIM | the four-condition design was not executed as specified (it depends on T175); no archived run; a new run would be a new experiment, which this phase does not authorize |
| T182 Do not claim equal information when domain-informed rules have additional kno... | DONE | information access is stated per detector (`verification/schema_rules.md`, `verification/typed_mixed.md`); invalid-format detection is measured per detector, not assumed (`verification/evidence/multi_schema/multi_schema_results.md`) |
| T183 Do not assume perfect invalid-format detection before measuring it. | DONE | information access is stated per detector (`verification/schema_rules.md`, `verification/typed_mixed.md`); invalid-format detection is measured per detector, not assumed (`verification/evidence/multi_schema/multi_schema_results.md`) |
| T184 Add format validation for emails and identifiers. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T185 Add allowed-value domains. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T186 Add fixed business-range constraints. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T187 Add uniqueness constraints. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T188 Add cross-column consistency constraints. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T189 Add schema and type constraints. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T190 Add key constraints where data permits. | LIM | learned counterparts exist for allowed values, ranges, signs and combinations (`verification/schema_rules.md`); explicit format, uniqueness, business-range and key constraints were not built; keys are covered only in the batch study (`research/relational_faults.py`) |
| T191 Document the human cost of defining and maintaining rules. | LIM | rule-maintenance cost is a Thesis 08 topic (T390); no measurement exists |
| T192 Test categorical encodings appropriate for the models. | DONE | encoding and unseen-level handling: `verification/typed_mixed.md`; tests `the_encoder_one_hot_encodes_up_to_twenty_levels_and_frequency_encodes_beyond`, `levels_seen_in_a_single_training_row_count_as_unseen` |
| T193 Handle unseen test-time categories. | DONE | encoding and unseen-level handling: `verification/typed_mixed.md`; tests `the_encoder_one_hot_encodes_up_to_twenty_levels_and_frequency_encodes_beyond`, `levels_seen_in_a_single_training_row_count_as_unseen` |
| T194 Test missingness indicators. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T195 Test format-validity indicators. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T196 Preserve textual error signals rather than discarding them. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T197 Measure dimensionality effects after encoding. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T198 Isolate preprocessing gains from detector gains. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |

### 07-fault-injection

| Task | Disposition | Evidence or reason |
|---|---|---|
| T199 Reproduce the Z-score recall collapse on UCI tables. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T200 Test whether sentinel values and scaling errors in training caused the collapse. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T201 Compare the original standard Z-score. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T202 Compare Z-score after invalid-value filtering. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T203 Compare robust median/MAD scoring. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T204 Optionally compare winsorized statistics. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T205 Apply coherent training conditions to other affected detectors. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T206 Test several levels of training contamination. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T207 Measure both recall and false positives after filtering. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T208 Do not use test anomaly labels to select preprocessing filters. | LIM | the Z-score collapse was not reproduced and no robust-scoring comparison is archived; the train-only replay (`docs/thesis-remediation/POOL_TRAIN_ONLY_REPLAY_2026-11-18.md`) addresses preparation leakage, not this question; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T209 Generate anomalies that violate dependencies between features. | DONE | joint-violation injection takes the opposite tail quantiles of the most correlated pair, inside the marginal range; tests `a_multivariate_outlier_takes_the_opposite_tail_quantiles_of_the_most_correlated_pair`, `multivariate_outliers_reuse_clean_marginal_quantiles` |
| T210 Avoid making all joint anomalies obvious univariate extremes. | DONE | joint-violation injection takes the opposite tail quantiles of the most correlated pair, inside the marginal range; tests `a_multivariate_outlier_takes_the_opposite_tail_quantiles_of_the_most_correlated_pair`, `multivariate_outliers_reuse_clean_marginal_quantiles` |
| T211 Verify marginal distributions before and after injection. | DONE | joint-violation injection takes the opposite tail quantiles of the most correlated pair, inside the marginal range; tests `a_multivariate_outlier_takes_the_opposite_tail_quantiles_of_the_most_correlated_pair`, `multivariate_outliers_reuse_clean_marginal_quantiles` |
| T212 Test a central-marginal-range construction, such as 10th–90th percentiles, wh... | LIM | the construction uses the 3 % and 97 % quantiles, not 10 % to 90 %; construction is unit tested, but no runtime check of the joint relationship exists |
| T213 Do not assume central-range constraints alone guarantee pure joint anomalies. | LIM | the construction uses the 3 % and 97 % quantiles, not 10 % to 90 %; construction is unit tested, but no runtime check of the joint relationship exists |
| T214 Add automated checks for violations of the joint relationship. | LIM | the construction uses the 3 % and 97 % quantiles, not 10 % to 90 %; construction is unit tested, but no runtime check of the joint relationship exists |
| T215 Measure univariate detector performance on the corrected injections. | DONE | univariate detectors on the corrected injections: `verification/typed_injection_results.md` (H2), `verification/evidence/multi_schema/multi_schema_results.md` |
| T216 Compare original and revised injections. | DONE | `verification/injection_rule_v2_verification.md` compares original and amended injection as separate strata |
| T217 Preserve the historical baseline results. | DONE | historical archives are unchanged; replays are kept separate (`verification/evidence/pool_train_only_replay`) |
| T218 Inject decimal-parsing failures. | LIM | invalid codes, cross-column swaps and distribution shifts are injected (`verification/typed_mixed.md`); decimal-parsing, data-type, malformed-text, out-of-domain business and unit faults at row level were not built |
| T219 Inject data-type violations. | LIM | invalid codes, cross-column swaps and distribution shifts are injected (`verification/typed_mixed.md`); decimal-parsing, data-type, malformed-text, out-of-domain business and unit faults at row level were not built |
| T220 Inject malformed text fields. | LIM | invalid codes, cross-column swaps and distribution shifts are injected (`verification/typed_mixed.md`); decimal-parsing, data-type, malformed-text, out-of-domain business and unit faults at row level were not built |
| T221 Inject unseen categorical values. | DONE | `invalid_code` injects values outside the training domain: `verification/typed_mixed.md` |
| T222 Inject out-of-domain business values. | LIM | invalid codes, cross-column swaps and distribution shifts are injected (`verification/typed_mixed.md`); decimal-parsing, data-type, malformed-text, out-of-domain business and unit faults at row level were not built |
| T223 Inject cross-column inconsistencies. | DONE | `cross_column_swap`: `verification/typed_mixed.md` |
| T224 Inject unit-conversion errors. | DONE | `unit_change` batch mechanism: `verification/pipeline_batch_faults.md`, `research/pipeline_batch.py` |
| T225 Inject approximate or fuzzy duplicates. | LIM | fuzzy duplicates were not built; only exact copies are injected |
| T226 Inject primary-key and foreign-key violations. | DONE | referential-integrity operator: `research/relational_faults.py`, key counts recomputed on 32 relational views (`verification/experimental_readiness.md`, T425) |
| T227 Inject invalid dates and timezone conversions. | LIM | invalid dates and timezone conversions were not built as faults |
| T228 Inject batch-level spikes in missingness. | DONE | `null_spike`, `partial_load`, `duplicate_load`, `stale_batch`: `verification/pipeline_batch_faults.md`, `research/pipeline_batch.py` |
| T229 Inject missing or duplicated batches. | DONE | `null_spike`, `partial_load`, `duplicate_load`, `stale_batch`: `verification/pipeline_batch_faults.md`, `research/pipeline_batch.py` |
| T230 Evaluate multiple fault severities. | DONE | severity and prevalence are parameters of the generators (`research/injection_mixed.py`; test `the_rate_scales_the_group_size_in_the_injection`) |
| T231 Evaluate multiple injection prevalences. | DONE | severity and prevalence are parameters of the generators (`research/injection_mixed.py`; test `the_rate_scales_the_group_size_in_the_injection`) |
| T232 Automatically validate the injected ground truth. | LIM | group sizes and clean remainders are unit tested; the archived runs carry no separate automatic ground-truth validation report |
| T233 Report simple synthetic faults separately from realistic ETL incident scenarios. | DONE | controlled faults and real incidents are separate evidence tiers: `docs/thesis-remediation/DESIGN_DECISION_2026-11-21.md` (claim ladder) |

### 08-hybrids-and-ablations

| Task | Disposition | Evidence or reason |
|---|---|---|
| T234 Build a format-rule → cleaning → statistical-detector pipeline. | LIM | no sequential or parallel hybrid was built or run; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T235 Build a domain-rule → ML-detector pipeline. | LIM | no sequential or parallel hybrid was built or run; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T236 Test combinations with ECOD, HBOS, or Isolation Forest. | LIM | no sequential or parallel hybrid was built or run; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T237 Optionally test DIF or an autoencoder in a hybrid. | OPT | optional hybrid with DIF or an autoencoder |
| T238 Compare sequential and parallel hybrid architectures. | LIM | no sequential or parallel hybrid was built or run; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T239 Test alternative alert-combination policies. | LIM | plain rank fusion at an equal alert budget was tested and gave a negative result (`research/fusion_analysis.py`, `verification/evidence/exploratory-fusion-f1-2026-12-05`); other combination policies were not |
| T240 Measure incremental recall from the second stage. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T241 Measure additional false positives. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T242 Measure total operational cost. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T243 Compare each hybrid against all its individual components. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T244 Check gains across multiple datasets. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T245 Report quality-versus-cost trade-offs. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T246 Revise hybrid architecture recommendations only after testing. | DONE | no hybrid recommendation is made without a test; the only tested combination is reported as negative |
| T247 Compare original and adapted ECOD. | LIM | `docs/thesis-remediation/INDUCTIVE_DETECTORS_2026-11-03.md` characterizes the adapters without a performance experiment; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T248 Compare original and adapted COPOD. | LIM | `docs/thesis-remediation/INDUCTIVE_DETECTORS_2026-11-03.md` characterizes the adapters without a performance experiment; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T249 Compare original and adapted DIF. | LIM | `docs/thesis-remediation/INDUCTIVE_DETECTORS_2026-11-03.md` characterizes the adapters without a performance experiment; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T250 Compare original and adapted VAE. | LIM | `docs/thesis-remediation/INDUCTIVE_DETECTORS_2026-11-03.md` characterizes the adapters without a performance experiment; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T251 Test batch-composition invariance by adding/removing other test rows. | DONE | test `a_rows_score_does_not_depend_on_the_rest_of_the_evaluated_batch` and `docs/thesis-remediation/INDUCTIVE_DETECTORS_2026-11-03.md` |
| T252 Measure score and ranking differences. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T253 Measure detection-performance differences. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T254 Measure time and memory differences. | LIM | no archived run; a new run would be a new experiment, which this phase does not authorize |
| T256 Add an ablation table to the appendix. | LIM | depends on T247 to T254 and on the tuning study |
| T257 Retain out-of-the-box experiments as the main baseline. | DONE | out-of-the-box detectors remain the baseline in every archived study |
| T258 Run a representative equal-budget tuning study. | LIM | issue #80 (equal-budget tuning study) is not executed; it needs a dated protocol and new runs |
| T259 Select hyperparameters on validation data only. | LIM | issue #80 (equal-budget tuning study) is not executed; it needs a dated protocol and new runs |
| T260 Never select configurations using test labels. | LIM | issue #80 (equal-budget tuning study) is not executed; it needs a dated protocol and new runs |
| T261 Set comparable tuning budgets across families. | LIM | issue #80 (equal-budget tuning study) is not executed; it needs a dated protocol and new runs |
| T262 Measure tuning gains and their computational cost. | LIM | issue #80 (equal-budget tuning study) is not executed; it needs a dated protocol and new runs |
| T263 Reassess neural-model conclusions after tuning. | LIM | issue #80 (equal-budget tuning study) is not executed; it needs a dated protocol and new runs |
| T264 Mark non-preregistered follow-up experiments as exploratory. | DONE | post-registration studies carry the label exploratory in their protocols and reports |

### 09-temporal-and-cost

| Task | Disposition | Evidence or reason |
|---|---|---|
| T265 Clarify the exact temporal dataset inventory. | DONE | `verification/natural_temporal.md`, `verification/temporal.md`, `verification/temporal_pilot.md`, `docs/thesis-remediation/TEMPORAL_BOUNDARY_2026-11-15.md` |
| T266 Verify that timestamps support a valid chronological ordering. | DONE | `verification/natural_temporal.md`, `verification/temporal.md`, `verification/temporal_pilot.md`, `docs/thesis-remediation/TEMPORAL_BOUNDARY_2026-11-15.md` |
| T267 Document chronological train/validation/test splits. | DONE | `verification/natural_temporal.md`, `verification/temporal.md`, `verification/temporal_pilot.md`, `docs/thesis-remediation/TEMPORAL_BOUNDARY_2026-11-15.md` |
| T268 Distinguish covariate shift, concept drift, prevalence shift, and threshold d... | DONE | `docs/thesis-remediation/SCORE_SHIFT_T170_T171_2026-11-11.md`, `docs/thesis-remediation/PREVALENCE_SHIFT_T169_2026-11-11.md` |
| T269 Do not mistake prevalence-driven AP changes for model improvements. | DONE | `docs/thesis-remediation/SCORE_SHIFT_T170_T171_2026-11-11.md`, `docs/thesis-remediation/PREVALENCE_SHIFT_T169_2026-11-11.md` |
| T270 Analyze Bank Marketing explicitly. | DONE | `verification/temporal_decision.md`, `verification/temporal_pilot_results.md` |
| T271 Analyze Credit Card Fraud, including zero fraud alerts despite high ROC-AUC. | DONE | `verification/temporal_decision.md`, `verification/temporal_pilot_results.md` |
| T272 Evaluate fixed and recalibrated thresholds. | DONE | `verification/temporal_decision.md`, `verification/temporal_pilot_results.md` |
| T273 Test label-free recalibration under temporal shift. | LIM | label-free recalibration, window-level monitors, detection delay and window-size sweeps are not archived as a study; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T274 Evaluate drift monitors at the window level. | LIM | label-free recalibration, window-level monitors, detection delay and window-size sweeps are not archived as a study; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T275 Measure detection delay and temporal false alerts. | LIM | label-free recalibration, window-level monitors, detection delay and window-size sweeps are not archived as a study; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T276 Test several window sizes. | LIM | label-free recalibration, window-level monitors, detection delay and window-size sweeps are not archived as a study; no archived run; a new run would be a new experiment, which this phase does not authorize |
| T277 Preserve the negative per-row drift result. | DONE | the negative per-row drift result is reported (`verification/typed_injection_results.md`, H3) and per-row and distribution-change detectors are kept as separate estimands (`DESIGN_DECISION_2026-11-21.md`) |
| T278 Do not compare per-row and distribution-change detectors as the same task. | DONE | the negative per-row drift result is reported (`verification/typed_injection_results.md`, H3) and per-row and distribution-change detectors are kept as separate estimands (`DESIGN_DECISION_2026-11-21.md`) |
| T279 Reassess the LSTM pilot on Credit Card Fraud. | LIM | the LSTM pilot is archived with its scope (`verification/lstm_pilot_results.md`); a rerun on valid entity sequences needs a suitable dataset and is future work |
| T280 Do not treat transactions from unrelated customers as entity sequences withou... | LIM | the LSTM pilot is archived with its scope (`verification/lstm_pilot_results.md`); a rerun on valid entity sequences needs a suitable dataset and is future work |
| T281 Rerun LSTM on valid sequences if a suitable dataset is available. | LIM | the LSTM pilot is archived with its scope (`verification/lstm_pilot_results.md`); a rerun on valid entity sequences needs a suitable dataset and is future work |
| T282 Otherwise classify the pilot as inconclusive. | LIM | the LSTM pilot is archived with its scope (`verification/lstm_pilot_results.md`); a rerun on valid entity sequences needs a suitable dataset and is future work |
| T283 Optionally extend the corpus to industrial streams or sensor series. | NA | optional corpus extension; no new acquisition is authorized |
| T284 If no extension is possible, bound RQ3 to an exploratory four-dataset study. | NA | the extension was made through the natural-label series (`verification/natural_temporal.md`) |
| T285 Measure fit time separately from scoring time. | DONE | `verification/cost_study_results.md`: read, transform, detect and write stages measured separately |
| T286 Measure preprocessing time. | DONE | `verification/cost_study_results.md`: read, transform, detect and write stages measured separately |
| T287 Measure Great Expectations rule-execution time. | LIM | rule-execution time of Great Expectations is not reported as its own stage |
| T288 Measure throughput in rows per second. | DONE | detection latency by size, `verification/cost_study_results.md` |
| T289 Measure per-batch latency. | DONE | detection latency by size, `verification/cost_study_results.md` |
| T290 Measure peak resident memory. | DONE | peak resident memory (`ru_maxrss`, stated as a floor): `verification/cost_study_results.md` |
| T291 Measure full ETL pipeline cost. | DONE | ETL pipeline versus detection step on Credit Card: `verification/cost_study_results.md` |
| T292 Separate amortized periodic training from recurring inference. | LIM | amortized periodic training is not separated from recurring inference in a report |
| T293 Use stable, controlled measurement conditions. | DONE | hardware and conditions recorded: `verification/cost_study_results.md` |
| T294 Document exact machine hardware. | DONE | hardware and conditions recorded: `verification/cost_study_results.md` |
| T295 Repeat cost measurements with the quality-study training cap. | LIM | issue #80 owns the training-cap ablation; uncapped scaling is kept separate in `verification/scaling.md` |
| T296 Keep uncapped scaling experiments separate. | LIM | issue #80 owns the training-cap ablation; uncapped scaling is kept separate in `verification/scaling.md` |
| T297 Vary dataset row count. | DONE | row counts 1,000 to 300,000: `verification/cost_study_results.md` |
| T298 Vary feature dimensionality. | LIM | feature dimensionality and batch size were not varied in an archived cost study |
| T299 Vary batch size. | LIM | feature dimensionality and batch size were not varied in an archived cost study |
| T300 Report timeouts and out-of-memory failures. | DONE | a method that exceeds 300 s is declared timed out and stopped (`verification/cost_study_results.md`); timeouts are right-censored in `research/operational_performance.py` |
| T301 Distinguish the MLP autoencoder from heavier neural architectures. | LIM | the cost study measures an MLP autoencoder only (`verification/cost_study_results.md`); the limit on generalizing to deep learning is stated there, heavier architectures are not measured |
| T302 Do not generalize a few models' cost to all deep learning. | LIM | the cost study measures an MLP autoencoder only (`verification/cost_study_results.md`); the limit on generalizing to deep learning is stated there, heavier architectures are not measured |
| T303 Provide a quality-versus-cost comparison. | LIM | cost and quality are reported in separate studies; a joint quality-versus-cost table exists for the exploratory program (`research/operational_performance.py`) but not for the pool |

### 10-imrad-synthesis

| Task | Disposition | Evidence or reason |
|---|---|---|
| T304 Organize results by RQ1 through RQ4. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T305 Keep the 100 outlier problems separate from 58 ETL-fault injection tables. | SUP | the 100-problem and 58-table split of the original manuscript was replaced by the 235-group corpus and the registered study design |
| T306 Present both threshold regimes. | SUP | both threshold regimes are part of the registered hypothesis F3 |
| T307 Report corrected paired statistical comparisons. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T308 Show dispersion across datasets. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T309 Report negative outcomes and non-convergence. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T310 Separate original findings from additional studies. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T311 State exact sample sizes for each analysis. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T312 Avoid directly comparing metrics from different evaluation populations. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T313 Remove unsupported equivalence claims. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T314 Limit neural-model conclusions to tested conditions. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T315 Explain the role of numeric-only preprocessing in type-specific findings. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T316 Discuss the limitations of the generic Great Expectations suite. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T317 Discuss training-data contamination. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T318 Discuss dependence between datasets. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T319 Discuss limitations of synthetic injections. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T320 Distinguish outlier detection from ETL fault detection. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T321 Discuss false-alert costs. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T322 Discuss temporal validation limitations. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T323 Discuss CPU-only and untuned-model limitations. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T324 Separate observations, interpretation, and recommendations. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T325 Do not claim hybrid pipelines are validated until tested. | DONE | no hybrid claim exists: the only tested combination is negative (T239) |
| T326 Answer RQ1 explicitly. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T327 Answer RQ2 explicitly. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T328 Answer RQ3 explicitly. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T329 Answer RQ4 explicitly. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T330 State external-validity limits. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T331 State remaining statistical limits. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T332 Preserve important negative findings. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T333 Bound operational ETL recommendations to demonstrated evidence. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |
| T335 Distinguish demonstrated findings from future work. | REV | addressed, if at all, only in the private manuscript; not individually audited in this pass |

### 11-reproducibility-and-publication

| Task | Disposition | Evidence or reason |
|---|---|---|
| T337 Create an immutable release corresponding to the final paper. | OWN | release and DOI collide with the standing rule that deliverables stay private and unpublished; publication needs a separate owner request |
| T338 Assign a permanent DOI if an archival deposit is possible. | OWN | release and DOI collide with the standing rule that deliverables stay private and unpublished; publication needs a separate owner request |
| T339 Verify the commit matching the certified results. | OWN | the certified commit moved with the mutation policy migration; the owner decides which commit a final release names |
| T342 Document processor, memory, operating system, and architecture for each envir... | LIM | macOS arm64 hardware is recorded (`verification/cost_study_results.md`, `verification/reproducibility.md`); the Linux environment is recorded by lock files, not by hardware |
| T343 Verify the Credit Card Fraud dataset SHA-256 hash. | DONE | dataset SHA-256 in `verification/evidence/manifest.json`, checked by `tests/test_reproduce.py` |
| T344 Compare against a newly obtained authorized copy if possible. | LOCK | needs a newly obtained copy; no new acquisition is authorized |
| T346 Publish a dataset manifest. | DONE | `verification/evidence/manifest.json`, `verification/evidence/pool_partitions`, `run_*.json` configurations and seeds |
| T347 Publish experimental configurations. | DONE | `verification/evidence/manifest.json`, `verification/evidence/pool_partitions`, `run_*.json` configurations and seeds |
| T348 Publish random seeds and partitions. | DONE | `verification/evidence/manifest.json`, `verification/evidence/pool_partitions`, `run_*.json` configurations and seeds |
| T349 Publish raw scores or sufficient intermediates for statistical reproduction. | LIM | raw scores of the historical runs were not archived (`ALERT_BUDGETS_2026-11-11.md`); newer runs keep scores in the private artifact store |
| T350 Bind each result to code, configuration, and environment. | DONE | `verification/evidence/lineage.json`, `tests/test_artifact_lineage.py`, `tests/test_lineage_contracts.py` |
| T352 Add injection-generator validation tests. | DONE | `research/tests/test_injection_contracts.py`, `research/tests/test_injection_golden.py`, `research/tests/test_injection_mixed_contracts.py`, `tests/test_detector_contracts.py`, `tests/test_metric_contract.py`, `tests/test_synthetic_contracts.py` (all pass on 2026-12-06) |
| T353 Add inductive-scoring tests. | DONE | `research/tests/test_injection_contracts.py`, `research/tests/test_injection_golden.py`, `research/tests/test_injection_mixed_contracts.py`, `tests/test_detector_contracts.py`, `tests/test_metric_contract.py`, `tests/test_synthetic_contracts.py` (all pass on 2026-12-06) |
| T354 Add metric-consistency tests. | DONE | `research/tests/test_injection_contracts.py`, `research/tests/test_injection_golden.py`, `research/tests/test_injection_mixed_contracts.py`, `tests/test_detector_contracts.py`, `tests/test_metric_contract.py`, `tests/test_synthetic_contracts.py` (all pass on 2026-12-06) |
| T355 Add determinism tests where feasible. | DONE | `research/tests/test_injection_contracts.py`, `research/tests/test_injection_golden.py`, `research/tests/test_injection_mixed_contracts.py`, `tests/test_detector_contracts.py`, `tests/test_metric_contract.py`, `tests/test_synthetic_contracts.py` (all pass on 2026-12-06) |
| T356 Test no-positive datasets, constant columns, missingness, unseen categories, ... | DONE | `research/tests/test_injection_contracts.py`, `research/tests/test_injection_golden.py`, `research/tests/test_injection_mixed_contracts.py`, `tests/test_detector_contracts.py`, `tests/test_metric_contract.py`, `tests/test_synthetic_contracts.py` (all pass on 2026-12-06) |
| T365 Produce a new release consistent with the final PDF. | OWN | a new release needs the owner's publication decision |
| T366 Provide a reduced-cost reproduction path for readers. | DONE | reduced-cost levels of the reproduction command: `verification/reproducibility.md` |

### 12-extensions-and-gates

| Task | Disposition | Evidence or reason |
|---|---|---|
| T388 Study model aging. | OPT | Thesis 08 optional extension (P2) |
| T389 Compare retraining policies. | OPT | Thesis 08 optional extension (P2) |
| T390 Study the maintenance burden of domain rules. | OPT | Thesis 08 optional extension (P2) |
| T391 Measure human investigation time per alert. | OPT | Thesis 08 optional extension (P2) |
| T392 Evaluate anomaly explanations. | OPT | Thesis 08 optional extension (P2) |
| T393 Study quality, cost, memory, and interpretability trade-offs. | OPT | Thesis 08 optional extension (P2) |
| T394 Test stability by dataset size and dimensionality. | OPT | Thesis 08 optional extension (P2) |
| T395 Test high-cardinality categorical variables. | OPT | Thesis 08 optional extension (P2) |
| T396 Propose a complete hybrid ETL monitoring architecture. | OPT | Thesis 08 optional extension (P2) |
| T397 Validate the architecture across several scenarios. | OPT | Thesis 08 optional extension (P2) |
| T402 Audit skipped detectors, failed runs, and denominator changes in all result s... | LIM | denominators were audited for the exploratory program and the pilot (`verification/pilot_run_reconciliation_2026-12-04.md`, `verification/corpus_disposition_audit_2026-12-06.md`), not for every historical summary |
| T403 Investigate the 14 failed end-to-end measurements on seven datasets (existing... | DONE | issue #79 closed: all 304 measures succeed (`verification/evidence/pool_extension_v2/etl_repair`) |
| T404 Replay large-pool archives against the current scientific fingerprint (existi... | LOCK | issue #82: replay at the registering commit needs an authorized idle-machine run; archives stay unedited |
| T405 Assess the 94 injection-ineligible tables using appropriate alternate protoco... | OPT | issues #77 and #78 sit in Thesis 08 |
| T406 Expand temporal coverage only when a real and defensible time variable exists... | OPT | issues #77 and #78 sit in Thesis 08 |
| T407 Coordinate training-cap and tuning ablations with existing issue #80. | LIM | issue #80 is open and unexecuted |
| T408 Coordinate isolated cost measurement with existing issue #81. | LIM | issue #81 is open; isolated timings on real datasets were not repeated |
| T409 Coordinate source-overlap, label-rule sensitivity, seeds, and formal inferenc... | LIM | issue #83: label-rule sensitivity, ten seeds and Holm-corrected inference are archived (`verification/evidence/validity/summary.md`); the issue stays open for its own acceptance criteria |
| T410 Coordinate independent attestation, Linux lock, and mutation-survivor review ... | OWN | issue #84: a second-machine attestation needs authorization to transfer the repository to another device; the Linux torch lock and survivor review are separate parts |
| T413 Quantify uncertainty around fault-severity response curves and document multi... | LIM | uncertainty of severity response curves is reported for the exploratory arms; a family-wide correction note exists only for E3 (`verification/studies/exploratory_e3_results_2026-12-05.md`) |
| T414 Predefine failure-to-score, abstention, and detector-timeout handling in comp... | LIM | timeouts are right-censored in the operational summaries; a single predefined abstention rule across all comparative summaries is not stated in one place |

### 13-pipeline-level-study

| Task | Disposition | Evidence or reason |
|---|---|---|
| T381 Build a semi-realistic ETL dataset with complete business constraints. | OWN | not implemented as defined; scope decision recorded in `verification/experimental_readiness.md` with T425 |
| T382 Integrate anonymized real ETL incidents if lawful data is available (see T426). | NA | searched on 2026-11-25: no labelled public corpus of pipeline incidents with a stated licence (T426); partner outreach is an owner action |
| T383 Add collective batch-level anomalies. | OWN | partly covered by `stale_batch` and `silent_corruption`; the remainder needs the scope decision of T381 |
| T384 Add conditional anomalies. | OWN | partly covered by `stale_batch` and `silent_corruption`; the remainder needs the scope decision of T381 |
| T385 Test cross-table inconsistencies. | OWN | operator implemented (`research/relational_faults.py`); the `relational_load` unit is not approved |
| T386 Test schema evolution. | OWN | partly covered by `schema_drop`; scope decision pending |
| T387 Test ordinary seasonal changes to estimate false alarms. | OWN | seasonal false-alarm test needs batch-level runs on a benchmark source, blocked by the freeze |
| T423 Run the plumbing pilot on the eight real series (descriptive, no ranking clai... | LOCK | UCI 799 is eligible and unrun; execution on a benchmark source is blocked by the freeze |
| T424 Run a variance pilot of 24 to 48 sources at batch level; estimate the between... | OWN | the batch-level addendum (`verification/batch_pilot_addendum_proposal.md`) needs approval before the variance pilot |
| T425 Add relational sources (two or more tables with keys) and the referential-int... | OWN | the `relational_load` unit is not approved (addendum 10.6); the operator and key declarations are done |
| T428 Check realism where natural labels exist: natural chronological series aggreg... | LOCK | needs batch-level results on natural-label series, which need the freeze lifted |
| T429 Update the manuscript, slides, coverage generator and evidence index together... | LIM | paper, deck, site and Explorer carry the exploratory program; the remainder follows results that do not exist |
| T430 Account for source families (lineage) in the coverage matrix for the batch st... | LIM | generation is done (`research/study_coverage.py`, 235 groups, 231 clusters); the manuscript matrix follows T429 |

Unticked tasks marked REV concern manuscript wording (volume 10). The manuscript is a private local deliverable; its statements are
not reproduced here, and the owner reviews it against these tasks during defence preparation.
