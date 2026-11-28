#!/usr/bin/env bash
# The synthetic ELT mart on Spark in local mode against the DuckDB reference (#144, #150), in two containers:
# the `elt` image writes the reference, the `etl` image runs PySpark 4.3.0 on a JDK and compares. Needs Docker;
# builds the two tool images of the compose file if they are absent; the data lives in a temporary directory
# that is removed at the end. Exit code 0 means the marts are equivalent under the stated tolerances.
set -euo pipefail
cd "$(dirname "$0")"
export POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-unused}" GRAFANA_ADMIN_PASSWORD="${GRAFANA_ADMIN_PASSWORD:-unused}"
data=$(mktemp -d)
chmod 777 "$data"
trap 'rm -rf "$data"' EXIT
docker compose -f compose.yaml --profile elt --profile etl build >/dev/null
repo=$(cd .. && pwd)
docker run --rm --memory 1g -v "$repo":/repo:ro -v "$data":/data etl-platform-elt:latest \
  python /repo/research/elt_duckdb.py --out /data/elt --seed "${SEED:-1}" --rows "${ROWS:-500}" >/dev/null
docker run --rm --memory 2g -v "$repo":/repo:ro -v "$data":/data etl-platform-etl:latest \
  sh -c 'cd /repo/research && python spark_elt.py --elt-out /data/elt --out /data/spark' 2>&1 | grep -v "WARN"
cat "$data/spark/equivalence.json"
