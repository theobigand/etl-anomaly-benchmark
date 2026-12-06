# Thesis remediation backlog — Volume 7: Training Contamination and Fault Injection

**Scope:** T199–T233. **Priority:** P1. **Milestone:** Thesis 03.

All revised injections must be validated against independent ground truth. Preserve the original injection protocol and report new runs as exploratory addenda.

## 14a. Contaminated training data and robust statistics (P1; Thesis 03)

- [ ] T199 Reproduce the Z-score recall collapse on UCI tables. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T200 Test whether sentinel values and scaling errors in training caused the collapse. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T201 Compare the original standard Z-score. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T202 Compare Z-score after invalid-value filtering. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T203 Compare robust median/MAD scoring. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T204 Optionally compare winsorized statistics. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T205 Apply coherent training conditions to other affected detectors. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T206 Test several levels of training contamination. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T207 Measure both recall and false positives after filtering. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T208 Do not use test anomaly labels to select preprocessing filters. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_

## 14b. Marginally controlled multivariate anomalies (P1; Thesis 03)

- [x] T209 Generate anomalies that violate dependencies between features.
- [x] T210 Avoid making all joint anomalies obvious univariate extremes.
- [x] T211 Verify marginal distributions before and after injection.
- [ ] T212 Test a central-marginal-range construction, such as 10th–90th percentiles, where feasible. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T213 Do not assume central-range constraints alone guarantee pure joint anomalies. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T214 Add automated checks for violations of the joint relationship. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T215 Measure univariate detector performance on the corrected injections.
- [x] T216 Compare original and revised injections.
- [x] T217 Preserve the historical baseline results.

## 14c. Realistic ETL fault taxonomy (P1; Thesis 03)

- [ ] T218 Inject decimal-parsing failures. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T219 Inject data-type violations. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T220 Inject malformed text fields. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T221 Inject unseen categorical values.
- [ ] T222 Inject out-of-domain business values. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T223 Inject cross-column inconsistencies.
- [x] T224 Inject unit-conversion errors.
- [ ] T225 Inject approximate or fuzzy duplicates. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T226 Inject primary-key and foreign-key violations.
- [ ] T227 Inject invalid dates and timezone conversions. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T228 Inject batch-level spikes in missingness.
- [x] T229 Inject missing or duplicated batches.
- [x] T230 Evaluate multiple fault severities.
- [x] T231 Evaluate multiple injection prevalences.
- [ ] T232 Automatically validate the injected ground truth. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T233 Report simple synthetic faults separately from realistic ETL incident scenarios.
