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
