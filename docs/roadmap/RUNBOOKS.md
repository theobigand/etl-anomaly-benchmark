# Runbooks of the operational alerts (#163)

The alerts are provisioned from `platform/config/grafana/provisioning/alerting/alerting.yaml` and evaluated by Grafana
every 10 seconds over the pipeline metrics in Prometheus. They are operational thresholds, not scientific ones: no
alert reads a detector score, a ground-truth label or a benchmark result. Counters of a short-lived task stay visible
to Prometheus for about five minutes after its last export, so an alert reads "within the last minutes" and clears by
itself when nothing new fails.

## Pipeline run failed

| Item | Value |
|---|---|
| Condition | `sum(etl_pipeline_runs_total{outcome="failure"}) > 0` |
| Severity | critical |
| Interval | 10 s, fires immediately (`for` 0 s) |
| Action | the webhook contact point `operations-webhook` receives the alert; open the Pipeline Reliability dashboard |
| Dashboard | `pipeline-reliability` (failed runs by class, failure log lines with a link to the trace) |

Resolution: read the `run.failed` line (its `failure_class` and `transient` fields) and open its trace from the log line.
`infrastructure`: a service, disk or executable is missing or down; restore it and trigger the DAG run again.
`data_quality`: a dbt data test failed; the data violates a declared expectation, fix the source or the test.
`processing`: a stage failed on valid input; the error is in the stage log line and the span. A retried Airflow task
leaves one `FAILED` MLflow run per failed attempt and a `FINISHED` one after recovery.

## Stage retried

| Item | Value |
|---|---|
| Condition | `sum(etl_stage_retries_total) > 0` |
| Severity | warning |
| Interval | 10 s, fires immediately |
| Action | the same webhook; open the Pipeline Reliability dashboard |
| Dashboard | `pipeline-reliability` (failed attempts and retries by stage) |

Resolution: a transient failure was absorbed by the bounded retry policy. No action if the run then completed. If it
recurs, find the transient cause (service restarts, disk, network) before the retry budget is exhausted.

# Runbooks written from demonstrated behavior (#167)

Each runbook below describes only behavior that was run and read back (the evidence column names where). Where no
behavior was demonstrated, there is no runbook and the table says so. Failure classes and exit codes are those of
`obs_failures` (`infrastructure` 75, `processing` 1, `data_quality` 65, `unexpected` 70); every failed run leaves a
`run.failed` event with its class in Loki, an error span in Tempo and a `FAILED` MLflow run.

| Area | Runbook | Demonstrated by |
|---|---|---|
| Ingestion (ELT) | below | `test_elt_duckdb.py`, `platform/e2e_check.sh` |
| Transformation and data quality | below | `test_dbt_integration.py`, `test_pipeline_faults.py`, `test_ge_validation.py` |
| Relational load | below | `test_pg_relational_live.py`, components scenario of `e2e_check.sh` |
| Airflow | below | `orchestration_check.sh`, `e2e_check.sh` |
| dbt | below | `test_dbt_integration.py`, `e2e_check.sh` |
| Spark | below | `spark_check.sh`, `test_spark_elt.py` |
| Telemetry exporter (collector) | below | outage scenario of `e2e_check.sh` |
| Resources | below | `docs/roadmap/BACKEND_BENCHMARK.md`, `TELEMETRY_OVERHEAD.md` |
| Schema mismatch | below | live reading in Prometheus (`platform/e2e_check.sh`); a positive drift on fixtures only (`test_data_observability.py`, `test_elt_pipeline.py`) |
| Freshness | below | live reading is produced by the pipeline; staleness values on fixtures only (`test_data_observability.py`) |
| Detector (frozen benchmark) | none: no benchmark detector runs on the platform while the experiment freeze is active | |
| Operational detection (AIOps) | below | `test_aiops_replay.py`, `test_incident_correlation.py`, `test_root_cause.py` (synthetic telemetry only) |

## Ingestion (ELT)

*Symptom:* the ELT exits non-zero or `run.failed` appears for the stage `elt`. *Check:* the exit code. 75 with the message
"duckdb is not installed" means the `elt` group is missing: install it (`docs/architecture/GETTING_STARTED.md`). `processing`
with "transformation failed" names a DuckDB error; the output directory is written next to its final name and renamed, so a
failed run leaves nothing and a rerun is safe. An output path inside `verification/evidence`, `experiments/results` or
`docs/thesis-remediation/evidence` is refused before anything is written: choose another directory.

## Transformation and data quality

*Symptom:* `dbt build` fails with class `data_quality` (a failing test, exit 65 from the CLI wrappers) or `processing` (a
model failed). *Check:* `<out>/dbt/dbt_run.json` and the exception text list the failed nodes; a skipped node did not fail.
The singular test `mart_matches_the_elt_marts` failing means the dbt mart and the DuckDB mart disagree (an outlier or a
changed raw stage); `unique_stg_orders_order_id` failing means duplicated orders. The Great Expectations contract reports
the same faults in `<dir>/quality/ge_validation.json` and as `stage.failed` events. Fix the source or the declared
expectation and rerun; both stages are idempotent. A fault injected by `pipeline_faults` is recognizable by the
`faults/fault_manifest.json` of its directory and is never an incident.

## Relational load

*Symptom:* rows rejected during the PostgreSQL load. *Check:* `load.rejected` of the report; a rejected row violated
the foreign key `child_parent_fk` (a natural orphan), the load keeps the other rows. `key_accepted` in the integrity outcome
would mean the key did not refuse a known orphan and must be investigated. Experiment databases are named `etl_src_<token>`
and `etl_copy_<token>` and are dropped at the end, also on failure; a leftover one (`select datname from pg_database where
datname like 'etl\_%'`) can be dropped by name through the administrative connection. Connection failures are 75.

## Airflow

*Symptom:* the DAG run `elt_pipeline` fails. *Check:* the task states through the Airflow API
(`platform/orchestration_check.py` shows how). A task that fails once is retried once (`retries=1`) and the run recovers; a
permanent failure fails both attempts, the DAG run and marks `check_artifacts` `upstream_failed`. Every attempt leaves its own
MLflow run (`FAILED` then `FINISHED`), so two runs for one pipeline run id after a retry are expected. The DAG run id is in
the Loki events of the run (`pipeline_run_id` is `elt-` and the sanitized run id). Rerun by triggering a new DAG run.

## dbt

*Symptom:* exit 75 with "cannot start dbt": the executable is missing (`DBT_BIN` or `--dbt`); dbt lives in its own
environment. A timeout is transient and retried by the pipeline's policy. The node results and timings are in
`dbt_run.json` and in Prometheus (`etl_dbt_nodes_total`, `etl_dbt_node_duration_seconds`).

## Spark

*Symptom:* `spark_failure.json` in the output directory, or exit 1 from `spark_elt.py`. *Check:* the file holds the
application id, the error class and a scrubbed first line of the message. Exit 1 with `equivalent: false` in the manifest
means the Spark mart differs from the DuckDB mart outside the tolerances: read `equivalence.json` for the difference that is
not accepted. A different ordering of the null group is accepted and expected. A missing `pyspark` is exit 75; a missing JVM was not
exercised.

## Telemetry exporter (collector)

*Symptom:* spans, metrics or log lines are missing in Tempo, Prometheus or Loki. *Check:* is Alloy running
(`platform/smoke.sh observability`)? With Alloy stopped the pipeline still succeeds: telemetry is lost, never the result,
so a missing signal is not a failed run (check the exit code and MLflow). Spans and metrics of the period are lost;
whether log lines written while Alloy was down are read once it is back was not tested.

## Resources

*Symptom:* a container is killed or a run is slow. *Check:* the memory limits of `platform/compose.yaml` (for example
1 GiB for the pipeline container, 2 GiB for Spark, 3 GiB for Airflow) and the measured figures: the DuckDB ELT peaks
at about 150 to 225 MB, the tracked pipeline in its container at about 290 to 350 MB, about 46 MB more with telemetry on
(`TELEMETRY_OVERHEAD.md`); Spark's start takes about five seconds before any work (`BACKEND_BENCHMARK.md`). The Docker VM
of the development machine has 7.7 GiB for all services together: start only the profiles needed.

## Schema mismatch

*Signal:* the `etl.data.schema_drift` histogram (columns missing, extra or retyped against the declared raw schema in
`research/data_observability.py`, `EXPECTED`) is above zero for a run; the same value is the run metric `data_schema_drift` on
the MLflow run and in the pipeline summary. *Demonstrated:* on the live stack the clean synthetic stage reads 0 and the value
reaches Prometheus (`e2e_check.sh`); positive values (a missing, an extra and a retyped column) are demonstrated on fixtures
only, so no live drift incident has been run. *Check (manual recommendation, not run):* compare the columns of
`raw/orders.parquet` with `EXPECTED`; decide whether the declaration or the producer changed. No Grafana panel or alert reads
this measurement yet.

## Freshness

*Signal:* `etl.data.freshness` (seconds between now and the newest timestamp of the raw stage; undefined when every timestamp
is missing, and then no value is recorded, never zero) and the run metric `data_freshness_s`. *Demonstrated:* the pipeline
records it on every run; the synthetic orders carry fixed past timestamps, so the live value is large by construction and says
nothing about a real source. The behaviour with a future timestamp, missing timestamps and an empty stage is tested on
fixtures. *Check (manual recommendation, not run):* a growing value against a real source means the upstream stopped
delivering; there is no alert on it.

## Operational detection (AIOps)

*Symptom:* many failed attempts or log errors. *Rule:* a log error is not an incident. `incident_correlation` groups failed
attempts, upstream and downstream failures and same-class same-stage failures into one record and marks the circumstantial
ones `ambiguous`; `root_cause` ranks candidate causes with the evidence and abstains when two candidates are too close. *Check:*
read the record's `basis`, `recovered` and evidence, then the ranked candidates; a `diagnosed` status is an inference, never a
confirmed cause. A slow run that never fails has no record and needs a duration baseline. *Demonstrated:* on the seeded
synthetic collection and its replay only (`MODEL_CARDS.md`); nothing was run against real operations.
