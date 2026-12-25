#!/usr/bin/env bash
# End-to-end signal path of the synthetic ELT and dbt pipeline (#164): run it in a container against the
# real mlops and observability services and read its traces, logs and MLflow run back from their backends.
# Needs Docker; starts MLflow, Airflow, PostgreSQL, Prometheus, Loki, Tempo, Alloy and Grafana, builds three images, and
# removes everything, volumes included, when it ends.
set -euo pipefail
cd "$(dirname "$0")"
# every image, network and volume name follows the project, so a caller can isolate the run
export COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-etl-platform}"
export POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-$(openssl rand -hex 12)}"
export GRAFANA_ADMIN_PASSWORD="${GRAFANA_ADMIN_PASSWORD:-$(openssl rand -hex 12)}"
compose=(docker compose -f compose.yaml --profile observability --profile mlops --profile orchestration --profile relational)
trap '"${compose[@]}" down -v >/dev/null 2>&1 || true' EXIT
docker build -q -f tools.Dockerfile -t etl-e2e-pipeline \
  --build-arg 'PACKAGES=duckdb==2.0.1 pyarrow==25.0.0 pandas numpy scikit-learn great-expectations==1.24.0 psycopg[binary]==3.3.9 dbt-core==1.12.7 dbt-duckdb==1.11.1 opentelemetry-distro==0.66b2 opentelemetry-sdk==1.45.2 opentelemetry-exporter-otlp-proto-http==1.45.2' . >/dev/null
# Spark needs its own image: the `etl` tool image plus the OpenTelemetry distribution
"${compose[@]}" build airflow etl >/dev/null
docker build -q -t etl-spark-otel --build-arg "BASE=$COMPOSE_PROJECT_NAME-etl:latest" - >/dev/null <<'DOCKERFILE'
ARG BASE
FROM $BASE
USER root
RUN pip install --no-cache-dir opentelemetry-distro==0.66b2 opentelemetry-sdk==1.45.2 opentelemetry-exporter-otlp-proto-http==1.45.2
USER runner
DOCKERFILE
"${compose[@]}" up -d --wait --wait-timeout 420 mlflow prometheus loki tempo alloy grafana airflow postgres
python3 e2e_check.py
