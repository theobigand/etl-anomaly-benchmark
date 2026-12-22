# Project workflows: make, the job runner, the executor and Airflow (#468)

| Responsibility | Owner |
|---|---|
| Developer entry point, one command per task | `make` |
| Running a batch: bounded workers, resource guard, ledger, resume, seals | `tools.jobs` |
| Whether a run is authorized, and the run itself | `research/unit_executor.py` |
| Schedule, task order, automatic retry, run history and task view | Airflow (optional) |

Both arrangements run the same stages of `platform/workflow.sh`; the DAGs in `platform/dags/project_workflows.py` hold no
logic of their own. Airflow grants no authorization: it starts a command, and the executor refuses a real-mode request
without a matching record. The container mounts code and committed facts only, no data directory, and no real campaign
was run.

```
make workflow-refresh DBT_BIN=<dbt>                          # snapshot, load, dbt build, report
make workflow-campaign DBT_BIN=<dbt> VARIANT=ok|flaky|unauthorized|forged
docker compose -f platform/compose.yaml --profile orchestration up -d --build airflow   # http://127.0.0.1:58080
```

`warehouse_refresh` feeds the operator report and the metrics exporter; `job_campaign` runs a batch, loads its own job
records and reports them, including when a job failed.

## Same cases with and without Airflow (2026-12-22, one run each, inside the same container)

| Case | Script (`workflow.sh all`) | Airflow |
|---|---|---|
| Refresh or clean batch | 49 s | 52 s |
| Job that fails once | exit 1 after 53 s; an operator reruns it (49 s); only the failed job runs again | recovers by itself in 72 s; only the failed job runs again |
| Unauthorized real request | refused, exit 1; refused again on rerun | refused on both tries, run `failed` after 78 s |
| Forged authorization | the same | the same, 86 s |
| Where the failure is seen | terminal output, ledger, report | task states, per-try logs and history in the web view, and the same ledger and report |
| Memory | the processes of the stages only | about 1.0 GiB idle and 1.3 GiB after the runs, of a 3 GiB limit |
| Cost to have it | none | a 4.8 GB image, a service, one DAG file |

A DAG run takes the state of its last tasks, so `job_campaign` needs the `campaign_succeeded` task: without it a failed
batch whose report was written showed as a success. An automatic retry of a refused request is wasted work, not a risk:
the executor refuses again and the job runner stops at three attempts.

## Decision

Keep Airflow as an optional profile for these two workflows. It adds automatic retry and a browsable history; it adds
nothing to authorization, resume or evidence, which the job runner and executor already give. `make` stays the default,
and no thesis result depends on Airflow. Drop it if the workflows are only ever run by hand.

Not measured: scheduling over days, concurrent runs, and recovery from a killed scheduler.
