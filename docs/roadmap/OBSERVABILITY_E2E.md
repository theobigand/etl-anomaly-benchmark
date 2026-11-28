# End-to-end signal path of the synthetic pipeline (#164)

`platform/e2e_check.sh` starts the `mlops`, `orchestration` and `observability` services (MLflow, Airflow, Prometheus,
Loki, Tempo, Alloy, Grafana), builds a small image with pinned DuckDB, PyArrow, dbt-core, dbt-duckdb and the OpenTelemetry
distribution, runs `research/elt_pipeline.py` in a container on the same network and reads the result back through the
backends' own APIs. It removes everything, volumes included. Synthetic data only; no benchmark view, no detector.

| Component | Logs | Traces | Metrics | Correlation |
|---|---|---|---|---|
| ELT pipeline (`elt_pipeline`, DuckDB stage) | JSON file tailed by Alloy into Loki, found by `pipeline_run_id` | spans `elt_pipeline.run` and `.elt` in Tempo through Alloy (OTLP) | `etl_pipeline_runs_total`, `etl_stage_failures_total`, `etl_stage_retries_total`, `etl_stage_duration_seconds`, `etl_rows_processed_total` in Prometheus through Alloy (OTLP) | `pipeline_run_id`, `dag_run_id`, `trace_id` on every event |
| dbt stage (`dbt_runner`) | same file, stage events; dbt's own log file is not forwarded | span `elt_pipeline.dbt` | `etl_dbt_nodes_total` by status and `etl_dbt_node_duration_seconds` by resource type and status, taken from dbt's own `run_results.json` (execution time of every model and test), plus the stage metrics above | same identifiers; the dbt invocation id is in the run record |
| MLflow | tags on the run | not instrumented | stage durations and node count as run metrics | the run carries `etl.trace_id` and `etl.pipeline_run_id`, the link row ties them |
| Airflow (orchestrator) | task states, attempts and task logs read through its API; the pipeline task writes its JSON log to the volume Alloy tails | the pipeline's spans, one trace per task attempt | the pipeline's metrics and Airflow's own metrics (scheduler heartbeat, task instances, DAG runs, DAG processing; `AIRFLOW__METRICS__OTEL_*`) in Prometheus | the DAG run id comes from Airflow's own task environment (`AIRFLOW_CTX_DAG_RUN_ID`), is adopted by the pipeline and appears in Loki, MLflow tags and the link table |
| Grafana | dashboards query Loki; log lines open their trace | traces open their log lines (trace id in Loki structured metadata) | dashboards query Prometheus | provisioned from files: 3 data sources, 3 dashboards (`pipeline-overview`, `pipeline-reliability`, `data-observability`), 2 alert rules with a webhook contact point; runbooks in `RUNBOOKS.md` |
| Prometheus | | | holds the pipeline metrics, read back by instant queries | labels are bounded words only: outcome, failure class, stage, node status; no run, trace or dataset identifier |
| Spark, PostgreSQL, Great Expectations | not integrated | not integrated | not integrated | |

## Scenarios checked (2026-11-28, all passed)

1. Success: one trace of three spans in Tempo, the lifecycle events in Loki with the trace id and the DAG run id, and an
   MLflow run `FINISHED` carrying the same trace id and pipeline run id.
2. Failure: dbt cannot be started, so the run exits 75 (infrastructure, not transient); Loki shows `run.failed` with its
   failure class, Tempo shows the stage span with an error status and the MLflow run ends `FAILED`.
3. Airflow (`platform/dags/elt_pipeline.py`, run by the real scheduler of the `orchestration` profile with an image that holds the ELT and dbt environments apart from Airflow's): a `real` run succeeds in order with one attempt and its trace, events, MLflow run and metric are found under the DAG run id; a `flaky` run fails its first task attempt, Airflow retries it and the DAG run recovers, Loki shows `run.started, run.failed, run.started, run.completed` and MLflow keeps one `FAILED` and one `FINISHED` run; a `missing` run (dbt cannot start) fails both attempts, the DAG run fails, the check task is `upstream_failed`, Loki classifies both attempts as infrastructure and MLflow ends both `FAILED`.
4. Metrics (success run, then failure run): the success counter, the 300 rows the ELT stage processed, one duration
   observation per stage and the dbt node counts are read from Prometheus; the failed run adds one failure under its
   failure class and no success.
5. Grafana (#163): the data sources, the three dashboards and the alert rule are provisioned from files; the queries of every stat panel return frames from the live backends and the Loki log panel finds the `run.failed` lines; after the controlled failure the `Pipeline run failed` rule fires and the operations webhook receives it with its severity, dashboard and runbook.
6. Telemetry outage: with Alloy stopped the pipeline still succeeds and exits 0 (tracing is failure-proof, ADR-0009).

## Not demonstrated

dbt's structured log events (only the node results of its `run_results.json` are read and forwarded as metrics; whether
dbt 1.12.7 offers a further supported telemetry interface was not verified), Airflow's traces and logs (only its metrics are forwarded), retention behaviour and a
retry scenario read back from Prometheus (retries are covered by unit tests; the Airflow retry is read from Loki and
MLflow). Spark, PostgreSQL and Great Expectations are not integrated. #164 therefore stays open until its per-tool
capability and gap matrix covers them.
