# Raw outputs of local platform checks (2026-12-06)

Evidence class: local engineering checks on synthetic fixtures, run once on Docker 29.10.1 (macOS, bounded resources). They show that the
platform components run and agree; they are not scientific results.

| File | Command | Result |
|---|---|---|
| `spark_check.out` | `bash platform/spark_check.sh` | exit 0; PySpark 4.3.0 local mode equivalent to the DuckDB reference (`equivalent: true`, one accepted null-ordering difference, tolerances amount 1e-9, orders and units exact) |
| `e2e_check.out` | `bash platform/e2e_check.sh` | exit 0; 11 of 11 observability steps (dbt run, Great Expectations, logs, metrics, traces, collector outage and recovery) |
| `orchestration_check.out` | `bash platform/orchestration_check.sh` | exit 0; synthetic DAG through Airflow with MLflow, states, correlation and failure events seen |

Not covered: a PostgreSQL integrity run is exercised inside the e2e check only; Spark's metrics sink and a PostgreSQL exporter are not
configured (stated in the e2e output). Credentials are generated per run and are not part of the outputs.
