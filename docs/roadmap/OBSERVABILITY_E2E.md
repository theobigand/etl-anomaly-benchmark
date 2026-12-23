# End-to-End Observability Scenario and Signal Path (#164, #167)

`platform/e2e_check.sh` starts the `mlops`, `orchestration`, `relational`, and `observability` profiles (MLflow, Airflow, PostgreSQL, Prometheus, Loki, Tempo, Alloy, Grafana), builds isolated tool images (`etl-e2e-pipeline`, `etl-airflow`, `etl-spark-otel`), runs the full 11-step operational scenario against synthetic data only, captures live authenticated Grafana screenshots in headless Chromium, exports an offline analytical archive, and removes all containers and volumes on exit.

**Scope boundary:** All runs use synthetic operational fixtures only. No acquired benchmark dataset, detector model evaluation, or scientific pilot runs on the platform while the scientific experiment freeze remains active.

## Signal Coverage by Component

| Component | Logs (Loki) | Traces (Tempo) | Metrics (Prometheus) | Correlation & Links |
|---|---|---|---|---|
| DuckDB ELT (`elt_duckdb` via `elt_pipeline`) | Demonstrated (`run.*`, `stage.*` JSON tailed by Alloy) | Demonstrated (`elt_pipeline.run`, `elt_pipeline.elt`) | Demonstrated (`etl_pipeline_runs_total`, `etl_stage_duration_seconds`, `etl_rows_processed_total`) | `pipeline_run_id`, `dag_run_id`, `trace_id` |
| dbt (`dbt_runner`, `dbt_orders`) | Demonstrated (wrapper stage events; dbt native log file not forwarded) | Demonstrated (`elt_pipeline.dbt`) | Demonstrated (`etl_dbt_nodes_total`, `etl_dbt_node_duration_seconds`) | Invocation id + run/trace identifiers |
| Airflow (`elt_pipeline` DAG) | Demonstrated (task logs via API; pipeline logs in Loki) | Demonstrated (one trace per task attempt) | Demonstrated (native `airflow_scheduler_*`, `airflow_ti_*`, `airflow_dagrun_*` via OTel) | `AIRFLOW_CTX_DAG_RUN_ID` adopted into Loki & MLflow |
| Great Expectations (`ge_validation`) | Demonstrated (per-expectation stage events, `data_quality` class) | Demonstrated (`ge_validation.validate`) | Demonstrated (`etl_dq_expectations_total{outcome="passed"}`) | Bound `pipeline_run_id` and `trace_id` |
| PostgreSQL (`pg_relational`) | Demonstrated (stage events without SQL or row values) | Demonstrated (`pg_relational.experiment`, `pg_relational.load`) | Demonstrated (`etl_pg_rows_total`, `etl_pg_integrity_total`) | Bound `pipeline_run_id` and `trace_id` |
| Spark (`spark_elt`) | Demonstrated (`stage.completed` in Loki under `e2e-spark`) | Demonstrated (`etl-spark` service spans) | Demonstrated (`etl_spark_runs_total`, `etl_rows_processed_total{stage="spark"}`) | `ETL_CORR_PIPELINE_RUN_ID` and `trace_id` |
| Data Observability (`data_observability`) | Demonstrated (`raw_drift_drill` `stage.completed` with drift/freshness fields) | Demonstrated (`data_observability.drift_drill`) | Demonstrated (`etl_data_schema_drift`, `etl_data_rows`, `etl_data_freshness`) | Bounded labels only; Grafana panels live |
| Synthetic Detector Contract (`unit_runner`) | Demonstrated (`detector_guard` refusal + `detector_synthetic` completion) | Demonstrated (`detector_contract.drill`, 4 spans) | Wrapper log/trace only; no scientific metric exported | `pipeline_run_id="e2e-detector-synthetic"` + `trace_id` |
| MLflow | Run tags (`etl.trace_id`, `etl.pipeline_run_id`) | Not instrumented natively | Stage durations, dbt counts, data observability scalars | SQLite link table + MLflow tags |
| Alloy, Loki, Tempo, Prometheus, Grafana | Native backend + Alloy file tailing | Native Tempo ingestion | Native Prometheus scrape/OTLP + 3 dashboards + 2 alert rules | Bidirectional Loki-to-Tempo links verified |

## PostgreSQL metrics, signal consumers and investigation (2026-12-22, #349)

Alloy's built-in exporter collects PostgreSQL metrics; no second collector was added. Checked live with the
`observability` and `relational` profiles: `pg_up` and `pg_replication_slots_pg_wal_lsn_diff` reach Prometheus, the
"Replication slot retains write-ahead log" alert fired with about 300 MB retained by an unread slot and returned to
normal after the slot caught up. `e2e_check.sh` passed all eleven steps again with the exporter configured; the check queries the dashboard stat
panels, including "Spark job runs", through Grafana.

| Signal | Used by |
|---|---|
| Run, stage, retry and row metrics | pipeline dashboards, "Pipeline run failed" and "Stage retried" alerts |
| Structured logs | failure panel, incident grouping, investigation by `pipeline_run_id` |
| Traces | opened from a log line and back |
| Data quality and drift metrics | data observability dashboard |
| Job attempts and events | warehouse marts, job reliability dashboard, error budget alert |
| PostgreSQL up and slot retention | pipeline reliability panels and the slot alert |

To investigate a failed job: read its attempts in `mart_job_reliability` or the job ledger; take its `pipeline_run_id`;
query Loki for that id; open the trace from the failing line; read the run and stage metrics around that time; check the
data quality panel and `mart_scn_failure` for the recovery. The job-record part of this path (ledger to warehouse to id)
is covered by tests, not by the live check.

The added exporter's load on the server was not measured; instrumentation overhead of the pipeline is in
[TELEMETRY_OVERHEAD](TELEMETRY_OVERHEAD.md). Cost measurements run without instrumentation: the comparison
containers have no telemetry endpoint or environment.

## Complete 11-Step Scenario Verification (2026-11-29)

Evidence artifact: `docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json`.

| Step | Stage / Capability | Verified Live Behavior (Real Docker Services, Synthetic Data Only) |
|---|---|---|
| 1 | Orchestrated execution | Airflow scheduler executed `elt_pipeline` DAG across `real` (1 attempt, success), `flaky` (failed attempt 1, retried, recovered on attempt 2), and `missing` (2 failed attempts, `check_artifacts` marked `upstream_failed`). |
| 2 | Ingestion & data validation | `elt_duckdb` staged synthetic Parquet orders (300 rows) and `ge_validation` evaluated the declared GX contract (`>= 5` passed expectations in Prometheus, `ge.*` stage events in Loki, zero failures on clean input). |
| 3 | Multi-backend transformation & relational load | DuckDB ELT, `dbt_orders` (`33` passed dbt nodes across runs), Spark (`spark_elt` mart under `etl-spark` service), and PostgreSQL (`pg_relational` foreign-key rejection of 2 orphan rows and `key_refused` integrity check) all ran in their respective roles. |
| 4 | Controlled fault injection | Triggered permanent infrastructure failure (missing dbt binary, exit `75`), transient Airflow retryable fault, positive schema drift (`unexpected_extra_col`: `0.0 -> 1.0`) with stale freshness (`91,503,613 s`), and synthetic detector non-synthetic origin refusal (`unit_runner.Refused`). |
| 5 | Structured logs in Loki | Queried Loki by `pipeline_run_id` and verified `run.started`, `stage.started`, `stage.failed`, `stage.completed`, `run.failed`, and `run.completed` JSON events carrying `trace_id`, `dag_run_id`, and `failure_class`, with redaction active. |
| 6 | Distributed traces in Tempo | Queried Tempo by `trace_id` and verified parent/child span trees for successful runs (3 spans), failed runs (`elt_pipeline.dbt` with `STATUS_CODE_ERROR`), GX+PostgreSQL (`>= 4` spans), Spark (`etl-spark`), and the synthetic detector drill (`4` spans, `trace_id: f3cdcaf08b640078bc4baa213f96239d`). |
| 7 | Operational metrics in Prometheus | Verified `etl_pipeline_runs_total`, `etl_stage_duration_seconds_count`, `etl_rows_processed_total`, `etl_dbt_nodes_total`, `etl_dbt_node_duration_seconds_count`, `etl_dq_expectations_total`, `etl_data_schema_drift`, `etl_data_rows`, `etl_data_freshness`, `etl_pg_rows_total`, `etl_pg_integrity_total`, `etl_spark_runs_total`, and native `airflow_*` series. |
| 8 | Operational alerting in Grafana | Confirmed `Pipeline run failed` alert rule transitioned to `firing` after the controlled failure and delivered the webhook payload carrying `severity: critical`, `dashboard: pipeline-reliability`, and `runbook: docs/roadmap/RUNBOOKS.md#pipeline-run-failed`. Operational alert only; never scientific detector quality. |
| 9 | Cross-signal investigation & browser UI verification | Verified Grafana derived-field Loki-to-Tempo and Tempo-to-Loki links, traced `e2e-fail` from `stage.failed` -> Tempo `elt_pipeline.dbt` error span -> exact `FAILED` MLflow run, queried all 16 live stat panels across all 3 dashboards through `/api/ds/query`, and rendered all 3 dashboards in headless Chromium (`1440x900`). |
| 10 | Runbook recovery & idempotency | Verified Airflow flaky retry recovery (`FAILED` followed by `FINISHED` in MLflow without hiding the failed attempt), Alloy collector outage resilience (pipeline exited `0` with Alloy stopped) followed by Alloy restart and resumed log/trace delivery (`trace_id: 766352a68a8e57f07a68e29208a638cf`, `3` spans), and atomic DuckDB/PostgreSQL idempotency. |
| 11 | Analytical archive & offline readback | Exported Loki, Tempo, and Prometheus signals into `telemetry_archive`, verified SHA-256 digests and schemas with zero drops/truncation, exported point-in-time `operational_features` CSV offline, and confirmed clean teardown (`docker compose down -v`, zero leftover containers). |

## Live Browser Evidence (`1440x900`, Grafana `13.3.2`)

Captured during the 2026-11-29 live run (`docs/thesis-remediation/evidence/observability-e2e-2026-11-29/screenshots/provenance.json`):

- `grafana_pipeline_overview.png` (`93,568` bytes): live runs ended (`7`), successful (`3`), failed (`4`), rows processed (`904`), stage durations, and correlated Loki `run.failed` event.
- `grafana_pipeline_reliability_alerting.png` (`91,665` bytes): failed runs by class (`infrastructure`, `processing`), failed stage attempts (`4`), stack up (`1`), and Loki failure event with trace ID.
- `grafana_data_observability.png` (`68,745` bytes): `33` dbt nodes passed, `5` GX expectations passed, `1` positive schema drift column, `4` stage row observations, and `37.8 weeks` mean observed freshness on the synthetic fixture.

## Remaining Explicit Limitations

- Spark's native metrics sink is not configured: its jobs are too short to be scraped, so their counts and durations are exported over OTLP, and no scenario run uses Spark since the [engine comparison](ENGINE_COMPARISON.md).
- dbt's native text log file is not shipped to Loki; structured stage events and `run_results.json` node metrics are exported instead.
- All runs execute on synthetic data on a single local Docker host; real production retention tuning and multi-node scaling are outside thesis scope.

## Follow-up checks (2026-12-23, #349)

* **Investigation path, live** (`E2E_ONLY=investigation bash platform/e2e_check.sh`): job record, warehouse job
  telemetry, the pipeline's log line, one trace holding the job and pipeline spans, the Prometheus counter, data-quality
  failures, the diagnosed incident and its recovery. It found two defects, now fixed: job outcome events carried no
  trace id, and a child process started a new trace instead of joining its parent's.
* **Replication slot alert:** fired 91 s after about 400 MB were retained, and returned to inactive 60 s after the slot
  was dropped. The compose PostgreSQL now runs with `wal_level=logical`, without which no slot could be created there.
* **Exporter overhead:** five alternated 60 s `pgbench` runs with Alloy running and stopped gave median 7,711 and 8,320
  transactions per second; paired differences ran from -19 % to +16 %. The exporter's cost is not distinguishable from
  this noise on a laptop. Alloy used 79 MiB of memory.
* **Native Spark metrics:** not adopted. Scenario Spark jobs last seconds, fewer than one scrape interval, and no
  scenario or consumer needs executor-level figures; the wrapper's run counts and durations stay. Revisit for a
  long-running Spark job.
