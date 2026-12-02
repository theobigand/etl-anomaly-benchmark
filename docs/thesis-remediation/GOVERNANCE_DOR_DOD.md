# Research governance, DoR/DoD, verification layers, release lineage, and continuous publication maintenance

Prospective policy update: [#116](https://github.com/theobigand/etl-anomaly-benchmark/issues/116)
tracks the mandatory P0 migration to L1/L2/L3/L4 mutation thresholds of 80/90/95/98%. Its
[separate contract and current limitations](RISK_MUTATION_MIGRATION.md) extend the four follow-ups
below without changing T001-T415. Existing global 95% evidence retains its historical
interpretation.

**Status:** Reconciled against live repository code, workflows, and archived evidence on 2026-11-29 (#109, #110, #111 implemented; #112 integrated in `paper/main.tex` Methods and Appendices A/B). Software verification is bounded code-quality evidence, not independent third-party attestation or proof of scientific validity.

## Ownership and issue index

| Issue | Deliverable | Priority | Milestone | Status (2026-11-29) | Main links |
| --- | --- | --- | --- | --- | --- |
| [#109](https://github.com/theobigand/etl-anomaly-benchmark/issues/109) | Formalize experiment and code-change Definition of Ready / Definition of Done | P1 | Thesis 07 | Implemented (Section 1-2 below + `verification/README.md`) | #100, #103, T336-T366, T398-T415 |
| [#110](https://github.com/theobigand/etl-anomaly-benchmark/issues/110) | Audit and document test layers, quality gates, their actual results and limitations | P1 | Thesis 07 | Implemented (Section 3 below) | #100, #103, #83, #84 |
| [#111](https://github.com/theobigand/etl-anomaly-benchmark/issues/111) | Reconcile evidence lineage, certification semantics, trust boundaries and release governance | P1 | Thesis 07 | Implemented (Section 4 below) | #100, #103, #82, #84 |
| [#112](https://github.com/theobigand/etl-anomaly-benchmark/issues/112) | Integrate documented methods into Methods and Appendices A/B of the IMRaD paper | P1 | Thesis 06 | Integrated in `paper/main.tex` + `paper/main.pdf` | #99, #100, #101, #103 |

Authoritative repository baselines: [verification/README.md](../../verification/README.md), [verification/certification.md](../../verification/certification.md), [verification/release_policy.json](../../verification/release_policy.json), [verification/milestones.json](../../verification/milestones.json), [verification/mutation_risk_policy.json](../../verification/mutation_risk_policy.json), [paper/main.tex](../../paper/main.tex), and `.github/workflows/ci.yml`.

## 1. Concise Definition of Ready (DoR) (#109)

Experiment DoR and code-change DoR are strictly separate. A green software gate never substitutes for a dated scientific protocol, and a documentation/formatting change does not require running a full scientific replay.

### 1A. Research experiment DoR

- [x] Research question, scope, confirmatory hypotheses, negative or null outcomes, and intended contribution are stated before held-out evaluation.
- [x] Dataset selection, exclusions, original sources, licences/rights, SHA-256 checksums, target/label meaning, and known provenance overlap are recorded (`verification/evidence/dataset_registry_v2/`).
- [x] Statistical unit, independently sampled clusters, sample size, train/validation/test partitions, seeds, and repetition policy are frozen (`docs/roadmap/OWNER_DECISIONS.md`, `verification/reviewer_package_153.md`).
- [x] Baselines, input-information access, preprocessing, detector scoring, thresholds, anomaly types, metrics, and missing/failed-run accounting rules are fixed.
- [x] Leakage threats (label access, future information, duplicate rows, cross-split source overlap, schema limitations) have an explicit mitigation or limitation.
- [x] Paired source-aware uncertainty/decision protocol (`research/paired_bootstrap.py`, `research/source_clustered.py`) and compute budgets are specified.
- [x] Dated protocol and archival plan precede held-out outcome inspection; any subsequent analysis is explicitly labelled exploratory.
- [x] Applicable verification gates and accountable owner/independent review requirements are recorded.

### 1B. Scientific or platform code-change DoR

- [x] Expected behavior, scientific or engineering rationale, affected files/interfaces, and impact on existing claims are stated in one sentence.
- [x] Minimal reproducible test and expected pre-fix failing assertion are named on small deterministic synthetic fixtures (no real research CSV required for the initial regression test).
- [x] Impact on `SCIENTIFIC_FINGERPRINT`, `MEASUREMENT_FINGERPRINT`, archived runs, manuscript tables, slides, and release checks is identified beforehand.
- [x] Any exception to test-first (documentation, formatting, characterization-guarded refactor, disposable exploration) is declared explicitly under `verification/README.md`.

## 2. Concise Definition of Done (DoD) (#109)

### 2A. Research experiment DoD

- [x] Protocol version, datasets, configuration, code revision, environment lock, splits, seeds, and raw outputs carry traceable SHA-256 provenance.
- [x] Failed/skipped runs, exclusions, abstentions, non-convergence, and negative hypotheses are retained verbatim without silent denominator edits.
- [x] Metrics, threshold semantics, source-aware uncertainty, sensitivity checks, and label-access rules are verified against the intended scope.
- [x] Manuscript tables, figures, slides, and intermediate artifacts reconcile with archived raw results (`tests/test_publication_tables.py`, `tests/test_manuscript_claims.py`, `tests/test_artifact_lineage.py`).
- [x] Remaining uncertainties, data rights, portability constraints, missing gates, and reproducibility limits are stated plainly.
- [x] Tracking issues close only with linked objective evidence or an explicit not-applicable / scope-cut decision.

### 2B. Scientific or platform code-change DoD

- [x] Original regression test failed for the expected reason (RED) and passed with the exact same assertion after the smallest fix (GREEN).
- [x] Applicable gates are selected by change impact: FAST (`make verify-fast`), FAULTS (`make verify-faults`), TOOLS/TYPES (`make verify-tools`, `make verify-types`), focused `mutmut` on modified/new L1-L4 modules, slide layout checks (`make verify-slides`), and platform checks (`ci/platform`).
- [x] When `SCIENTIFIC_FINGERPRINT` or any published figure changes, affected archives are replayed rather than hand-restamped; untouched sealed artifacts remain intact.
- [x] Continuous Publication Maintenance check (Section 6 below) is executed: paper and slides are updated together or a justified no-change outcome is recorded.
- [x] Skipped/not-applicable checks and residual risks are disclosed; green CI alone never closes an open scientific question.

### 2C. Ready-to-Done walkthrough examples (#109)

1. **Scientific regression example (split stratification bug):**
   - *DoR:* Fix `src/etl_benchmark/split.py` when a rare class has fewer observations than folds; minimal test `tests/test_split.py::test_rare_class_fails_closed` on 20 synthetic rows; touches `SCIENTIFIC_FINGERPRINT`.
   - *Execution & DoD:* Confirm RED on `pytest tests/test_split.py -k rare_class`, apply minimal fix, confirm GREEN, run `make verify-fast`, `make verify-faults`, focused/full `mutmut` on `split.py` (`>= 98%` L4), and because `SCIENTIFIC_FINGERPRINT` changed, replay affected benchmark runs and regenerate tables via `verification/archive_evidence.py` rather than editing sealed JSONs.
2. **New exploratory experiment / platform module example (Corpus v2 multimodal fusion, #180):**
   - *DoR:* Compare five strictly isolated modality configurations on synthetic Corpus v2 without touching benchmark data (`SCIENTIFIC_FINGERPRINT` unchanged); leakage audit must pass all eight classes; test-first isolation tests on `scale=1` synthetic fixtures.
   - *Execution & DoD:* Implement `research/multimodal_fusion.py` (`L2`, threshold `90%`), pass unit and isolation tests, run focused `mutmut` (`956/1,035 = 92.4%`), archive `fusion_evaluation.json` labelled `exploratory_synthetic`, update `KPI_CATALOG.md`, `CASE_STUDY.md`, `paper/main.tex`, and `slides/`, and confirm both fingerprints remain identical.
3. **Justified test-first exception example:** Pure documentation or LaTeX formatting edits (`docs/`, `paper/main.tex` prose) use validation-first (`ruff`, `latexmk`, `test_manuscript_claims.py`, `check_output_voice.py`) with no artificial RED test.

## 3. Audited verification-layer matrix and actual outcomes (#110)

Every row below was audited directly against live repository configuration (`Makefile`, `.github/workflows/ci.yml`, `verification/claims.json`, `docs/thesis-remediation/evidence/l4-campaign-2026-11-13/final-measurement.json`, and focused mutation records). Historical runs are dated and bound to their exact commits; they are never presented as measurements of the current HEAD.

| Risk / Layer | Command / Control | Scope Covered | Latest Audited Evidence (Commit / Run) | What It Establishes | What It Does NOT Establish / Absent Coverage |
| --- | --- | --- | --- | --- | --- |
| **FAST** (unit, contract, property, schema, coverage) | `make verify-fast` (`ci/test`) | `src/etl_benchmark/`, `experiments/`, `tests/` (offline) | Historical archived run `local-d4304c5` / `f2c64411`: **1,292 tests**, **1,790/1,790** lines (100%), **350/350** branches (100%); live `ci/test` passing on every PR to `main` | Deterministic contracts, partition isolation, score orientation, adverse-schema handling, and archive-to-paper table alignment | Scientific truth of hypotheses, generalization to unseen populations, or real-data execution |
| **PREPROCESSING** (exploratory pool train-only) | `make verify-preprocessing` | `research/pool_preprocessing.py`, `research/pool_train_only.py` | 100% line/branch coverage + 3 synthetic leakage faults caught in temporary copies | Train-only schema/statistic fitting on exploratory pool replay modules | Does not retroactively alter historical pool archives |
| **FAULTS** (deliberate scientific defects) | `make verify-faults` (`ci/faults`) | Temporary copy of scientific pipeline (`tests/test_fault_matrix.py`) | **23 / 23** deliberate scientific defects caught (`claims.json`, verified in `ci/faults` on every PR) | Named regression tests fail when 23 high-impact leakage, alignment, or metric bugs are injected | Exhaustive absence of unmodelled statistical or methodological errors |
| **DEEP (historical global 95% gate)** | `make verify-deep` | Historical core (`src/etl_benchmark/`, `experiments/`) | Historical run `local-d4304c5`: **4,980 / 5,102** killed (**97.61%** total; **1,927 / 2,014 = 95.68%** scientific computation; **122** survivors counted as failures) | High fault sensitivity of the core test suite on the archived scientific codebase | Proof that all 122 survivors are equivalent, or zero bugs in untested paths |
| **DEEP (prospective risk-tiered L1-L4 campaign)** | `verification/mutation_policy.py` + `tests/test_l4_campaign_record.py` | `src/`, `experiments/`, `verification/`, `research/` (L1 80%, L2 90%, L3 95%, L4 98%) | Base record `l4-campaign-2026-11-13` (82 units: L4 100% pass, L3 100% pass, L2 100% pass) + **91/91** current supplementary focused records (100% live `source_sha256` match, every unit `>=` tier threshold; timeouts conservatively counted as survived) | Explicit per-module risk classification, fail-closed unknown-module rejection, and fresh hash-bound mutation sensitivity | Supplementary focused runs are local development evidence, not an attested controller campaign |
| **REAL** (real dataset checksums & invariants) | `make verify-real` | `creditcard.csv`, `cardio.csv`, `water_quality.csv` | Historical local run `f2c64411` (`3` real-data tests) & CI run `39112662862` (public verified downloads) | Exact SHA-256 dataset identity, row counts, and label structure on the 3 worked datasets | Not run on hosted PR CI without downloaded real files; does not verify the 235 frozen registry v2 groups |
| **TOOLS / TYPES** | `make verify-tools`, `make verify-types` | `verification/` (100% line/branch), `mypy` against `typing_baseline.txt` | `claims.json`: **1,053/1,053** verifier lines, **312/312** branches (100%); `verification/` 0 mypy errors; live `ci/test` green | Verifier scripts themselves are tested and statically typed without regressions | Does not guarantee bug-free third-party libraries (`scikit-learn`, `pyod`, `torch`) |
| **REPRODUCTION** | `make verify-reproduce` | `cardio` archive, same-env, locked-env, version-sensitivity | `verification/reproduce.py` + `verification/environment/` conda/pip hash locks | Bounded numerical/statistical/artifact replay under pinned environment | Universal cross-OS/cross-hardware bit identity (zlib/BLAS/OpenMP differences remain disclosed) |
| **PLATFORM & SLIDES** | `ci/platform`, `make verify-slides` | Docker compose/configs, platform tests, 7-font Chromium layout probe (`slides/check_layout.py`) | `ci/platform` & `ci/slides` green on every PR; live 11-step Docker E2E archived (`observability-e2e-2026-11-29/`) | Valid compose specs, zero slide text overlap/overflow/small-text across 7 font configs, real local stack wiring | Hosted CI cannot spin up the full local Docker observability stack; Spark JMX & standalone Postgres exporter remain outside stack |

**Explicitly absent / unmeasured coverage:**
- No scientific benchmark detector execution on the 235 acquired Dataset Registry v2 groups (`0 / 235` executed; experiment freeze active).
- No independent human third-party statistical review (`#153`) or independent release attestation (`#84`).
- No production real-world operational telemetry (`operational_corpus.py`, `operational_nlp.py`, and `multimodal_fusion.py` are strictly synthetic exploratory evaluations).

## 4. Evidence lineage, certification semantics, and trust boundaries (#111)

### 4A. End-to-end provenance chain

Every published number traces deterministically through seven links:

`Manuscript / Slide Claim` -> `Shared Facts & Tables (research/publication_facts.py, paper_tables.py)` -> `Archived Raw Run (verification/evidence/*.csv, *.json)` -> `Dated Protocol & Seeds` -> `Dataset / Corpus Manifest (SHA-256)` -> `Code & Environment Revision (SCIENTIFIC_FINGERPRINT / MEASUREMENT_FINGERPRINT, verification/environment/)` -> `Signed/Archived Evidence Manifest (verification/evidence/manifest.json)`

### 4B. Fail-closed release certification verdicts (`verification/release.py` & `release_policy.json`)

Verdicts are computed strictly from raw evidence payloads and hashes, never from summary strings or green CI badges:

| Verdict | Exact Condition | Required / Optional / Deferred Controls |
| --- | --- | --- |
| **`CERTIFIED`** | Every required check (`fast`, `deep`, `faults`, `real`, `tools`, `types`, `reproduction`) is present, matches the target `SCIENTIFIC_FINGERPRINT`, satisfies its raw numerical threshold (e.g., 100% FAST line/branch, 23/23 FAULTS, tier-passing DEEP with 0 unresolved mutants), and passes manifest integrity. | Required: `fast`, `deep`, `faults`, `real`, `tools`, `types`, `reproduction`. Optional/non-blocking: `version_sensitivity`, local `scaling`. Deferred/external: independent third-party attestation (`#84`). |
| **`INCOMPLETE`** | One or more required evidence artifacts are absent, a mutation campaign was interrupted (unchecked/timed-out mutants remain unresolved), or required real-data / locked-environment checks were skipped (`NOT_RUN`). | Never promoted to `CERTIFIED` even when all executed checks pass. |
| **`REJECTED`** | Any required threshold fails, a `SCIENTIFIC_FINGERPRINT` mismatch exists between code and archived results, a dataset or evidence SHA-256 differs, or a deliberate fault escapes detection. | Blocks release certification until the root cause is fixed and affected runs are cleanly replayed. |

### 4C. Fingerprint semantics and trust boundaries

- **`SCIENTIFIC_FINGERPRINT` (recipe 2):** Hashes `src/etl_benchmark/**`, `experiments/*.py`, `environment.yml`, and `[project]` in `pyproject.toml`. Current verified baseline: `00bc79c11881ea6d3ed811e632e39b1adeda2aed2be6d9ba1a464b1a9bf15d61`. Any change invalidates prior sealed benchmark results and requires lawful replay (never manual restamping).
- **`MEASUREMENT_FINGERPRINT` (recipe 1):** Hashes timing/scaling instrumentation (`verification/scaling.py`, etc.). Current verified baseline: `9cd603c619d15e17d3cbd9d14986b6f62bdb5611a5ba78fbd4d10ae8f4d7285d`.
- **Non-scientific edits:** Platform engineering (`platform/`, `research/` synthetic AIOps, `docs/`, `paper/`, `slides/`) intentionally sit outside `SCIENTIFIC_FINGERPRINT` (ADR-0001) so engineering and editorial iterations never corrupt or restamp frozen scientific archives.
- **Local REAL vs. Hosted CI vs. Independent Attestation:** Local runs (`local-d4304c5`, `f2c64411`) execute against local private/downloaded datasets on the author's workstation; hosted GitHub Actions CI (`ci/test`, `ci/faults`, `ci/platform`, `ci/slides`) runs on ephemeral `ubuntu-latest` runners without proprietary real files (except allowlisted public-download REAL workflows such as historical run `39112662862`). Neither local nor author-triggered CI constitutes independent third-party attestation (`#84`), which remains explicitly open.
- **Reader reproduction path:** (1) Create the pinned environment (`conda env create -f environment.yml` or install from `verification/environment/`), (2) verify offline gates (`make verify-fast verify-faults verify-tools verify-types verify-slides`), (3) verify fingerprint and archive lineage (`python -m verification.claims check --structure-only` and `pytest tests/test_artifact_lineage.py tests/test_publication_tables.py`), and (4) optionally download the three benchmark CSVs per `data/README.md` to run `make verify-real` and `make verify-reproduce`.

## 5. IMRaD integration (#112)

The governance, verification-layer, and provenance summaries above are integrated into `paper/main.tex` without expanding the central research questions (RQ1-RQ4):

| Manuscript Location | Integrated Content | Presentation Boundary |
| --- | --- | --- |
| **Methods: Verification and reproducibility** | Concise statement of experiment vs. code-change DoR/DoD, prospective protocols, risk-tiered verification gates, fingerprint isolation, and claim-to-evidence linkage | Compact methodological subsection; detector comparison remains the primary contribution |
| **Appendix A: Verification design & lineage** | Ready -> Implement/Run -> Checks -> Evidence -> Done -> Report lifecycle, audited test-layer matrix, certification verdicts, and trust boundaries | Detailed operational commands stay in `verification/` and this document |
| **Appendix B: Verification outcomes & mutation summary** | Exact dated historical metrics (`local-d4304c5` / `f2c64411`, `l4-campaign-2026-11-13`) and current supplementary focused records with explicit denominators, survivors, and absent coverage | Historical evidence is never relabelled as current-HEAD attestation |
| **Discussion / Limitations** | Explicit boundary between code verification (`CERTIFIED` local software evidence) and statistical validity, source dependence, and missing independent attestation | Zero unmeasured claims of governance effectiveness |

## 6. Continuous Publication Maintenance Policy (Paper, Slides, and Website)

Academic paper, defense presentation, and interactive thesis website maintenance are part of the normal engineering and research workflow rather than an end-of-project scramble. Every pull request that changes scientific results, platform architecture, observability evidence, AIOps evaluations, readiness counts, or governance status must:

1. **Recompute shared facts and public exports:** Verify `research/publication_facts.py`, `research/kpi_catalog.py`, and `research/site_export.py` reflect any new committed evidence JSONs without hand-typed numbers (`make export-site-data` updates `site/public/data/` and `site/public/media/` with fail-closed `assert_public_safe()` checks).
2. **Evaluate paper, slides, and website together:** Update `paper/main.tex`, `paper/make_figures.py` (when figures change), `slides/deck_*.py`, `site/public/data/*.json`, and `docs/portfolio/CASE_STUDY.md` in the same delivery, or record an explicit justified no-change note in the PR description when an artifact is genuinely unaffected.
3. **Rebuild and verify before merge:**
   - Rebuild PDFs and static site (`latexmk -pdf paper/main.tex` -> `python verification/archive_evidence.py --manifest-only` when `paper/` changes; `python slides/build_deck.py` + `make verify-slides` when `slides/` changes; `make verify-site` whenever exported evidence or `site/` changes).
   - Run automated publication guards (`pytest tests/test_publication_tables.py tests/test_manuscript_claims.py tests/test_artifact_lineage.py research/tests/test_paper_tables.py research/tests/test_site_export.py slides/tests/test_deck.py`).
   - Run visual spot checks on modified manuscript pages, slides, and website routes across desktop/mobile light and dark themes.
4. **Preserve scientific freeze:** Never run benchmark detectors, modify registered seeds/partitions/digests, or restamp historical results to satisfy an editorial or website update.

## Crosswalk to the established roadmap

- T336-T366 and [#100](https://github.com/theobigand/etl-anomaly-benchmark/issues/100): provenance, dataset manifests, locks, tests, reproduction, integrity, and release governance.
- T357-T360: never equate coverage with scientific validity; preserve preregistration and exploratory addenda.
- T398-T415 and [#103](https://github.com/theobigand/etl-anomaly-benchmark/issues/103): acceptance evidence, quality-gate coordination, and claim-to-evidence matrix.
- [#99](https://github.com/theobigand/etl-anomaly-benchmark/issues/99) and [#101](https://github.com/theobigand/etl-anomaly-benchmark/issues/101): IMRaD synthesis, bibliography, data governance, and submission quality.
- [#82](https://github.com/theobigand/etl-anomaly-benchmark/issues/82), [#83](https://github.com/theobigand/etl-anomaly-benchmark/issues/83), [#84](https://github.com/theobigand/etl-anomaly-benchmark/issues/84): archived fingerprint replay, statistical-source concerns, and independent release attestation.
