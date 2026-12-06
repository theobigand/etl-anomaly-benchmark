# Thesis remediation backlog — Volume 8: Hybrid Pipelines and Detector Ablations

**Scope:** T234–T264. **Priority:** P1. **Milestone:** Thesis 04.

Do not claim that hybrid pipelines are superior before comparative measurements. Document all modifications to upstream detector behavior and keep the original baseline intact.

## 15. Hybrid rules-plus-model ETL pipelines (P1; Thesis 04)

- [ ] T234 Build a format-rule → cleaning → statistical-detector pipeline. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T235 Build a domain-rule → ML-detector pipeline. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T236 Test combinations with ECOD, HBOS, or Isolation Forest. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T237 Optionally test DIF or an autoencoder in a hybrid. _(2026-12-06: OPT, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T238 Compare sequential and parallel hybrid architectures. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T239 Test alternative alert-combination policies. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T240 Measure incremental recall from the second stage. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T241 Measure additional false positives. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T242 Measure total operational cost. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T243 Compare each hybrid against all its individual components. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T244 Check gains across multiple datasets. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T245 Report quality-versus-cost trade-offs. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T246 Revise hybrid architecture recommendations only after testing.

## 16. PyOD inductive ablations and equal-budget tuning (P1; Thesis 04)

- [ ] T247 Compare original and adapted ECOD. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T248 Compare original and adapted COPOD. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T249 Compare original and adapted DIF. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T250 Compare original and adapted VAE. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T251 Test batch-composition invariance by adding/removing other test rows.
- [ ] T252 Measure score and ranking differences. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T253 Measure detection-performance differences. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T254 Measure time and memory differences. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T255 Document whether adaptations fix problematic behavior or change the reference algorithm.
- [ ] T256 Add an ablation table to the appendix. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T257 Retain out-of-the-box experiments as the main baseline.
- [ ] T258 Run a representative equal-budget tuning study. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T259 Select hyperparameters on validation data only. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T260 Never select configurations using test labels. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T261 Set comparable tuning budgets across families. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T262 Measure tuning gains and their computational cost. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T263 Reassess neural-model conclusions after tuning. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T264 Mark non-preregistered follow-up experiments as exploratory.

Evidence for T255: [pinned-source adaptation classification](INDUCTIVE_DETECTORS_2026-11-03.md).
This documentation does not complete the performance, ranking or cost ablations.
