# KPI catalog (#185)

`research/kpi_catalog.py` defines the KPIs of the platform and the project and computes them from committed evidence
files (`python research/kpi_catalog.py [--output kpi.json]`). A ratio always names its denominator; a KPI whose source
does not exist yet is `not available` with the reason, never zero. Nothing here is a scientific result: the values are the
counts and measurements already recorded in the evidence.

| KPI | Unit | Definition | Numerator | Denominator | Value (2026-11-29) |
|---|---|---|---:|---:|---:|
| `aiops.incidents` | not available | no incident catalog (#175); log errors are not independent incidents | | | |
| `aiops.root_cause_precision` | not available | no root-cause evaluation exists (#182) | | | |
| `cost.duckdb_elt_wall_100k_rows` | seconds | median wall time of the DuckDB ELT at 100,000 rows, telemetry off | 0.5691 | none | 0.5691 |
| `cost.spark_mart_wall_100k_rows` | seconds | median wall time of the Spark mart container at 100,000 rows, telemetry off | 4.974 | none | 4.974 |
| `coverage.groups_executable` | ratio | acquired groups that an adapter dry run accepts (not executed) | 47 | 235 | 0.200 |
| `coverage.groups_structurally_compatible` | ratio | acquired groups whose view has the structure of their protocol | 235 | 235 | 1.000 |
| `detectors.cells_scientifically_approved` | ratio | detector-unit cells approved for scientific use | 0 | 88 | 0.000 |
| `detectors.cells_with_a_technical_path` | ratio | detector-unit cells that run (existing adapter or featurizer) | 85 | 88 | 0.966 |
| `execution.groups_executed` | ratio | acquired groups executed under the utilization protocol | 0 | 235 | 0.000 |
| `faults.clusters_outcome_exposed` | ratio | provenance clusters with detector outcomes in earlier studies | 57 | 231 | 0.247 |
| `quality.operational_checks` | not available | no data quality checks recorded over a series of runs | | | |
| `reproducibility.focused_records_current` | ratio | focused measurement records whose source hash is the hash of the source today | 65 | 69 | 0.942 |
| `telemetry.wall_overhead_1k_rows` | percent | wall-time overhead of telemetry on against off at 1,000 rows | 8.23 | none | 8.23 |

## Rules

* **Log errors are not independent incidents.** An incident KPI counts incident identifiers, never log lines; none exists
  until the incident catalog (#175) does, and the two AIOps KPIs above are marked not available for that reason.
* **A coverage figure names its stage.** Acquired, structurally compatible, executable, executed, evaluated and included are
  different counts (`docs/roadmap/ROADMAP.md`); a group that is executable is not executed.
* **The value is today's value.** The table is a snapshot; regenerate it with the command above. A figure moves when its
  evidence moves (for example the reproducibility KPI falls when a module changes without a new focused record).
* **Cost and telemetry KPIs are measurements** on one machine with a stated number of repeats (`BACKEND_BENCHMARK.md`,
  `TELEMETRY_OVERHEAD.md`), not general claims.

The model tests (`research/tests/test_kpi_catalog.py`) check, on fixture evidence, that every ratio is its numerator over
its denominator, that a zero denominator gives no ratio, that every KPI names its unit, definition, numerator, denominator
and source, and that the real repository evidence computes without error.
