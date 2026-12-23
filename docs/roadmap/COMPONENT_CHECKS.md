# Per-component checks of the optional services (#187)

Hosted checks run on every pull request (`.github/workflows/ci.yml`); local checks need Docker and are run by hand
before a change that touches the component. Neither starts the whole stack in every job. A check that was skipped for a
missing dependency is not a pass: the hosted `platform` job sets `PLATFORM_REQUIRE=1`, so a missing package is an error.

| Component | Check | Where | What it verifies | Result on 2026-11-28 |
|---|---|---|---|---|
| Scientific code and verifiers | `make verify-fast`, `make verify-tools`, `make verify-types` | hosted jobs `checks`, `fast-shard-N`, `test` ([CI.md](CI.md)) | the routine suite, 100 percent coverage gates, static typing, lint | passes on `main` |
| Scientific fault injection | `make verify-faults` | hosted job `faults` | deliberate defects must fail the suite | passes on `main` |
| Deck | `make verify-slides` | hosted job `slides` | committed deck equals its generator; rendered geometry in 7 font configurations | passes on `main` |
| DuckDB ELT | `make verify-platform` (`test_elt_duckdb.py`) | hosted job `platform` | ELT over Parquet, provenance, schema preservation | passes on `main` |
| dbt | `make verify-platform` (`test_dbt_integration.py`, real dbt 1.12.7) | hosted job `platform` | build and tests on the DuckDB output, lineage, invocation id, faults noticed | passes on `main` |
| PostgreSQL | `make verify-platform` (`test_pg_relational_live.py`, service container) | hosted job `platform` | load with both outcome classes, isolated integrity fault, teardown | in the integration PR #233 |
| Each runtime profile | `platform/smoke.sh <profile>` for `core`, `elt`, `etl`, `aiops`, `relational`, `mlops`, `orchestration`, `observability` | local | the profile starts alone, binds loopback, has memory limits, does its one job and shuts down | all nine passed (2 to 30 s each) |
| OpenTelemetry tracing | `platform/otel_check.sh` | local (one container) | spans, errors and attributes with the real SDK | passed |
| Airflow orchestration | `platform/orchestration_check.sh` | local (Airflow and MLflow) | task states, retries, failure classes and identifiers through the Airflow API | passed (#148) |
| End-to-end signal path | `platform/e2e_check.sh` | local (MLflow, Airflow, Prometheus, Loki, Tempo, Alloy, Grafana) | the pipeline under Airflow: traces in Tempo, logs in Loki, metrics in Prometheus, MLflow runs, Airflow's own metrics, Grafana provisioning, queries and the alert, retry, permanent failure and collector outage | passed on 2026-11-28 |
| Spark and its equivalence with DuckDB | `platform/spark_check.sh` | local (two containers) | the mart on Spark local mode equals the DuckDB mart within the stated tolerances | passed (one accepted ordering difference) |
| Backend measurement | `python research/backend_benchmark.py ...` | local | wall time and peak memory per backend with hardware and telemetry state | recorded in `docs/roadmap/BACKEND_BENCHMARK.md` |

What is not run hosted, and why: the Docker-based scripts need several images and services, take many minutes and would
make every pull request slow without making the scientific checks stronger; they are the evidence for the platform
documents and are rerun when their component changes. No hosted workflow starts the full stack. The mutation campaigns
are not part of these checks; the focused measurements are recorded per module under `docs/thesis-remediation/evidence/`.
