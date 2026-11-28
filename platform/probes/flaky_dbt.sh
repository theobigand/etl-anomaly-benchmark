#!/usr/bin/env bash
# A dbt that fails on the first attempt of an Airflow task and runs the real one afterwards, so the check can
# see the orchestrator retry a failed task and recover. It reads the attempt number Airflow exports.
set -euo pipefail
if [ "${AIRFLOW_CTX_TRY_NUMBER:-1}" = 1 ]; then
  echo "flaky_dbt: failing the first attempt on purpose" >&2
  exit 1
fi
exec /home/airflow/etl-venv/bin/dbt "$@"
