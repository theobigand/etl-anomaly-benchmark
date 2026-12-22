# Operational Alert and Platform Runbooks (#163, #167)

The operational alerts are provisioned from `platform/config/grafana/provisioning/alerting/alerting.yaml` and evaluated by Grafana every 10 seconds over Prometheus pipeline metrics. They enforce **operational thresholds only**: no alert reads a benchmark detector score, ground-truth label, or scientific result. Short-lived task counters remain visible in Prometheus for roughly five minutes after export, so alerts clear automatically when no new failure occurs.

## Alert Runbooks

### Pipeline run failed

| Item | Value |
|---|---|
| Condition | `sum(etl_pipeline_runs_total{outcome="failure"}) > 0` |
| Severity | critical |
| Interval | 10 s, fires immediately (`for: 0s`) |
| Action | `operations-webhook` receives alert payload; open `pipeline-reliability` dashboard |
| Dashboard | `pipeline-reliability` (failed runs by class, Loki failure lines with Tempo trace links) |

**Diagnosis and recovery:** Inspect the `run.failed` log line (`failure_class`, `transient`, `pipeline_run_id`, `trace_id`) and jump to its trace in Tempo via Grafana's derived field. Follow the area-specific runbook below according to `failure_class` (`infrastructure` = exit `75`, `data_quality` = exit `65`, `processing` = exit `1`, `unexpected` = exit `70`). A retried Airflow task preserves one `FAILED` MLflow run per failed attempt and one `FINISHED` run after recovery.

### Stage retried

| Item | Value |
|---|---|
| Condition | `sum(etl_stage_retries_total) > 0` |
| Severity | warning |
| Interval | 10 s, fires immediately |
| Action | `operations-webhook` receives alert payload; open `pipeline-reliability` dashboard |
| Dashboard | `pipeline-reliability` (failed attempts and retries by stage) |

**Diagnosis and recovery:** A transient failure was absorbed by the bounded retry policy. No manual rerun is required if the run subsequently completed. If retries recur, inspect host memory, service restarts, or upstream latency before the retry budget is exhausted.

---

### Replication slot retains write-ahead log

1. Read the slot name from the alert and the retained bytes on the Pipeline Reliability dashboard.
2. Check that its consumer runs (`research/connector_postgres.py`); a capture run confirms what it applied.
3. If nothing will consume the slot, `select pg_drop_replication_slot('<name>')`. The server then recycles the log.

## Complete Operational Runbook Index (All 11 Platform Areas, #167)

Every runbook below is grounded in live or automated verification evidence. Where an area involves the frozen scientific benchmark, the runbook documents the verified synthetic integration contract and states the freeze boundary explicitly.

| # | Area | Primary Signals | Verification Evidence |
|---|---|---|---|
| 1 | Ingestion (ELT) | Exit `75`/`1`, `stage.failed` (`elt`), `etl_rows_processed_total` | `test_elt_duckdb.py`, `platform/e2e_check.sh` |
| 2 | Transformation & data quality | Exit `65`, `stage.failed` (`ge.*`, `dbt`), `etl_dq_expectations_total` | `test_dbt_integration.py`, `test_ge_validation.py`, `test_pipeline_faults.py`, `platform/e2e_check.sh` |
| 3 | Relational loading (PostgreSQL) | `etl_pg_rows_total{outcome="rejected"}`, `etl_pg_integrity_total` | `test_pg_relational_live.py`, `platform/e2e_check.sh` |
| 4 | Schema mismatch | `etl_data_schema_drift` (`> 0`), Grafana `data-observability` panel, MLflow `data_schema_drift` | `test_data_observability.py`, live positive drift drill (`0.0 -> 1.0`) in `platform/e2e_check.sh` |
| 5 | Airflow orchestration | Airflow task states (`failed`, `upstream_failed`), native `airflow_ti_*` metrics, Loki `dag_run_id` | `platform/orchestration_check.sh`, `platform/e2e_check.sh` |
| 6 | Spark batch execution | `spark_failure.json`, `etl_spark_runs_total`, Tempo `etl-spark` spans | `platform/spark_check.sh`, `test_spark_elt.py`, `platform/e2e_check.sh` |
| 7 | dbt execution | `dbt_run.json`, `etl_dbt_nodes_total`, `etl_dbt_node_duration_seconds`, Tempo `elt_pipeline.dbt` | `test_dbt_integration.py`, `platform/e2e_check.sh` |
| 8 | Detector execution (synthetic contract) | `unit_runner.Refused`, `stage.failed` (`detector_guard`), Tempo `detector_contract.drill` | `test_unit_runner.py`, `test_unit_scoring.py`, live synthetic drill in `platform/e2e_check.sh` (benchmark frozen) |
| 9 | Freshness violations | `etl_data_freshness`, Grafana `Mean observed freshness` panel, MLflow `data_freshness_s` | `test_data_observability.py`, live stale freshness drill (`91,503,613 s`) in `platform/e2e_check.sh` |
| 10 | Telemetry exporter / collector (Alloy) | Missing Loki/Tempo/Prometheus series while pipeline exit code is `0` | Outage + Alloy restart recovery drill in `platform/e2e_check.sh` |
| 11 | Resource exhaustion & memory limits | Container OOM kill (`137`), slow stage durations, Docker VM cap (`7.7-8.3 GiB`) | `docs/roadmap/BACKEND_BENCHMARK.md`, `docs/roadmap/TELEMETRY_OVERHEAD.md`, `platform/compose.yaml` |

### 1. Ingestion (DuckDB ELT)
*Symptoms:* Exit `75` (`duckdb` missing) or exit `1` (`processing`, transformation error); `stage.failed` for stage `elt` in Loki.
*Diagnosis:* Check exit code and Loki `exception` field. Protected directories (`verification/evidence`, `experiments/results`, `docs/thesis-remediation/evidence`) are refused before writing.
*Recovery & idempotency:* `elt_duckdb` writes to a sibling temporary directory and renames atomically. Failed runs leave no partial destination directory; fix the environment or output path and rerun safely without creating duplicates.

### 2. Transformation and Data Quality
*Symptoms:* Exit `65` (`data_quality`) from dbt tests or GX validation; `stage.failed` events under `dbt` or `ge.*` in Loki; `etl_dq_expectations_total{outcome="failed"}` or failed `etl_dbt_nodes_total` in Prometheus.
*Diagnosis:* Inspect `<out>/dbt/dbt_run.json` and `<out>/quality/ge_validation.json`. A failing `mart_matches_the_elt_marts` test indicates DuckDB/dbt mart divergence; `unique_stg_orders_order_id` indicates duplicate keys. Check for `<dir>/faults/fault_manifest.json` to distinguish deliberate synthetic test faults from unexpected errors.
*Recovery & idempotency:* Remediate the upstream data defect or expectation rule and rerun. Both dbt and DuckDB stages replace output tables cleanly on rerun.

### 3. Relational Loading (PostgreSQL)
*Symptoms:* `etl_pg_rows_total{outcome="rejected"} > 0`, `etl_pg_integrity_total{outcome="key_accepted"}`, or exit `75` (connection error).
*Diagnosis:* Inspect `pg_relational` report (`load.rejected` counts rows rejected by foreign key `child_parent_fk`). A `key_accepted` outcome indicates an integrity-constraint regression and must halt downstream use.
*Recovery & idempotency:* Verify PostgreSQL container health (`platform/smoke.sh relational`), remove any orphaned `etl_src_*` or `etl_copy_*` temporary databases if a process crashed abruptly, and rerun. Valid rows are loaded atomically inside a transaction while rejected orphans stay excluded.

### 4. Schema Mismatch
*Symptoms:* `etl_data_schema_drift` sum rises above `0` in Prometheus and on the Grafana `Data Observability` dashboard (`Schema drift columns (sum)`), matched by `data_schema_drift > 0` in MLflow and `stage.completed` (`schema_drift`) in Loki.
*Diagnosis:* Compare the staged Parquet schema against `research/data_observability.py::EXPECTED` to identify missing, extra, or retyped columns. Demonstrated live in `platform/e2e_check.sh` (`0.0 -> 1.0` on an injected extra column `unexpected_extra_col`).
*Recovery & idempotency:* Confirm whether the producer introduced an unintended breaking change (revert/quarantine upstream) or an authorized schema evolution (update `EXPECTED`, dbt models, and GX expectations in a versioned PR), then rerun ingestion.

### 5. Airflow Orchestration
*Symptoms:* `elt_pipeline` DAG run enters `failed`; `check_artifacts` marked `upstream_failed`; `airflow_ti_failures_total` increments in Prometheus.
*Diagnosis:* Query Airflow REST API `/api/v2/dags/elt_pipeline/dagRuns/<run_id>/taskInstances` and inspect Loki using `dag_run_id` (`pipeline_run_id` is `elt-` plus the sanitized `dag_run_id`). Remember that a retried task creates one `FAILED` and one `FINISHED` MLflow run under the same `pipeline_run_id`.
*Recovery & idempotency:* Resolve the root failure class in `run_pipeline`, then trigger a fresh DAG run (never mutate historical failed attempts).

### 6. Spark Batch Execution
*Symptoms:* Non-zero exit from `spark_elt.py` or `<out>/spark_failure.json` created; `etl_spark_runs_total{outcome="failure"}` in Prometheus; error span under Tempo service `etl-spark`.
*Diagnosis:* Read `spark_failure.json` for Spark `application_id`, error class, and scrubbed message. Exit `1` with `equivalent: false` in the manifest indicates mart divergence from DuckDB beyond tolerance (inspect `equivalence.json`; note null-group ordering differences are expected and accepted). Exit `75` means `pyspark` is unavailable.
*Recovery & idempotency:* Allocate up to `2g` container memory (`platform/compose.yaml` `etl` profile), resolve the schema/logic discrepancy, and rerun; Spark overwrites its Parquet output directory atomically per run path.

### 7. dbt Execution
*Symptoms:* Exit `75` (`cannot start dbt`), timeout retry (`stage.retrying`), or failed test/model nodes in `dbt_run.json` and `etl_dbt_nodes_total`.
*Diagnosis:* Confirm `DBT_BIN` or `--dbt` points to dbt's isolated virtualenv (`dbt-core==1.12.7`, `dbt-duckdb==1.11.1`, ADR-0005). Follow the Tempo trace from `stage.failed` to `elt_pipeline.dbt` and inspect node durations in `etl_dbt_node_duration_seconds`.
*Recovery & idempotency:* Transient timeouts are retried automatically by `obs_failures`. For missing binaries or broken SQL models, repair the dbt environment/model and rerun `dbt build`.

### 8. Detector Execution (Synthetic Integration Contract; Scientific Benchmark Frozen)
*Symptoms:* `unit_runner.Refused` exception or `stage.failed` (`stage="detector_guard"`, `failure_class="data_quality"`) in Loki and Tempo (`detector_contract.drill`).
*Diagnosis:* `research/unit_runner.py` and `research/unit_scoring.py` refuse any non-synthetic origin (`origin != "synthetic"`) while the scientific experiment freeze is active. For synthetic integration fixtures, verify `checks` fields in the `UnitRun` output (`truth_in_units`, `only_truth_changed`, `input_unchanged`, `deterministic`). Demonstrated live in `platform/e2e_check.sh` (`P-TAB`, 80 synthetic units, 3 faults, 4 Tempo spans, non-synthetic guard refusal logged).
*Recovery & idempotency:* If a guard refusal triggered unexpectedly during platform validation, verify the caller passed `unit_runner.fixture(protocol, seed)` and never pointed at acquired benchmark paths. Re-running with the same `(protocol, seed, faults)` is bit-for-bit deterministic and side-effect free. Benchmark detector execution remains prohibited until owner approval lifts the freeze.

### 9. Freshness Violations
*Symptoms:* `etl_data_freshness` increases beyond expected SLA on Grafana `Data Observability` (`Mean observed freshness`) and MLflow `data_freshness_s`, or metric is absent when all timestamps are null (undefined is never coerced to zero).
*Diagnosis:* Inspect the newest `ts` value in `raw/orders.parquet` and Loki `stage.completed` (`freshness_s`). Demonstrated live in `platform/e2e_check.sh` (`91,503,613 s` on the synthetic fixture shifted 3 days stale).
*Recovery & idempotency:* Verify upstream extractor schedules and Airflow DAG heartbeat (`airflow_scheduler_heartbeat_total`), replay the delayed upstream partition, and confirm `etl_data_freshness` returns to nominal range on the next run.

### 10. Telemetry Exporter / Collector Outages (Alloy)
*Symptoms:* Pipeline exits `0` and updates MLflow, but logs, spans, or metrics do not appear in Loki, Tempo, or Prometheus.
*Diagnosis:* Check Alloy health (`platform/smoke.sh observability` or `docker compose ps alloy`). Per ADR-0009, tracing and metrics export are strictly failure-proof: a stopped collector drops OTLP spans/metrics for the outage window without failing or blocking the pipeline.
*Recovery & idempotency:* Restart Alloy (`docker compose --profile observability start alloy`), wait for readiness, and trigger a verification run. Verified live in `platform/e2e_check.sh`: the outage run (`e2e-outage`) succeeded with exit `0`, and after Alloy restarted, `e2e-outage-recovered` resumed delivering logs to Loki and 3 correlated spans to Tempo (`trace_id: 766352a68a8e57f07a68e29208a638cf`). Do not re-run completed data loads solely to regenerate lost telemetry unless required for an operational audit.

### 11. Resource Exhaustion and Memory Management
*Symptoms:* Container killed with exit `137` (OOM), Docker daemon throttling, or elevated `etl_stage_duration_seconds`.
*Diagnosis:* Check container memory budgets in `platform/compose.yaml` (`1g` pipeline/DuckDB, `2g` Spark, `3g` Airflow, `768m` Grafana/Loki/Tempo/Prometheus). Reference local measurements: DuckDB ELT peaks at `150-225 MB`, tracked pipeline container at `290-350 MB` (`+46 MB` with OTel enabled, `TELEMETRY_OVERHEAD.md`), and Spark startup adds `~5 s` fixed overhead (`BACKEND_BENCHMARK.md`).
*Recovery & idempotency:* On a `7.7-8.3 GiB` local Docker VM, start only the Compose profiles needed for the active task (`--profile observability`, `--profile relational`, etc.), tear down finished stacks with `docker compose down -v`, and re-execute failed runs cleanly after freeing memory.

---

## Operational Detection (Exploratory Synthetic AIOps)

*Rule:* A single log error is not an incident. `incident_correlation` groups retries, cascading failures, and concurrent faults into episodes; `root_cause` ranks candidates and abstains when evidence is ambiguous or unknown; `operational_nlp` (`#172`) and `multimodal_fusion` (`#180`) provide exploratory classical NLP and cross-modality scoring on synthetic operational corpora only (`MODEL_CARDS.md`, `OPERATIONAL_NLP.md`, `MULTIMODAL_FUSION.md`). Never treat exploratory synthetic AIOps outputs as confirmed production diagnostics or scientific benchmark detector scores.

## Job error budget spent

A batch has more failed jobs than its 99 percent objective allows. Open the Job reliability dashboard, read the batch's
failure classes, then the warehouse report and the batch's attempt log. A batch of an abandoned launch stays spent: it is
a record, and rerunning it is not required.

## Warehouse data check failed

Read `build/warehouse/target/run_results.json` for the failing model or test; `docs/roadmap/WAREHOUSE.md` names the owner
of each check. Fix the source or the model and run `make warehouse`.

## Failure scenario did not recover

A scenario of `research/scenario_failures.py` (synthetic data) did not return to the expected result. Read its record in
`failures.json`, reproduce with the same seed and order count, fix the recovery path and rebuild the warehouse.

## Warehouse is stale

Run `make warehouse` with the job sources of interest. The alert clears at the next scrape.
