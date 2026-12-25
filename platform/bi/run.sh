#!/bin/sh
# Start the local BI profile over the built warehouse, provision it and print where to look.
#   platform/bi/run.sh [up|down]     down keeps nothing: it removes the profile's container and volume.
set -eu
cd "$(dirname "$0")/../.."
export GRAFANA_ADMIN_PASSWORD=unused POSTGRES_PASSWORD=unused
compose="docker compose -p etl-bi -f platform/compose.yaml --profile bi"
secrets=build/bi/secrets
if [ "${1:-up}" = down ]; then
	SUPERSET_SECRET_KEY=unused SUPERSET_ADMIN_PASSWORD=unused $compose down -v
	rm -rf build/bi
	exit 0
fi
test -f build/warehouse/warehouse.duckdb || { echo "build the warehouse first: make warehouse DBT_BIN=..."; exit 1; }
mkdir -p build/bi
if [ ! -f "$secrets" ]; then
	(umask 077; printf 'export SUPERSET_SECRET_KEY=%s\nexport SUPERSET_ADMIN_PASSWORD=%s\n' \
		"$(openssl rand -hex 32)" "$(openssl rand -hex 12)" >"$secrets")
fi
. "./$secrets"
$compose up -d --build --wait superset
$compose exec -T superset python /app/bi/provision.py >build/bi/provision.json
echo "Superset: http://127.0.0.1:${SUPERSET_PORT:-58088}  user admin, password in $secrets"
