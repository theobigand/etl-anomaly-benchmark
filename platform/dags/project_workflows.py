"""The two project workflows as Airflow DAGs (#468). Each task is one stage of platform/workflow.sh.

``failure_scenarios``: run the synthetic failure scenarios, then model and report their recovery.
``warehouse_refresh``: snapshot the catalog and KPIs, load, build with dbt, write the report.
``job_campaign``: run a job batch through tools.jobs, then model and report it, also when a job
failed. dag_run.conf['variant']: ok (default), flaky (a job fails on its first run), unauthorized or
forged (a real-mode request that research/unit_executor.py must refuse). Airflow grants nothing: it
starts the command, and the executor decides.
"""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG

REPO = "/opt/airflow/repo"
ENV = (
    f"export REPO={REPO} WORK=/opt/airflow/data/workflows "
    "PY=/home/airflow/etl-venv/bin/python DBT_BIN=/home/airflow/etl-venv/bin/dbt "
    "RUN=$(printf '%s' '{{ run_id }}' | tr -c 'A-Za-z0-9._-' '-'); "
)
COMMON = {
    "start_date": datetime(2026, 1, 1),
    "schedule": None,
    "catchup": False,
    "max_active_runs": 1,  # one writer of the warehouse file
    "tags": ["project", "no-science"],
    "default_args": {"retries": 1, "retry_delay": timedelta(seconds=5)},
}


def stage(name: str, args: str = "", **kwargs: object) -> BashOperator:
    command = f"{ENV}{REPO}/platform/workflow.sh {name} {args}"
    return BashOperator(task_id=name, bash_command=command, **kwargs)


with DAG(dag_id="warehouse_refresh", **COMMON) as refresh:
    stage("snapshot") >> stage("load") >> stage("build") >> stage("report")

with DAG(dag_id="failure_scenarios", **COMMON) as drills:
    stage("scenarios") >> stage("snapshot") >> stage("load") >> stage("build") >> stage("report")

with DAG(dag_id="job_campaign", **COMMON) as campaign:
    run = stage("campaign", "{{ dag_run.conf.get('variant', 'ok') }}")
    # a failed batch is modelled and reported too: that is what the operator needs to see
    report = stage("report")
    snapshot = stage("snapshot", trigger_rule="all_done")
    run >> snapshot >> stage("load") >> stage("build") >> report
    # a DAG run takes the state of its leaves: without this one a failed batch shows as a success
    [run, report] >> EmptyOperator(task_id="campaign_succeeded")
