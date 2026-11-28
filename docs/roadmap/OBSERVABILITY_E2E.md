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

## Capabilities and gaps per tool (#164)

Status words: **demonstrated** (read back from the running backends by `platform/e2e_check.sh`), **emitted** (the
module produces the signal in its own reports or events but nothing forwards it to a backend), **available, not
configured** (the tool offers a supported mechanism that this stack does not enable), **not integrated** (nothing
emits it). "Native" means the tool's own telemetry; "wrapper" means the platform's code around the tool.

| Tool | Logs | Metrics | Traces | Propagation of identifiers | Source |
|---|---|---|---|---|---|
| Experimental engine (`unit_runner`) | emitted (events) | not exported | emitted (spans, #161) | events carry the bound identifiers | wrapper |
| DuckDB ELT (`elt_duckdb` in `elt_pipeline`) | demonstrated | demonstrated (stage duration, rows) | demonstrated | demonstrated | wrapper; DuckDB has no telemetry of its own |
| dbt | not forwarded (dbt's own log file) | demonstrated (node duration and count from `run_results.json`) | demonstrated (stage span only) | demonstrated (invocation id in the record, run identifiers in events) | wrapper around the invocation and its native artifacts |
| Airflow | task logs only through its API; pipeline logs demonstrated | demonstrated (native scheduler, task instance and DAG run metrics through its OTel settings) | not forwarded (the pipeline's spans are the pipeline's) | demonstrated (the DAG run id comes from Airflow's task environment) | native metrics, wrapper for the rest |
| MLflow | tags and parameters on the run | stage durations and node count as run metrics | not instrumented | demonstrated (trace id and pipeline run id on the run, link table) | application client |
| Spark (`spark_elt`) | demonstrated (stage events in Loki with the trace id; application id and failure record in files) | demonstrated (run counter, rows of the mart) | demonstrated (span under its own service name) | demonstrated (the event carries the trace id of the Spark trace; the pipeline run id is adopted from `ETL_CORR_*`) | wrapper around the driver; Spark's metrics sinks are available, not configured |
| PostgreSQL (`pg_relational`) | demonstrated (stage events without SQL or values) | demonstrated (rows loaded and rejected, integrity outcome) | demonstrated (experiment and load spans) | demonstrated (events carry the bound identifiers and the trace id) | wrapper; no PostgreSQL exporter in the stack |
| Great Expectations (`ge_validation`) | demonstrated (one event per expectation, failure class `data_quality`) | demonstrated (expectations by type and outcome) | demonstrated (validation span) | demonstrated (events carry the bound identifiers and the trace id) | wrapper |
| Alloy, Loki, Tempo, Prometheus, Grafana | demonstrated (they are the path) | Prometheus holds the series; Grafana queries them | Tempo holds the spans | trace id links log lines and traces both ways | native |

The acceptance of #164 asks for the matrix and a demonstrated correlation for each integrated component. The matrix above is
that record; the correlation is demonstrated for the DuckDB ELT, dbt, Airflow, MLflow, Great Expectations, PostgreSQL and
Spark path. The signals of Spark, PostgreSQL and Great Expectations are those the platform's wrapper emits around them;
Spark's own metrics sinks and a PostgreSQL exporter are available but not configured, and no claim of native tracing is
made where it is not supported or not enabled.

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

7. Components (Great Expectations, PostgreSQL, Spark): the declared contract and the PostgreSQL experiment run in the
   pipeline image under one trace, Spark in its own image with the OpenTelemetry distribution; Loki holds their stage events
   (no expectation of the clean stage failed), Tempo holds the spans (one trace for the first two, the Spark span under its
   own service name), Prometheus holds the passed expectations, the two rows the key rejected, the integrity outcome, the
   Spark run and the rows of its mart, and the Spark event in Loki carries the trace id of the Spark trace in Tempo.

## Not demonstrated

Spark's own metrics sinks and a PostgreSQL exporter (only what the platform's wrappers emit reaches the backends), dbt's
structured log events (only the node results of `run_results.json` are forwarded as metrics; whether dbt 1.12.7 offers a
further supported telemetry interface was not verified), Airflow's traces and logs (only its metrics are forwarded),
retention behaviour, and a retry scenario read back from Prometheus (retries are covered by unit tests; the Airflow retry is
read from Loki and MLflow). The data observability measurements (`docs/roadmap/DATA_OBSERVABILITY.md`) are not yet called
from the pipeline.
