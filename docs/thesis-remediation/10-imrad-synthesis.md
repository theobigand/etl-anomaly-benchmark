# Thesis remediation backlog — Volume 10: IMRaD Results, Discussion, and Conclusion

**Scope:** T304–T335. **Priority:** P0. **Milestone:** Thesis 06.

Revise manuscript conclusions only after rerunning affected analyses. Keep preregistered and exploratory findings distinct; never remove unfavorable outcomes.

## 19a. Results section (P0; Thesis 06)

- [ ] T304 Organize results by RQ1 through RQ4. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T305 Keep the 100 outlier problems separate from 58 ETL-fault injection tables. _(2026-12-06: SUP, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T306 Present both threshold regimes. _(2026-12-06: SUP, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T307 Report corrected paired statistical comparisons. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T308 Show dispersion across datasets. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T309 Report negative outcomes and non-convergence. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T310 Separate original findings from additional studies. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T311 State exact sample sizes for each analysis. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T312 Avoid directly comparing metrics from different evaluation populations. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_

## 19b. Discussion section (P0; Thesis 06)

- [ ] T313 Remove unsupported equivalence claims. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T314 Limit neural-model conclusions to tested conditions. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T315 Explain the role of numeric-only preprocessing in type-specific findings. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T316 Discuss the limitations of the generic Great Expectations suite. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T317 Discuss training-data contamination. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T318 Discuss dependence between datasets. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T319 Discuss limitations of synthetic injections. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T320 Distinguish outlier detection from ETL fault detection. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T321 Discuss false-alert costs. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T322 Discuss temporal validation limitations. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T323 Discuss CPU-only and untuned-model limitations. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T324 Separate observations, interpretation, and recommendations. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T325 Do not claim hybrid pipelines are validated until tested.

## 19c. Conclusion section (P0; Thesis 06)

- [ ] T326 Answer RQ1 explicitly. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T327 Answer RQ2 explicitly. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T328 Answer RQ3 explicitly. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T329 Answer RQ4 explicitly. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T330 State external-validity limits. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T331 State remaining statistical limits. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T332 Preserve important negative findings. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T333 Bound operational ETL recommendations to demonstrated evidence. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T334 Add a decision matrix by fault type.
- [ ] T335 Distinguish demonstrated findings from future work. _(2026-12-06: REV, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_

Evidence for T334 (2026-11-29): `paper/main.tex` (`tab:practitioner-guide`, Section VI Practitioner Decision Guide) and `slides/deck_c.py` Slide 32 map each ETL fault class to evidence-backed detector families, cost budgets, and bounded caveats without altering historical scientific findings. Remaining items T304-T333 and T335 remain tracked under #99 pending post-freeze confirmatory results.
