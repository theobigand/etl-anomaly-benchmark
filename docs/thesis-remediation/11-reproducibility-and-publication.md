# Thesis remediation backlog — Volume 11: Reproducibility and Academic Integrity

**Scope:** T336–T380. **Priority:** P0. **Milestones:** Thesis 06 and Thesis 07.

Keep the existing verification/milestones.json historical evidence unchanged. New protocols and results require new versioned evidence; no historical run may be silently restamped. Licenses and institutional requirements must be verified rather than assumed.

## 20. Reproducibility, provenance, and certified release (P0; Thesis 07)

- [x] T336 Add the exact repository URL to the manuscript.
- [ ] T337 Create an immutable release corresponding to the final paper. _(2026-12-06: OWN, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T338 Assign a permanent DOI if an archival deposit is possible. _(2026-12-06: OWN, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [ ] T339 Verify the commit matching the certified results. _(2026-12-06: OWN, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T340 Do not assume an older suggested commit hash matches the future final release.
- [x] T341 Record exact Python, PyOD, scikit-learn, PyTorch, and Great Expectations versions.
- [ ] T342 Document processor, memory, operating system, and architecture for each environment. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T343 Verify the Credit Card Fraud dataset SHA-256 hash.
- [ ] T344 Compare against a newly obtained authorized copy if possible. _(2026-12-06: LOCK, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T345 Otherwise preserve the explicit provenance limitation.
- [x] T346 Publish a dataset manifest.
- [x] T347 Publish experimental configurations.
- [x] T348 Publish random seeds and partitions.
- [ ] T349 Publish raw scores or sufficient intermediates for statistical reproduction. _(2026-12-06: LIM, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T350 Bind each result to code, configuration, and environment.
- [x] T351 Add leakage regression tests.
- [x] T352 Add injection-generator validation tests.
- [x] T353 Add inductive-scoring tests.
- [x] T354 Add metric-consistency tests.
- [x] T355 Add determinism tests where feasible.
- [x] T356 Test no-positive datasets, constant columns, missingness, unseen categories, and small samples.
- [x] T357 Do not present 100% test coverage as proof of scientific validity.
- [x] T358 Preserve originally preregistered protocols and hypotheses.
- [x] T359 Record follow-up experiments as dated exploratory addenda.
- [x] T360 Never retroactively rewrite hypotheses after observing results.
- [x] T361 Verify the actual make verify targets and release script before invoking them.
- [x] T362 Run appropriate tests and checks after modifications.
- [x] T363 Regenerate tables and figures from certified artifacts.
- [x] T364 Validate hashes of changed artifacts.
- [ ] T365 Produce a new release consistent with the final PDF. _(2026-12-06: OWN, see THESIS_OBLIGATIONS_RECONCILIATION_2026-12-06.md)_
- [x] T366 Provide a reduced-cost reproduction path for readers.

Evidence for T351: [pool-preparation validation](POOL_PREPROCESSING_VALIDATION_2026-11-03.md),
implementation `edc3592`, evaluation-feature/label perturbations and three injected
leakage defects. Existing core split/label contracts are retained. This check does
not certify historical pool results or complete the remaining release tasks.

Evidence for T336, T340, T341, T345, T357-T364 (2026-11-29): `paper/main.tex` records the exact repository URL (`https://github.com/theobigand/etl-anomaly-benchmark`), pinned environment versions, explicit Credit Card Fraud provenance limitations, and bounded verification disclaimers; `GOVERNANCE_DOR_DOD.md` documents verified `make verify-*` targets and release semantics without conflating software verification with scientific truth; historical protocols remain frozen with unchanged fingerprints (`00bc79c1...bf15d61` / `9cd603c6...4d7285d`); `paper/make_figures.py` and `verification/archive_evidence.py --manifest-only` keep artifacts and SHA-256 hashes synchronized.

## 21. Bibliography, ethics, and academic presentation (P0; Thesis 06)

- [x] T367 Verify every bibliographic entry.
- [x] T368 Correct incomplete or mischaracterized references.
- [x] T369 Add recent references only after primary-source verification.
- [x] T370 Standardize bibliography formatting.
- [x] T371 Add code and data availability statements.
- [ ] T372 Add a funding declaration based on the actual funding situation. _(2026-12-10: needs owner attestation, see docs/maintenance/PROJECT_AUDIT_2026-12-10.md, B6)_
- [ ] T373 Add an accurate competing-interests declaration. _(2026-12-10: needs owner attestation, see docs/maintenance/PROJECT_AUDIT_2026-12-10.md, B6)_
- [x] T374 Describe dataset governance.
- [x] T375 Verify licenses before claiming all data can be freely redistributed.
- [x] T376 Document restrictions on Kaggle and other datasets.
- [x] T377 Describe limitations of anonymization in banking data.
- [ ] T378 Comply with applicable institutional disclosure and research-integrity policies. _(2026-12-10: needs owner attestation, see docs/maintenance/PROJECT_AUDIT_2026-12-10.md, B6)_
- [ ] T379 Verify IEEE formatting against the master's thesis submission requirements. _(2026-12-10: needs owner attestation, see docs/maintenance/PROJECT_AUDIT_2026-12-10.md, B6)_
- [x] T380 Proofread the final PDF for symbols, tables, captions, equations, pagination, and references.

Evidence for T367-T380 (#101, 2026-11-29): Every entry in `paper/references.bib` maintains 1-to-1 primary-source verification in `verification/references.md` with standardized IEEE formatting; `paper/main.tex` includes explicit Code and Data Availability, Dataset Governance and Non-Redistribution (Kaggle/UCI/ADBench licence boundaries), Banking Anonymization Limitations (PCA-transformed features), Unfunded Thesis Declaration, Zero Competing Interests, and Institutional Research Integrity disclosures; `paper/main.pdf` (35 pages, IEEEtran two-column format) compiled cleanly with zero new overfull hboxes, passed `tests/test_manuscript_claims.py` and `python -m verification.claims check --structure-only`, and was visually inspected page by page.
