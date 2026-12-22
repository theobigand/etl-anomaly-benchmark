# Service levels of the project's own execution (#354, #357)

Operational targets for running the project. They are not scientific thresholds and say nothing about detector quality.
Thesis indicators stay in the Thesis Explorer; these stay in Grafana.

```
make warehouse DBT_BIN=<dbt> JOBS_ROOT=<dir> JOB_SOURCES='<records>'
make warehouse-metrics                      # http://127.0.0.1:9108/metrics, read afresh on each scrape
docker compose -f platform/compose.yaml --profile observability up -d prometheus grafana
make slo-test                               # promtool tests of the recording rules
```

| Indicator (recorded series) | Numerator / denominator | Source | Objective | Alert |
|---|---|---|---|---|
| `etl_slo:job_success_ratio` | jobs succeeded / jobs, per batch | `mart_job_reliability` | 0.99 | through the budget |
| `etl_slo:job_error_budget_remaining` | failed jobs against 1% of the batch's jobs | the same | above 0 | `Job error budget spent` |
| `etl_slo:data_check_pass_ratio` | models and tests passed / run in the last build | dbt `run_results.json` | 1 | `Warehouse data check failed` |
| `etl_slo:warehouse_age_seconds` | time since the last build | the same | below one day | `Warehouse is stale` |

Also shown, without an objective: retries, deferrals, failed attempts by class, longest recovery of a failed job (only for
batches that recorded events) and quarantined events of the synthetic scenario. Every sample carries an `evidence_class`.
Grafana dashboard: `Job reliability`. The budget is per batch and has no time window, because a batch is a finite set of
jobs.

## Drill of 2026-12-22

- Real attempt logs of the project (read only, copied) plus one drill batch with a job made to fail once. The dashboard
  showed 17 batches with the budget spent, among them the four aborted launches, and the drill's recovery time of 3.09 s.
  The alert `Job error budget spent` fired for those batches and reached the webhook.
- A wrong value seeded into one raw table made the next build fail one test; `Warehouse data check failed` fired at the
  webhook, and resolved after the value was repaired and the warehouse rebuilt.
- The staleness rule is covered by the promtool test only; it was not exercised live.

Not measured: alert latency, and any objective for the synthetic pipelines, whose alerts are unchanged
(`docs/roadmap/RUNBOOKS.md`).
