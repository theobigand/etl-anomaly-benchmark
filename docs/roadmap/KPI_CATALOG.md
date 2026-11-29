# KPI catalog (#185)

`research/kpi_catalog.py` defines the KPIs of the platform and the project and computes them from committed evidence
files (`python research/kpi_catalog.py [--output kpi.json]`). A ratio always names its denominator; a KPI whose source
does not exist yet is `not available` with the reason, never zero. Nothing here is a scientific result: the values are the
counts and measurements already recorded in the evidence.

| KPI | Unit | Definition | Numerator | Denominator | Value (2026-11-29) |
|---|---|---|---:|---:|---:|
| `aiops.incidents` | ratio | injected incidents of the seeded synthetic collection (every fault kind twice) covered by exactly one record (a log error is not an incident; a pure grouping is required) | 12 | 14 | 0.857 |
| `aiops.root_cause_coverage` | ratio | injected incidents with a diagnosed (not abstained) record; always read with the precision KPI | 12 | 14 | 0.857 |
| `aiops.root_cause_precision` | ratio | diagnosed incident records whose top-ranked cause is the injected cause (a ranked candidate, not a confirmed cause); abstentions are in the coverage KPI | 12 | 12 | 1.000 |
| `aiops.v2_hybrid_false_alert_rate` | percent | false alerts per 100 non-incident test runs (percent) for hybrid calibrated score fusion on Corpus v2 | 56.25 | none | 56.25 |
| `aiops.v2_hybrid_recall` | percent | held-out test recall (percent) of hybrid data+telemetry calibrated score fusion on Corpus v2 | 100 | none | 100 |
| `aiops.v2_nlp_macro_f1` | percent | held-out test macro-F1 (percent) of train-fitted TF-IDF word logistic classifier on Corpus v2 | 49.38 | none | 49.38 |
| `aiops.v2_retrieval_mrr` | percent | mean reciprocal rank (percent) of query-excluded historical incident retrieval on Corpus v2 | 54.18 | none | 54.18 |
| `cost.duckdb_elt_wall_100k_rows` | seconds | median wall time of the DuckDB ELT at 100,000 rows, telemetry off | 0.5691 | none | 0.5691 |
| `cost.spark_mart_wall_100k_rows` | seconds | median wall time of the Spark mart container at 100,000 rows, telemetry off | 4.974 | none | 4.974 |
| `coverage.groups_executable` | ratio | acquired groups that an adapter dry run accepts (not executed) | 47 | 235 | 0.200 |
| `coverage.groups_structurally_compatible` | ratio | acquired groups whose view has the structure of their protocol | 235 | 235 | 1.000 |
| `detectors.cells_scientifically_approved` | ratio | detector-unit cells approved for scientific use | 0 | 88 | 0.000 |
| `detectors.cells_with_a_technical_path` | ratio | detector-unit cells that run (existing adapter or featurizer) | 85 | 88 | 0.966 |
| `execution.groups_executed` | ratio | acquired groups executed under the utilization protocol | 0 | 235 | 0.000 |
| `faults.clusters_outcome_exposed` | ratio | provenance clusters with detector outcomes in earlier studies | 57 | 231 | 0.247 |
| `quality.operational_checks` | not available | no data quality checks recorded over a series of runs | | | |
| `reproducibility.focused_records_current` | ratio | focused measurement records whose source hash is the hash of the source today | 88 | 88 | 1.000 |
| `telemetry.e2e_steps_verified` | ratio | steps of the 11-step live Docker observability demonstration verified with artifacts | 11 | 11 | 1.000 |
| `telemetry.wall_overhead_1k_rows` | percent | wall-time overhead of telemetry on against off at 1,000 rows | 8.23 | none | 8.23 |

## Rules

* **Log errors are not independent incidents.** An incident KPI counts injected incidents and incident records, never log
  lines. The AIOps KPIs are computed from the seeded synthetic collection of `INCIDENT_CATALOG.md` (every fault kind twice, a
  small collection and not real operations); root-cause precision is over diagnosed records and is always read with
  `aiops.root_cause_coverage`, because the slow-run kind has no record and abstentions are not counted as correct.
* **A coverage figure names its stage.** Acquired, structurally compatible, executable, executed, evaluated and included are
  different counts (`docs/roadmap/ROADMAP.md`); a group that is executable is not executed.
* **The value is today's value.** The table is a snapshot; regenerate it with the command above. A figure moves when its
  evidence moves (for example the reproducibility KPI falls when a module changes without a new focused record).
* **Cost and telemetry KPIs are measurements** on one machine with a stated number of repeats (`BACKEND_BENCHMARK.md`,
  `TELEMETRY_OVERHEAD.md`), not general claims.

The model tests (`research/tests/test_kpi_catalog.py`) check, on fixture evidence, that every ratio is its numerator over
its denominator, that a zero denominator gives no ratio, that every KPI names its unit, definition, numerator, denominator
and source, and that the real repository evidence computes without error.
