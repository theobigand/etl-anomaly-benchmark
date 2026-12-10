# Manuscript review record against the 28 owner-review tasks (volume 10)

Date: 2026-12-06. Evidence class: model-assisted review of the manuscript against archived evidence (see
`docs/roadmap/REVIEW_POLICY.md`). This record does not approve anything: every owner-approval cell is **pending** until the owner
records a decision, and the 28 tasks stay unticked in the canonical checklists.

Pages refer to `paper/main.pdf` as built from the tracked sources (23 pages after the 2026-12-10 additions; page references in the table are from the 22-page build and may be off by one after p. 12; `paper/build.sh`). Numeric statements in the manuscript are
generated from archived evidence by `paper/gen/` and are held to the same figures as the deck by `tests/test_deliverable_consistency.py`.

## 1. Findings corrected in the manuscript

| Finding | Correction | Where (page) | Evidence |
|---|---|---|---|
| A. Two capacity statements | The sigma 0.10 table is labelled superseded planning. A D-15 sizing table gives 416 required, 22 usable unexposed, deficit 394, with the 56, 34, 22 chain. Confirmation is not feasible and confirmatory execution is not authorized; the completed studies are exploratory and the protocol is unchanged. | Abstract p. 1; Capacity, p. 8; Results intro and program, p. 11 | `verification/d15_application_2026-12-04.md`, `verification/d15_feasibility_review_2026-12-06.md`, pilot sizing report |
| B. Review and freeze wording | Status paragraph states the delegated D-01 to D-17 decisions after a documented model-assisted review, the purpose-scoped execution gate, and that the pilot and exploratory studies already ran. The "independent review, then pilot" next step is replaced by the acquisition-or-amendment decision. | p. 1 to 2; Conclusion p. 18 | `docs/roadmap/REVIEW_POLICY.md`, `DELEGATED_DECISIONS_2026-12-04.md`, `verification/evidence/scientific_scope/scope_registry.json` |
| C. Missing studies | S1, E1b with its amendment, F1 (negative result, alert budget against compute cost) and operational performance (hardware, timeouts, limits, no production-scale claim) are reported with denominators. | p. 10 to 12 | `ts_scaling_sensitivity_*`, `exploratory_e1b_*`, `exploratory_fusion_f1_results_*`, `operational-performance*` |
| D. Equivalence wording | "match Isolation Forest" is replaced by a statement of no ranking and no equivalence. | Discussion p. 17 | `verification/evidence/validity/summary.md` |
| E. No explicit RQ answers | Table of RQ1 to RQ4: studies, what is supported, what is not, what is unanswered. | p. 14 | `cross_study_synthesis_2026-12-05.md` |
| F. Counts | 20 identifiers = 17 registry detectors + 3 native baselines; 88 cells; 85 with a technical path; 3 inappropriate; 42 executed exploratorily; hosted Linux workflows install the CPU PyTorch extras, so neural models are included there, and the hosted real-data profile does not. | p. 7; Reproducibility p. 16 | `dataset_registry_v2/detector_applicability.json`, `.github/workflows/ci.yml` |

## 2. Review table

Status: **S** satisfied, **P** partially satisfied in the revised manuscript. Owner approval is pending for every row.

| Task | Requirement | Section, page | Evidence | Correction made or still open | Status | Owner approval |
|---|---|---|---|---|---|---|
| T304 | Organize results by RQ1 to RQ4 | Answers to the Research Questions, p. 14 | cross-study synthesis | RQ table added; Results stay organized by study | S | pending |
| T307 | Corrected paired comparisons | Results p. 11 to 12; appendix | `exploratory_e3_results_2026-12-05.md` | Holm outcome stated in text; Table XIII now gives the E3 permutation p and the adjusted values of the three families (E3 only, pooled P-TAB, ten-arm), generated from the extension report | S | pending |
| T308 | Dispersion across datasets | p. 12 (F1 table), p. 14 | `exploratory_e1_results_2026-12-04.md` | Sign changes across sources are stated; the across-cluster SD range per P-TAB arm (E1 and E3) is now given in the E3 paragraph, generated from the extension report | S | pending |
| T309 | Negative outcomes and non-convergence | p. 12, p. 14 | F1 results; neural convergence audit | F1 negative result added; Limitations now summarise the convergence audit (one documented autoencoder case, no diagnostics for five detectors, LSTM pilot budget exhausted) | S | pending |
| T310 | Separate original from additional studies | p. 11 (study ledger) | E1b and S1 records | Ledger names every study and amendment | S | pending |
| T311 | Exact sample sizes | p. 11 to 12 | d15 feasibility review | Ledger and F1 table carry denominators; the E1/E3 recurrence caption now states 21 or 22 and 14 clusters | S | pending |
| T312 | No cross-population metric comparison | Section V.C; cost figure | `DESIGN_DECISION_2026-11-21.md` | Unchanged, already satisfied | S | pending |
| T313 | Remove unsupported equivalence claims | p. 9, p. 17 | `validity/summary.md` | Discussion wording corrected | S | pending |
| T314 | Limit neural conclusions | p. 7, p. 17 | `verification/deep_models.md` | Unchanged, already satisfied; unit-level neural gap now stated | S | pending |
| T315 | Role of numeric-only preprocessing | p. 7 to 8 | `verification/typed_mixed.md` | Access paragraph and Discussion state that numeric-only input bounds the type-specific findings (access, not only competence) | S | pending |
| T316 | Limits of the generic GE suite | Limitations p. 17 | `RULE_DEFINITIONS_2026-11-03.md` | Sentence added | S | pending |
| T317 | Training-data contamination | Limitations p. 17 | `POOL_TRAIN_ONLY_REPLAY_2026-11-18.md` | Sentence added | S | pending |
| T318 | Dependence between datasets | p. 17 | corpus disposition audit | Unchanged, already satisfied; shared curator of E3 stated | S | pending |
| T319 | Limits of synthetic injections | p. 17 | `anomaly_protocols.md` | Unchanged, already satisfied; operator-not-detector stated | S | pending |
| T320 | Outlier versus ETL fault detection | p. 4 | claim ladder | Unchanged | S | pending |
| T321 | False-alert costs | Limitations p. 17 | `ALERT_BUDGETS_2026-11-11.md` | States that the operator cost is not measured | S | pending |
| T322 | Temporal validation limits | p. 14, p. 17 | `temporal_pilot_results.md` | Chronological comparison stated as outside the registered design | S | pending |
| T323 | CPU-only and untuned models | p. 17 | `verification/deep_models.md` | Named in the limitations | S | pending |
| T324 | Separate observation, interpretation, recommendation | Discussion p. 17 | none | Discussion has a paragraph separating observation, interpretation and recommendation | S | pending |
| T326 | Answer RQ1 | p. 14 | cross-study synthesis | Answer with the unanswered neural contrasts | S | pending |
| T327 | Answer RQ2 | p. 14 | typed injection results | Answer with transfer limits | S | pending |
| T328 | Answer RQ3 | p. 14 | temporal decision | Operating point answered; chronological half marked unanswered | S | pending |
| T329 | Answer RQ4 | p. 12, p. 14 | `operational-performance*` | Answer with hardware, timeouts, no production claim | S | pending |
| T330 | External-validity limits | p. 17 | none | Unchanged, already satisfied | S | pending |
| T331 | Remaining statistical limits | p. 8, p. 17 | d15 review | Capacity contradiction resolved | S | pending |
| T332 | Preserve negative findings | p. 10 to 12 | pilot and F1 results | Inconclusive pilot contrast and F1 negative result kept | S | pending |
| T333 | Bound operational recommendations | p. 17 | none | Unchanged, already satisfied | S | pending |
| T335 | Demonstrated findings versus future work | p. 18 | `REVIEW_POLICY.md` | Stale next step replaced | S | pending |

Totals: 28 satisfied, 0 partial, none unsupported. Satisfied means addressed in the manuscript by this review;
every owner approval stays pending, and the four items T307, T309, T315 and T324 were closed on 2026-12-10 by text and one generated table that change no claim.

## 3. Not done

No owner approval is recorded. No detector was rerun and no reserved outcome was inspected. Only the macros that feed the new text were
cross-checked against evidence; the pool, cost and platform tables are unchanged from the earlier build.

## Adversarial review, 2026-12-10 (model-assisted)

Reviewer: a same-provider model subagent, read-only, given the manuscript and the evidence directory; a second pass by a separate reviewer subagent audited the fixes. Neither is human review. Further findings of that second pass: the 22 usable clusters include one below-floor cluster (now disclosed), the declarations of funding and competing interests are withheld pending owner attestation, and the human-review test was narrowed to an allowlist of the two disclosure sentences.

| Finding | Disposition |
|---|---|
| C1 design-time allocation versus executed use | Fixed: generated Table V of design-time cohort by study use; cohort caption and the disjointness sentence corrected. |
| C2 AI-involvement declaration | Fixed for the disclosure of the language-model role; the funding, competing-interest and integrity statements are now explicitly pending the owner (D10), not asserted. Detail: the declarations and the status paragraph state the delegation, the model-assisted writing and review, and that no independent human review of the decisions took place. The retired-wording test now rejects only positive claims (negated disclosures are allowed). Institutional rules are not asserted (owner decision D10). |
| S1 contrast definition | Fixed: the contrast and the unit-level rules are defined. |
| S2 primary endpoint | Reconciled by explanation: the family structure is the earlier registration, D-06 narrowed the single sized confirmatory contrast; stated in the design section. Not changed retrospectively. |
| S3 threshold claim | Reworded to the measured statement (precision moves by an order of magnitude on identical scores). |
| S4 complementarity | One-family-only share reported (E1), neither-share kept for F1. |
| S5 k equals positives | Stated with the E3 count (450 of 675). |
| S6 pilot secondary result | Reported with its caveats. |
| S7 related work | Breck 2019 and Wu and Keogh 2021 added with verification records; Redyuk 2021 not added because it could not be verified. Table II row for this paper corrected. |
| Minor | Pilot ledger row, section cross-reference, abstract, sign-agreement qualifier, Table XXIV `0.000` now `<0.001` (formatted in `paper/gen/tables.py`; the hash-pinned legacy archive is unchanged), Table XV clipping fixed. The repeated detector-cell denominators (88 and 85) in the paper were merged into one sentence. |
