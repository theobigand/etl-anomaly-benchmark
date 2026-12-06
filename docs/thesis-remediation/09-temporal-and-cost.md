# Thesis remediation backlog — Volume 9: Temporal Validation and Operational Cost

**Scope:** T265–T303. **Priority:** P1. **Milestone:** Thesis 05.

Distinguish temporal proof-of-concept from broad external validity. Report fitting, inference, preprocessing, and end-to-end pipeline costs separately, with measurement provenance.

## 17. Temporal validation and drift monitoring (P1; Thesis 05)

- [x] T265 Clarify the exact temporal dataset inventory.
- [x] T266 Verify that timestamps support a valid chronological ordering.
- [x] T267 Document chronological train/validation/test splits.
- [x] T268 Distinguish covariate shift, concept drift, prevalence shift, and threshold drift.
- [x] T269 Do not mistake prevalence-driven AP changes for model improvements.
- [x] T270 Analyze Bank Marketing explicitly.
- [x] T271 Analyze Credit Card Fraud, including zero fraud alerts despite high ROC-AUC.
- [x] T272 Evaluate fixed and recalibrated thresholds.
- [ ] T273 Test label-free recalibration under temporal shift. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T274 Evaluate drift monitors at the window level. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T275 Measure detection delay and temporal false alerts. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T276 Test several window sizes. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T277 Preserve the negative per-row drift result.
- [x] T278 Do not compare per-row and distribution-change detectors as the same task.
- [ ] T279 Reassess the LSTM pilot on Credit Card Fraud. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T280 Do not treat transactions from unrelated customers as entity sequences without IDs. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T281 Rerun LSTM on valid sequences if a suitable dataset is available. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T282 Otherwise classify the pilot as inconclusive. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T283 Optionally extend the corpus to industrial streams or sensor series. _(2026-12-06: NA, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T284 If no extension is possible, bound RQ3 to an exploratory four-dataset study. _(2026-12-06: NA, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_

## 18. Training, inference, memory, and pipeline cost (P1; Thesis 05)

- [x] T285 Measure fit time separately from scoring time.
- [x] T286 Measure preprocessing time.
- [ ] T287 Measure Great Expectations rule-execution time. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T288 Measure throughput in rows per second.
- [x] T289 Measure per-batch latency.
- [x] T290 Measure peak resident memory.
- [x] T291 Measure full ETL pipeline cost.
- [ ] T292 Separate amortized periodic training from recurring inference. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T293 Use stable, controlled measurement conditions.
- [x] T294 Document exact machine hardware.
- [ ] T295 Repeat cost measurements with the quality-study training cap. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T296 Keep uncapped scaling experiments separate. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T297 Vary dataset row count.
- [ ] T298 Vary feature dimensionality. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T299 Vary batch size. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T300 Report timeouts and out-of-memory failures.
- [ ] T301 Distinguish the MLP autoencoder from heavier neural architectures. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T302 Do not generalize a few models' cost to all deep learning. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T303 Provide a quality-versus-cost comparison. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
