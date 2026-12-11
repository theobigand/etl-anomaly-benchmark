# Sample verification of ticked-but-unverified tasks (2026-12-11)

Purpose: first step of issue R-02. A ticked task is IMPLEMENTED_UNVERIFIED when its section cites no evidence for it or cites a path that no longer
exists. This sample checks whether the claimed behaviour is present in the repository. It checks presence of code, tests or records, not
scientific correctness, and it is not independent review.

Method: tasks with status IMPLEMENTED_UNVERIFIED were stratified by volume; two per volume (one for volume 12) were drawn with `random.seed(20261211)`: 25 tasks drawn;
the 12 below were checked with a targeted search of code, tests and records. The other 13 drawn tasks were not checked and stay unverified.

| Task | Claim | Finding |
|---|---|---|
| T010 | LSTM and drift pilots stay outside the registry | Evidence paragraph (vol. 01, 2026-11-19) exists; matrix parser did not read "Evidence (date)" paragraphs, fixed |
| T031 | 2025 enterprise-ETL reference verified | `verification/references.md` records the full-text read and the scope limit |
| T055 | Neural convergence checks | `tests/test_neural_convergence_audit.py`, `tests/test_neural_budget_probe.py` |
| T062 | Preprocessing fitted on training data only | `tests/test_pool_preprocessing.py`, `tests/test_pool_preprocessing_faults.py` |
| T154 | Recall across several alert budgets | `research/alert_budget.py` `BUDGETS = (0.5, 1, 2, 5, 10)%` |
| T165 | Ranking separated from thresholded metrics | `METRIC_DEFINITIONS_2026-11-03.md` |
| T230 | Several fault severities | severity handling in `research/injection.py`; severity arms in the studies |
| T264 | Non-preregistered work marked exploratory | `verification/studies/exploratory_*` records |
| T285 | Fit time separate from scoring time | `fit_s` in `src/etl_benchmark/pipeline.py`, carried into `research/pool_full.py` |
| T352 | Injection-generator validation tests | `tests/test_injection*.py` (eight files) |
| T422 | Contaminated-reference arm | `contaminated` parameter in `research/pipeline_batch.py` |
| T421 | Label-free alert budget for batches, false alerts per clean batch | not located by search: stays unverified |

Result: 11 of 12 present; 1 not located. After the parser fix the matrix reports 103 completed and 167 unverified (133 without a pointer, 34 with a missing path).
Remaining R-02 work: the other 155 unverified tasks, and the 34 missing paths (they cite files removed by the December manuscript reconstruction, for example
`paper/make_figures.py` and `slides/deck_c.py`; each needs a current pointer or a reopen).
