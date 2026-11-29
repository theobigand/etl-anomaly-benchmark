# Thesis remediation backlog — Volume 10: IMRaD Results, Discussion, and Conclusion

**Scope:** T304–T335. **Priority:** P0. **Milestone:** Thesis 06.

Revise manuscript conclusions only after rerunning affected analyses. Keep preregistered and exploratory findings distinct; never remove unfavorable outcomes.

## 19a. Results section (P0; Thesis 06)

- [ ] T304 Organize results by RQ1 through RQ4.
- [ ] T305 Keep the 100 outlier problems separate from 58 ETL-fault injection tables.
- [ ] T306 Present both threshold regimes.
- [ ] T307 Report corrected paired statistical comparisons.
- [ ] T308 Show dispersion across datasets.
- [ ] T309 Report negative outcomes and non-convergence.
- [ ] T310 Separate original findings from additional studies.
- [ ] T311 State exact sample sizes for each analysis.
- [ ] T312 Avoid directly comparing metrics from different evaluation populations.

## 19b. Discussion section (P0; Thesis 06)

- [ ] T313 Remove unsupported equivalence claims.
- [ ] T314 Limit neural-model conclusions to tested conditions.
- [ ] T315 Explain the role of numeric-only preprocessing in type-specific findings.
- [ ] T316 Discuss the limitations of the generic Great Expectations suite.
- [ ] T317 Discuss training-data contamination.
- [ ] T318 Discuss dependence between datasets.
- [ ] T319 Discuss limitations of synthetic injections.
- [ ] T320 Distinguish outlier detection from ETL fault detection.
- [ ] T321 Discuss false-alert costs.
- [ ] T322 Discuss temporal validation limitations.
- [ ] T323 Discuss CPU-only and untuned-model limitations.
- [ ] T324 Separate observations, interpretation, and recommendations.
- [ ] T325 Do not claim hybrid pipelines are validated until tested.

## 19c. Conclusion section (P0; Thesis 06)

- [ ] T326 Answer RQ1 explicitly.
- [ ] T327 Answer RQ2 explicitly.
- [ ] T328 Answer RQ3 explicitly.
- [ ] T329 Answer RQ4 explicitly.
- [ ] T330 State external-validity limits.
- [ ] T331 State remaining statistical limits.
- [ ] T332 Preserve important negative findings.
- [ ] T333 Bound operational ETL recommendations to demonstrated evidence.
- [x] T334 Add a decision matrix by fault type.
- [ ] T335 Distinguish demonstrated findings from future work.

Evidence for T334 (2026-11-29): `paper/main.tex` (`tab:practitioner-guide`, Section VI Practitioner Decision Guide) and `slides/deck_c.py` Slide 32 map each ETL fault class to evidence-backed detector families, cost budgets, and bounded caveats without altering historical scientific findings. Remaining items T304-T333 and T335 remain tracked under #99 pending post-freeze confirmatory results.
