#!/usr/bin/env bash
# The stages of the project workflows (#468). Make runs them in order; the Airflow DAGs run the same
# stages as tasks, so both arrangements execute identical commands. Airflow schedules and retries;
# tools.jobs runs, resumes and seals; research/unit_executor.py alone decides whether a run is authorized.
#
#   workflow.sh scenarios | snapshot | campaign [ok|flaky|unauthorized|forged] | load | build | report | all [variant]
#
# WORK: state directory of this workflow (kept between runs). RUN: the batch name. DBT_BIN: dbt.
set -euo pipefail
REPO="$(cd "${REPO:-$(dirname "$0")/..}" && pwd)"
WORK="${WORK:?set WORK}"
PY="${PY:-python}"
RUN="${RUN:-manual}"
JOBS="$WORK/jobs"
DB="$WORK/warehouse.duckdb"

# a real-mode request on an allowlisted group: it must be refused before any data is read
REAL="--protocol P-TAB --detector zscore --mode real --purpose descriptive --study workflow-refusal-check \
--groups 4tu_bpic12 --category C1 --faults 0 --budget 0.01"

campaign() {
  local variant="${1:-ok}" dir="$JOBS/$RUN"
  mkdir -p "$dir"
  # the job runner splits each line like a shell, so paths are quoted for it
  local run flag forged
  run="$(printf '%q %q --output {run_dir}' "$PY" "$REPO/research/unit_executor.py")"
  flag="$(printf %q "$dir/flag")"
  forged="$(printf %q "$dir/forged.json")"
  {
    echo "$run --protocol P-TAB --detector zscore"
    echo "$run --protocol P-TAB --detector iforest"
    case "$variant" in
      ok) ;;
      flaky) echo "sh -c \"test -f $flag || { touch $flag; exit 1; }\"" ;;
      unauthorized) echo "$run $REAL" ;;
      forged)
        echo '{"protocol": "P-TAB", "unit": "row", "groups": []}' > "$dir/forged.json"
        echo "$run $REAL --authorization $forged" ;;
      *) echo "unknown variant: $variant" >&2; exit 2 ;;
    esac
  } > "$dir/commands.txt"
  (cd "$REPO" && "$PY" -m tools.jobs --ledger "$dir/$RUN.jsonl" --runs-dir "$dir/runs" \
    --events "$dir/events.jsonl" "$dir/commands.txt")
}

scenarios() {
  "$PY" "$REPO/research/scenario_failures.py" --out "$WORK/scenarios"
}

snapshot() {
  mkdir -p "$WORK"
  "$PY" "$REPO/research/dataset_inventory.py" --out "$WORK/catalog.jsonl" > /dev/null
  "$PY" "$REPO/research/kpi_catalog.py" --output "$WORK/kpis.json"
}

load() {
  mkdir -p "$JOBS"
  local sources=()
  # job ledgers and event files of every batch, and every seal; never a run's own result files
  while IFS= read -r -d '' file; do sources+=("$file"); done < <(
    find "$JOBS" -mindepth 2 \( -maxdepth 2 -name '*.jsonl' -o -name STATUS.json \) -print0)
  [ ! -f "$WORK/scenarios/failures.json" ] || sources=(--failures "$WORK/scenarios/failures.json" ${sources[@]+"${sources[@]}"})
  "$PY" "$REPO/research/elt_warehouse.py" --db "$DB" --catalog "$WORK/catalog.jsonl" --kpis "$WORK/kpis.json" \
    --jobs-root "$JOBS" ${sources[@]+"${sources[@]}"}
}

build() {
  (cd "$REPO/platform/dbt_warehouse" && DBT_DUCKDB_PATH="$DB" "${DBT_BIN:?set DBT_BIN}" build \
    --profiles-dir . --target-path "$WORK/target" --log-path "$WORK/logs")
}

report() {
  "$PY" "$REPO/research/elt_warehouse_report.py" --db "$DB" --output "$WORK/report.html"
}

# One writer at a time: two workflows share the warehouse file and DuckDB refuses a second process.
# macOS has no flock; there the stages run one after the other from make.
case "${1:-}" in
  load | build | report)
    if command -v flock > /dev/null; then
      mkdir -p "$WORK"
      exec 9> "$WORK/warehouse.lock"
      flock 9
    fi
    ;;
esac

case "${1:?stage}" in
  scenarios) scenarios ;;
  snapshot) snapshot ;;
  campaign) campaign "${2:-ok}" ;;
  load) load ;;
  build) build ;;
  report) report ;;
  all)
    # a failed campaign is still loaded and reported, then fails the workflow
    status=0
    campaign "${2:-ok}" || status=$?
    snapshot; load; build; report
    exit "$status" ;;
  *) echo "unknown stage: $1" >&2; exit 2 ;;
esac
