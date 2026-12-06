# Thesis remediation backlog — Volume 6: Fair Baselines and Feature Representations

**Scope:** T174–T198. **Priority:** P1. **Milestone:** Thesis 03.

The comparison must distinguish detector capacity from information available to each method. Domain-informed rules are not an information-matched baseline against unsupervised models.

## 13. Fair rule-versus-model factorial comparison (P1; Thesis 03)

- [x] T174 Retain GE-Generic with the current limited rule suite.
- [ ] T175 Add GE-Domain-Oracle with explicit domain constraints. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T176 Retain ML-Numeric-Only with the original preprocessing.
- [ ] T177 Add ML-Encoded with categorical features and format indicators. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T178 Use identical datasets, partitions, and injections across the four conditions. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T179 Compare all six fault types separately. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T180 Measure false positives and costs for all four conditions. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T181 Document the domain knowledge available to each condition. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T182 Do not claim equal information when domain-informed rules have additional knowledge.
- [x] T183 Do not assume perfect invalid-format detection before measuring it.

## 13b. Domain-informed Great Expectations suite (P1; Thesis 03)

- [ ] T184 Add format validation for emails and identifiers. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T185 Add allowed-value domains. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T186 Add fixed business-range constraints. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T187 Add uniqueness constraints. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T188 Add cross-column consistency constraints. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T189 Add schema and type constraints. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T190 Add key constraints where data permits. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T191 Document the human cost of defining and maintaining rules. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_

## 13c. Richer ML representations (P1; Thesis 03)

- [x] T192 Test categorical encodings appropriate for the models.
- [x] T193 Handle unseen test-time categories.
- [ ] T194 Test missingness indicators. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T195 Test format-validity indicators. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T196 Preserve textual error signals rather than discarding them. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T197 Measure dimensionality effects after encoding. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T198 Isolate preprocessing gains from detector gains. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
