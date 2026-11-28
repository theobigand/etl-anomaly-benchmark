"""The tracked synthetic ELT and dbt pipeline as an Airflow DAG (#148); no data or science.

Airflow orchestrates the existing application: one task runs research/elt_pipeline.py (DuckDB,
dbt, MLflow, events, traces and metrics) with the interpreter of the ELT environment, the next
checks that the run left its manifests. The DAG run id reaches the pipeline through Airflow's
own task environment (AIRFLOW_CTX_DAG_RUN_ID, adopted by obs_events), not through an argument.
The pipeline run id is derived from the DAG run id, so a retried task repeats the same pipeline
run: the output directory is replaced whole, and every attempt leaves its own honest MLflow run
(FAILED or FINISHED). dag_run.conf['dbt_mode'] selects real (default), flaky (fails the first
task attempt) or missing (dbt cannot start, so every attempt fails).
"""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

RUN = r"""
set -euo pipefail
case "{{ dag_run.conf.get('dbt_mode', 'real') }}" in
  real) dbt=/home/airflow/etl-venv/bin/dbt ;;
  flaky) dbt=/opt/airflow/probes/flaky_dbt.sh ;;
  missing) dbt=/nonexistent/dbt ;;
  *) echo "unknown dbt_mode" >&2; exit 2 ;;
esac
run=$(printf '%s' '{{ run_id }}' | tr -c 'A-Za-z0-9._+=-' '-')
venv=/home/airflow/etl-venv/bin
exec $venv/opentelemetry-instrument $venv/python /opt/airflow/research/elt_pipeline.py \
  --out "/opt/airflow/data/$run" --link-db /opt/airflow/data/links.sqlite --seed 3 --rows 300 \
  --dbt "$dbt" --mlflow-url http://mlflow:5000 --pipeline-run-id "elt-$run"
"""
CHECK = r"""
run=$(printf '%s' '{{ run_id }}' | tr -c 'A-Za-z0-9._+=-' '-')
test -f "/opt/airflow/data/$run/manifest.json" && test -f "/opt/airflow/data/$run/dbt/dbt_run.json"
"""

with DAG(
    dag_id="elt_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["synthetic", "no-science"],
    default_args={"retries": 1, "retry_delay": timedelta(seconds=5)},
) as dag:
    run_pipeline = BashOperator(task_id="run_pipeline", bash_command=RUN)
    check_artifacts = BashOperator(task_id="check_artifacts", bash_command=CHECK)
    run_pipeline >> check_artifacts
