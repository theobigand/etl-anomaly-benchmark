#!/usr/bin/env bash
# One entry point for the local platform demonstration. Synthetic data only; no protected data, no experiment.
#
#   platform/demo.sh env             create the two environments under build/demo (first time, downloads)
#   platform/demo.sh data            ingest files, API records and events; validate contracts; run the batch pipeline
#   platform/demo.sh warehouse       incidents, DuckDB warehouse, dbt models, tests, lineage docs and report
#   platform/demo.sh events          Kafka: produce, consume, replay, duplicates (starts and removes a broker)
#   platform/demo.sh database        PostgreSQL change capture into the ingestion sink (starts and removes it)
#   platform/demo.sh failures        inject faults into a real broker and database and diagnose them
#   platform/demo.sh orchestration   Airflow UI with two project workflows triggered (stays up)
#   platform/demo.sh observability   Grafana with the incident console and logs (stays up)
#   platform/demo.sh tracing         end-to-end logs, metrics, traces and MLflow run (removes itself)
#   platform/demo.sh mlflow          MLflow UI with the operational model versions and evaluation (stays up)
#   platform/demo.sh bi              Superset over the warehouse (stays up)
#   platform/demo.sh status          what is running and where to look
#   platform/demo.sh down            remove the demonstration containers and their volumes
#   platform/demo.sh clean           down, then delete build/demo
#
# Operational intelligence is advisory: incident records are ranked candidates from a simulator, no detector
# met the alert limits under workload change, and nothing here acts on a system.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd -P)"
DEMO="$ROOT/build/demo"
PY="${PY:-$DEMO/venv/bin/python}"
DBT_BIN="${DBT_BIN:-$DEMO/dbt/bin/dbt}"
# one set of names per checkout: cleanup cannot reach what another copy of the repository started
ID="$(printf %s "$ROOT" | cksum | cut -d' ' -f1)"
PROJECT="etl-demo-$ID"
BROKER="$PROJECT-broker"
DATABASE="$PROJECT-db"

say() { printf '\n== %s\n' "$*"; }

secrets() {
  mkdir -p "$DEMO"
  [ -f "$DEMO/secrets" ] || (
    umask 077
    printf 'export POSTGRES_PASSWORD=%s\nexport GRAFANA_ADMIN_PASSWORD=%s\n' \
      "$(openssl rand -hex 12)" "$(openssl rand -hex 12)" >"$DEMO/secrets"
  )
  . "$DEMO/secrets"
}

compose() {
  secrets
  docker compose -p "$PROJECT" -f "$ROOT/platform/compose.yaml" \
    --profile observability --profile mlops --profile orchestration --profile relational "$@"
}

need_env() {
  "$PY" -c "import duckdb, sklearn, kafka" 2>/dev/null || {
    echo "environment missing: run platform/demo.sh env (or set PY and DBT_BIN)" >&2
    exit 1
  }
}

environment() {
  uv venv "$DEMO/venv" --python 3.11.17 --managed-python --allow-existing
  uv pip install --python "$DEMO/venv/bin/python" -e . \
    --group elt --group research --group observability --group events --group postgres
  uv venv "$DEMO/dbt" --python 3.11.17 --managed-python --allow-existing
  uv pip install --python "$DEMO/dbt/bin/python" --group dbt --group elt
}

data() {
  need_env
  say "files, API records, events and contracts"
  rm -rf "$DEMO/ingest" "$DEMO/scenario"
  "$PY" research/connectors.py --out "$DEMO/ingest"
  say "batch pipeline of the order scenario"
  "$PY" research/scenario_pipeline.py --out "$DEMO/scenario"
  echo "look at: $DEMO/ingest and $DEMO/scenario"
}

warehouse() {
  need_env
  say "operational models, incidents and the warehouse"
  PATH="$(dirname "$PY"):$PATH" make aiops
  PATH="$(dirname "$PY"):$PATH" make warehouse DBT_BIN="$DBT_BIN"
  echo "look at: build/warehouse/report.html and build/warehouse/docs/static_index.html (dbt lineage)"
}

wait_for() { # command, what
  for _ in $(seq 1 60); do
    if eval "$1" >/dev/null 2>&1; then return 0; fi
    sleep 1
  done
  echo "$2 did not start" >&2
  return 1
}

events() (
  need_env
  say "Kafka broker (one node, removed afterwards)"
  local created
  created=$(docker run -d --rm --name $BROKER -p 127.0.0.1:59093:9092 \
    -e KAFKA_NODE_ID=1 -e KAFKA_PROCESS_ROLES=broker,controller \
    -e KAFKA_CONTROLLER_QUORUM_VOTERS=1@localhost:9093 -e KAFKA_CONTROLLER_LISTENER_NAMES=CONTROLLER \
    -e KAFKA_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093 \
    -e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://127.0.0.1:59093 \
    -e KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT \
    -e KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1 apache/kafka:4.3.2)
  # only once it exists, and by its own id: a name already taken belongs to somebody else
  trap "docker rm -f -v $created >/dev/null 2>&1" EXIT
  local probe="from kafka import KafkaAdminClient as A; A(bootstrap_servers='127.0.0.1:59093').list_topics()"
  wait_for "'$PY' -c \"$probe\"" broker
  rm -rf "$DEMO/events"
  "$PY" research/event_stream.py run --bootstrap 127.0.0.1:59093 --out "$DEMO/events"
)

database() (
  need_env
  say "PostgreSQL with logical decoding (removed afterwards)"
  local created
  created=$(docker run -d --rm --name $DATABASE -p 127.0.0.1:55435:5432 -e POSTGRES_HOST_AUTH_METHOD=trust \
    --tmpfs /var/lib/postgresql postgres:18.7 -c wal_level=logical)
  trap "docker rm -f -v $created >/dev/null 2>&1" EXIT
  wait_for "docker exec $DATABASE pg_isready -h 127.0.0.1" database
  rm -rf "$DEMO/capture"
  "$PY" research/connectors.py --out "$DEMO/capture" --dsn postgresql://postgres@127.0.0.1:55435/postgres
)

failures() {
  need_env
  say "faults injected into a real broker and database, then diagnosed (advisory)"
  PATH="$(dirname "$PY"):$PATH" make incident-drill DRILL_OUT=build/demo/drill \
    DRILL_BROKER="$PROJECT-drill-broker" DRILL_DB="$PROJECT-drill-db"
  echo "look at: $DEMO/drill/drill.json"
}

orchestration() {
  say "Airflow with the project workflows"
  compose up -d --build --wait --wait-timeout 420 airflow
  for dag in warehouse_refresh job_campaign; do
    compose exec -T airflow airflow dags unpause "$dag" >/dev/null
    compose exec -T airflow airflow dags trigger "$dag" >/dev/null
  done
  echo "Airflow http://127.0.0.1:${AIRFLOW_PORT:-58080}  user admin, password:"
  echo "  docker compose -p $PROJECT -f platform/compose.yaml exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated"
}

observability() {
  need_env
  say "Grafana, Prometheus, Loki, Tempo, Alloy with the incident console"
  [ -f build/aiops/registry/champion.json ] || PATH="$(dirname "$PY"):$PATH" make aiops
  compose up -d --wait --wait-timeout 240 prometheus loki tempo alloy grafana
  rm -f "$DEMO/console.log"
  "$PY" research/incident_diagnosis.py --out "$DEMO/console" --log "$DEMO/console.log" >/dev/null
  docker run --rm -i -v "${PROJECT}_etl-logs:/logs" python:3.11.17-slim \
    sh -c 'cat >/logs/incidents.log' <"$DEMO/console.log"
  echo "Grafana http://127.0.0.1:${GRAFANA_PORT:-53000}  user admin, password in build/demo/secrets"
  echo "  dashboards: incident investigation and job reliability. Records are simulated and advisory."
}

mlflow() {
  need_env
  "$PY" -c "import mlflow" 2>/dev/null || uv pip install --python "$PY" "mlflow==3.18.0"
  say "MLflow with the operational model versions and their evaluation"
  [ -f build/aiops/registry/champion.json ] || PATH="$(dirname "$PY"):$PATH" make aiops
  compose up -d --wait --wait-timeout 240 mlflow
  export MLFLOW_TRACKING_URI="http://127.0.0.1:${MLFLOW_PORT:-55000}"
  "$PY" research/mlflow_import.py models build/aiops/registry
  "$PY" research/mlflow_import.py evaluation build/aiops
  echo "MLflow $MLFLOW_TRACKING_URI"
}

status() {
  docker ps --filter "name=$PROJECT" --filter "name=etl-bi-$ID" --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'
}

down() {
  compose down -v --remove-orphans
  "$ROOT/platform/bi/run.sh" down
  docker rm -f -v $BROKER $DATABASE >/dev/null 2>&1 || true
}

case "${1:-}" in
  env) environment ;;
  data) data ;;
  warehouse) warehouse ;;
  events) events ;;
  database) database ;;
  failures) failures ;;
  orchestration) orchestration ;;
  observability) observability ;;
  tracing) COMPOSE_PROJECT_NAME="$PROJECT-trace" platform/e2e_check.sh ;;
  mlflow) mlflow ;;
  bi)
    [ -f build/warehouse/warehouse.duckdb ] || warehouse
    platform/bi/run.sh up
    ;;
  status) status ;;
  down) down ;;
  clean)
    down
    rm -rf "$DEMO"
    ;;
  *)
    sed -n '2,/^set -/p' "$ROOT/platform/demo.sh" | sed '$d; s/^# \{0,1\}//'
    exit 2
    ;;
esac
