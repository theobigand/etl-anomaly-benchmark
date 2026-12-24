UV_SYNC := uv sync --managed-python --python 3.11.17 --extra dev --extra deep --group research
# any Chromium-family binary that supports --print-to-pdf (chrome, chromium, chrome-headless-shell)
CHROME ?= chromium

.PHONY: incident-drill explorer-check help workflow-scenarios workflow-refresh workflow-campaign warehouse warehouse-load warehouse-metrics slo-test env update test lint resource-guard jobs bounded verify-platform verify-gate verify-shard verify-fast-merge test-failed verify-fast verify-affected verify-preprocessing verify-deep verify-faults verify-real verify-pool verify-scale lock verify-types verify-tools verify-slides export-site-data build-site verify-site paper mutation-focus verify-reproduce verify-release verify-all pipeline benchmark benchmark-water benchmark-cardio synthetic heatmap severity curves slides run clean

help:
	@echo "Available targets:"
	@echo "  make env        Create the locked project uv environment"
	@echo "  make update     Refresh and sync the project uv environment"
	@echo "  make test       Run pytest"
	@echo "  make resource-guard  Refuse an expensive run below the disk and memory budget"
	@echo "  make jobs            Run a command list with bounded workers, bounded scratch and a resumable ledger"
	@echo "  make bounded         Run one command with a bounded scratch directory"
	@echo "  make lint       Run ruff check + format"
	@echo "  make verify-fast  Lint, test, measure exact line/branch coverage, write evidence"
	@echo "  make verify-gate     Lint and the fast governance tests (CI runs this before the expensive jobs)"
	@echo "  make verify-shard SHARD=0 SHARDS=4  One independently retryable part of the FAST test run"
	@echo "  make verify-fast-merge  Combine all shards of this commit into the FAST coverage and evidence"
	@echo "  make test-failed     Rerun only the tests that failed last time, stopping at the first failure"
	@echo "  make verify-affected  Run only the tests the change since BASE (default origin/main) can affect; everything when shared tooling changed"
	@echo "  make verify-preprocessing  Test frozen pool preparation, separate 100% coverage and three isolation defects"
	@echo "  make warehouse       Build the DuckDB warehouse with dbt, its docs and report (needs DBT_BIN)"
	@echo "  make verify-platform Tests of the optional platform extensions (needs the elt dependency group)"
	@echo "  make verify-deep  Mutation campaign on src/etl_benchmark and experiments, enforce 95%"
	@echo "  make verify-faults Apply deliberate scientific defects to a temporary copy and require a failure"
	@echo "  make verify-real  Inspect available full datasets and record provenance"
	@echo "  make verify-pool  Compare every local pool file with the pinned manifest (152 datasets)"
	@echo "  make verify-scale Measure bounded detector growth outside FAST"
	@echo "  make lock       Check that uv.lock is current"
	@echo "  make verify-types mypy: verification/ clean, scientific code may not add errors"
	@echo "  make verify-slides Deck matches its generator, content tests, then layout, motion and axe QA in Chromium (never skipped)"
	@echo "  make export-site-data Export site JSON, media, and local publication copies into site/public/"
	@echo "  make build-site Export site data and build the local thesis explorer into site/dist/ (local use only; never deploy)"
	@echo "  make explorer-check Check that the local thesis explorer covers the repository and is consistent"
	@echo "  make verify-site Verify site data export freshness, TypeScript types, Vitest suite, and production bundle"
	@echo "  make mutation-focus MODULE=m  Focused mutmut run of one module (development feedback, not evidence)"
	@echo "  make verify-tools Enforce 100% line/branch coverage of verification/ (measured in the verify-fast pytest run)"
	@echo "  make verify-reproduce Controlled cardio reproduction (archive, same and locked environment), write evidence"
	@echo "  make verify-release Certify the evidence required by verification/release_policy.json for the current clean revision"
	@echo "  make verify-all   Run all three verification profiles"
	@echo "  make pipeline   Run the ETL pipeline demo (sorts data with one detector)"
	@echo "  make benchmark       Benchmark on Credit Card Fraud (5 seeds, stratified split)"
	@echo "  make benchmark-water Benchmark on the Water Quality dataset"
	@echo "  make benchmark-cardio Fetch the Cardio dataset and benchmark on it"
	@echo "  make synthetic       Generate the per-anomaly-type dataset (data/synthetic.csv)"
	@echo "  make heatmap         Multi-seed method-by-anomaly-type benchmark, render the heatmap"
	@echo "  make severity        Detection-rate versus injection-severity curves"
	@echo "  make curves          Precision-recall curves + contamination sweep"
	@echo "  make slides          Rebuild slides/deck.html and render slides/deck.pdf"
	@echo "  make paper           Rebuild paper/main.pdf from the archived evidence (needs latexmk)"
	@echo "  make run        Run everything (pipeline then benchmark)"
	@echo "  make clean      Remove generated artifacts"

env:
	$(UV_SYNC) --locked

update:
	$(UV_SYNC)

test:
	pytest

lint:
	ruff check .
	ruff format --check .
	python -m tools.boundaries
	python -m tools.explorer_sync --coverage-only

resource-guard:
	python -m tools.resource_guard --min-free-gb 20

# Bounded, resumable batch: make jobs LEDGER=path/ledger.jsonl COMMANDS=path/commands.txt [ENV=local]
# One command per line; finished jobs are skipped on the next call (see config/README.md).
jobs:
	python -m tools.jobs $(if $(ENV),--env $(ENV)) --ledger $(LEDGER) $(COMMANDS)

# Run one command with a bounded scratch directory: make bounded CMD="pytest -q tests/test_x.py"
bounded:
	python -m tools.scratch $(if $(ENV),--env $(ENV)) -- $(CMD)

EVIDENCE := experiments/results/evidence
# Extra pytest options of every verification target; CI passes -x to stop at the first failure.
PYTEST_FLAGS ?=

FAST_SELECTION := -m 'not real and not fault' --cov=src/etl_benchmark --cov=experiments --cov=verification \
	--cov-branch --cov-report=
# Coverage, profile and evidence from a finished test run; expects the shell variable tests_status.
define FAST_REPORT
coverage report --include='src/etl_benchmark/*,experiments/*' --skip-covered -m; \
	coverage json --include='src/etl_benchmark/*,experiments/*' -o coverage.json -q; json_status=$$?; \
	coverage json --include='verification/*' -o experiments/results/verifier_coverage.json -q; \
	tools_json_status=$$?; \
	python verification/refresh_profile.py --coverage coverage.json \
	--template verification/profile.template.json --output verification/profile.json; \
	profile_status=$$?; \
	python experiments/verification_report.py --coverage coverage.json \
	--junit experiments/results/pytest.xml --output experiments/results/verification_fast.json; \
	report_status=$$?; \
	python -m verification.evidence_schema fast --coverage coverage.json \
	--junit experiments/results/pytest.xml --output $(EVIDENCE)/fast.json; \
	evidence_status=$$?; \
	test $$tests_status -eq 0 -a $$json_status -eq 0 -a $$tools_json_status -eq 0 -a $$profile_status -eq 0 \
	-a $$report_status -eq 0 -a $$evidence_status -eq 0
endef
FAST_OUTPUTS := experiments/results/verification_fast.json $(EVIDENCE)/fast.json \
	experiments/results/verifier_coverage.json coverage.json

verify-fast: lint
	@mkdir -p experiments/results $(EVIDENCE)
	@rm -f $(FAST_OUTPUTS)
	@set +e; pytest $(PYTEST_FLAGS) $(FAST_SELECTION) --junitxml=experiments/results/pytest.xml; tests_status=$$?; \
		$(FAST_REPORT)

# Cheap checks that fail most often; CI runs them before anything expensive. The same tests run
# again inside the shards, where they count towards coverage.
GATE_TESTS := tests/test_workflows.py tests/test_branch_protection.py tests/test_verification_policy.py \
	tests/test_l4_campaign_record.py tests/verifier/test_fast_shards.py
verify-gate: lint
	pytest $(PYTEST_FLAGS) $(GATE_TESTS)

# The FAST test run in SHARDS independently retryable parts (verification/fast_shards.py). A shard
# only records its own result; coverage and evidence come from verify-fast-merge over all of them.
SHARDS ?= 4
SHARD ?= 0
SHARD_DIR := experiments/results/fast-shards
verify-shard:
	@rm -rf .coverage $(SHARD_DIR)/fast-shard-$(SHARD)
	@mkdir -p $(SHARD_DIR)/fast-shard-$(SHARD)
	@set +e; ignored=$$(python -m verification.fast_shards ignored --index $(SHARD) --count $(SHARDS)) || exit 1; \
		pytest $(PYTEST_FLAGS) $(FAST_SELECTION) --junitxml=$(SHARD_DIR)/fast-shard-$(SHARD)/junit.xml $$ignored; \
		tests_status=$$?; \
		if test -f .coverage; then mv .coverage $(SHARD_DIR)/fast-shard-$(SHARD)/coverage.data; fi; \
		python -m verification.fast_shards record --index $(SHARD) --count $(SHARDS) \
		--status $$tests_status --directory $(SHARD_DIR) || exit 1; \
		exit $$tests_status

# A missing, failed or foreign shard stops at the first command: no coverage, no evidence.
verify-fast-merge:
	@mkdir -p experiments/results $(EVIDENCE)
	@rm -f $(FAST_OUTPUTS) .coverage experiments/results/pytest.xml
	python -m verification.fast_shards check --count $(SHARDS) --directory $(SHARD_DIR) \
		--junit experiments/results/pytest.xml
	coverage combine --keep $(SHARD_DIR)/fast-shard-*/coverage.data
	@set +e; tests_status=0; \
		$(FAST_REPORT)

# Debugging loop after a failure; not evidence.
test-failed:
	pytest -x --lf --lfnf=none

# Experimental research scope is measured separately from the historical FAST denominator.
verify-preprocessing:
	@mkdir -p experiments/results
	pytest $(PYTEST_FLAGS) tests/test_pool_preprocessing.py --cov=research.pool_preprocessing \
		--cov=research.pool_train_only --cov-branch --cov-fail-under=100 \
		--cov-report=term-missing:skip-covered \
		--cov-report=json:experiments/results/preprocessing_coverage.json \
		--junitxml=experiments/results/preprocessing_pytest.xml
	pytest -m fault tests/test_pool_preprocessing_faults.py $(PYTEST_FLAGS)

verify-deep:
	@mkdir -p $(EVIDENCE) mutants
	@rm -f $(EVIDENCE)/deep.json mutants/controller-result.json
	@set +e; python -m verification.mutation_run > mutants/controller-result.json; controller_status=$$?; \
		export_status=1; listing_status=1; \
		if test -s mutants/controller-result.json; then \
			PYTHONPATH= python -P -m mutmut export-cicd-stats; export_status=$$?; \
			PYTHONPATH= python -P -m mutmut results --all true > mutants/results.txt; listing_status=$$?; \
		fi; \
		python experiments/check_mutation.py mutants/mutmut-cicd-stats.json --results mutants/results.txt --run mutants/controller-result.json; gate=$$?; \
		python -m verification.evidence_schema deep --stats mutants/mutmut-cicd-stats.json \
		--results mutants/results.txt --run mutants/controller-result.json --output $(EVIDENCE)/deep.json; evidence_status=$$?; \
		test $$controller_status -eq 0 -a $$export_status -eq 0 -a $$listing_status -eq 0 -a $$gate -eq 0 -a $$evidence_status -eq 0

verify-faults:
	@mkdir -p $(EVIDENCE)
	@rm -f $(EVIDENCE)/faults.json experiments/results/fault_matrix.json
	@set +e; pytest $(PYTEST_FLAGS) -m fault tests/test_fault_matrix.py; tests_status=$$?; \
		python -m verification.evidence_schema faults \
		--matrix experiments/results/fault_matrix.json --output $(EVIDENCE)/faults.json; \
		evidence_status=$$?; test $$tests_status -eq 0 -a $$evidence_status -eq 0

# Only the modules that hold real tests are collected: the hash-locked REAL environment has no
# PyTorch, and collecting the whole tree would import every module that needs it first.
REAL_TESTS := $(shell grep -rlE 'pytest\.mark\.real|pytestmark.*\breal\b' tests research/tests --include='*.py' | sort)

verify-real:
	@mkdir -p $(EVIDENCE)
	@rm -f $(EVIDENCE)/real.json experiments/results/real_verification.json
	pytest -m real $(REAL_TESTS)
	@set +e; python experiments/verify_real.py --output experiments/results/real_verification.json; \
		gate=$$?; python -m verification.evidence_schema real \
		--report experiments/results/real_verification.json \
		$(if $(REAL_ACQUISITION),--acquisition $(REAL_ACQUISITION)) --output $(EVIDENCE)/real.json; \
		evidence_status=$$?; test $$gate -eq 0 -a $$evidence_status -eq 0

lock:
	uv lock --check

verify-pool:
	python -m verification.pool_contract --output verification/evidence/pool_extension/pool_contract.json

verify-types:
	@mkdir -p $(EVIDENCE) experiments/results
	@rm -f $(EVIDENCE)/types.json experiments/results/types_report.json
	@set +e; python verification/check_types.py --output experiments/results/types_report.json; \
		gate=$$?; python -m verification.evidence_schema types \
		--report experiments/results/types_report.json --output $(EVIDENCE)/types.json; \
		evidence_status=$$?; test $$gate -eq 0 -a $$evidence_status -eq 0

# Tests of the optional platform extensions (the `elt` dependency group). Not part of FAST: they need packages the
# scientific lock does not pin (DBT_BIN names the dbt executable of its own environment). PLATFORM_REQUIRE turns a
# missing package into an error instead of a skip.
verify-platform:
	PLATFORM_REQUIRE=1 python -m pytest $(PYTEST_FLAGS) research/tests/test_elt_duckdb.py \
		research/tests/test_dbt_integration.py research/tests/test_pg_relational_live.py \
		research/tests/test_scenario.py research/tests/test_scenario_failures.py research/tests/test_scenario_records.py \
		research/tests/test_scenario_pg_live.py research/tests/test_telemetry_jobs.py \
		research/tests/test_connectors.py research/tests/test_engine_comparison.py research/tests/test_engine_comparison_live.py research/tests/test_event_stream.py research/tests/test_event_stream_live.py research/tests/test_connector_postgres_live.py \
		research/tests/test_elt_warehouse.py research/tests/test_dbt_warehouse.py \
		research/tests/test_elt_warehouse_metrics.py -o addopts="-ra -q" -p no:cacheprovider

# The verifier coverage is normally measured in the verify-fast run, which exports
# experiments/results/verifier_coverage.json. This target enforces the 100 percent line and branch gate on
# that export and writes the evidence. Without the export (a fresh checkout, as in the release workflow) it
# measures verification/ itself with the same selection. The gate reads the exported JSON, never the shared
# .coverage data file, which other targets overwrite.
verify-tools:
	@mkdir -p $(EVIDENCE) experiments/results
	@rm -f $(EVIDENCE)/tools.json
	@set +e; run_status=0; \
		if [ ! -f experiments/results/verifier_coverage.json ]; then \
		pytest -m 'not real and not fault' -q --cov=verification --cov-branch --cov-fail-under=100 \
		--cov-report=term-missing:skip-covered --cov-report=json:experiments/results/verifier_coverage.json; \
		run_status=$$?; fi; \
		python -c "import json,sys; t=json.load(open('experiments/results/verifier_coverage.json'))['totals']; ok=t['missing_lines']==0 and t['missing_branches']==0 and t['num_statements']>0; print('verifier coverage:', t['covered_lines'], '/', t['num_statements'], 'lines,', t['covered_branches'], '/', t['num_branches'], 'branches'); sys.exit(0 if ok else 1)"; \
		gate_status=$$?; python -m verification.evidence_schema tools \
		--coverage experiments/results/verifier_coverage.json --output $(EVIDENCE)/tools.json; \
		evidence_status=$$?; test $$run_status -eq 0 -a $$gate_status -eq 0 -a $$evidence_status -eq 0

verify-reproduce:
	@mkdir -p $(EVIDENCE) experiments/results
	@rm -f $(EVIDENCE)/reproduction.json experiments/results/reproducibility.json
	@set +e; python -m verification.reproduce --levels archive same_environment locked_environment \
		version_sensitivity --output experiments/results/reproducibility.json; gate=$$?; \
		python -m verification.evidence_schema reproduction \
		--report experiments/results/reproducibility.json --output $(EVIDENCE)/reproduction.json; \
		evidence_status=$$?; test $$gate -eq 0 -a $$evidence_status -eq 0

verify-release:
	python -m verification.release

verify-scale:
	python verification/scaling.py

verify-all:
	@set +e; $(MAKE) verify-fast; fast=$$?; $(MAKE) verify-deep; deep=$$?; \
		$(MAKE) verify-faults; faults=$$?; $(MAKE) verify-real; real=$$?; \
		test $$fast -eq 0 -a $$deep -eq 0 -a $$faults -eq 0 -a $$real -eq 0

# The research and operational warehouse (docs/roadmap/WAREHOUSE.md). Needs the elt dependency group and a dbt
# executable of its own environment (DBT_BIN). JOB_SOURCES are job ledgers, attempt logs, event files or
# STATUS.json files below JOBS_ROOT; none by default.
WAREHOUSE_DIR ?= build/warehouse
JOBS_ROOT ?= .
JOB_SOURCES ?=
DBT_WAREHOUSE = cd platform/dbt_warehouse && DBT_DUCKDB_PATH="$(abspath $(WAREHOUSE_DIR))/warehouse.duckdb" "$(DBT_BIN)"
DBT_WAREHOUSE_ARGS = --profiles-dir . --target-path "$(abspath $(WAREHOUSE_DIR))/target" --log-path "$(abspath $(WAREHOUSE_DIR))/logs"

aiops:
	python research/model_lifecycle.py --out build/aiops
	python research/incident_diagnosis.py --out build/aiops --transfer

# faults injected into a real broker and database on this machine; one trial each per run
DRILL_OUT ?= build/drill
DRILL_BROKER = etl-drill-broker
DRILL_DB = etl-drill-db
incident-drill:
	docker run -d --rm --name $(DRILL_BROKER) -p 127.0.0.1:59092:9092 \
		-e KAFKA_NODE_ID=1 -e KAFKA_PROCESS_ROLES=broker,controller \
		-e KAFKA_CONTROLLER_QUORUM_VOTERS=1@localhost:9093 -e KAFKA_CONTROLLER_LISTENER_NAMES=CONTROLLER \
		-e KAFKA_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093 \
		-e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://127.0.0.1:59092 \
		-e KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT \
		-e KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1 apache/kafka:4.3.2
	docker run -d --rm --name $(DRILL_DB) -p 127.0.0.1:55433:5432 -e POSTGRES_HOST_AUTH_METHOD=trust \
		--tmpfs /var/lib/postgresql postgres:18.7
	sleep 15
	POSTGRES_DSN=postgresql://postgres@127.0.0.1:55433/postgres KAFKA_BOOTSTRAP=127.0.0.1:59092 \
		python platform/incident_drill.py --out $(DRILL_OUT) --broker-container $(DRILL_BROKER); \
		status=$$?; docker rm -f -v $(DRILL_BROKER) $(DRILL_DB) >/dev/null; exit $$status

# independent repetitions, each with fresh containers and its own baseline, then the counts
REPEATS ?= 5
incident-drills:
	for i in $$(seq 1 $(REPEATS)); do $(MAKE) incident-drill DRILL_OUT=build/drills/run$$i || exit 1; done
	python platform/incident_drill.py --out build/drills --summarise build/drills/run*/drill.json

# a separate compose project, so the check scripts' "down -v" never removes these records
MLFLOW_RECORDS = GRAFANA_ADMIN_PASSWORD=unused POSTGRES_PASSWORD=unused \
	docker compose -p etl-records -f platform/compose.yaml --profile mlops
ARTIFACTS ?= ../scientific-artifacts
STUDY = exploratory-e5-non-uci-2026-12-19

mlflow-records: aiops
	$(MLFLOW_RECORDS) up -d --wait mlflow
	python research/mlflow_import.py stores "$(ARTIFACTS)"
	python research/mlflow_import.py tuning docs/roadmap/detector_tuning_study_2026-12-19.json
	python research/mlflow_import.py models build/aiops/registry
	python research/mlflow_import.py models build/aiops/registry-sudden
	python research/mlflow_import.py evaluation build/aiops
	python research/mlflow_import.py compare $(STUDY) \
		verification/evidence/$(STUDY)/analysis/campaign_report_best_case.json --out build/aiops/mlflow_compare.json

warehouse-load:
	mkdir -p $(WAREHOUSE_DIR)
	python research/dataset_inventory.py --out $(WAREHOUSE_DIR)/catalog.jsonl
	python research/kpi_catalog.py --output $(WAREHOUSE_DIR)/kpis.json
	rm -rf $(WAREHOUSE_DIR)/ingest
	python research/connectors.py --out $(WAREHOUSE_DIR)/ingest $(if $(PG_DSN),--dsn "$(PG_DSN)")
	python research/elt_warehouse.py --db $(WAREHOUSE_DIR)/warehouse.duckdb --catalog $(WAREHOUSE_DIR)/catalog.jsonl \
		--connectors $(WAREHOUSE_DIR)/ingest/connector_runs.jsonl \
		$(if $(wildcard build/aiops/diagnosis.json),--aiops build/aiops) \
		--kpis $(WAREHOUSE_DIR)/kpis.json --jobs-root "$(JOBS_ROOT)" $(JOB_SOURCES)

warehouse: warehouse-load
	test -n "$(DBT_BIN)" || { echo "set DBT_BIN to the dbt executable"; exit 1; }
	$(DBT_WAREHOUSE) build $(DBT_WAREHOUSE_ARGS)
	# its own target directory: docs generate overwrites run_results.json, which the metrics exporter reads
	$(DBT_WAREHOUSE) docs generate --static --profiles-dir . --target-path "$(abspath $(WAREHOUSE_DIR))/docs" \
		--log-path "$(abspath $(WAREHOUSE_DIR))/logs"
	python research/elt_warehouse_report.py --db $(WAREHOUSE_DIR)/warehouse.duckdb --output $(WAREHOUSE_DIR)/report.html

warehouse-metrics:
	python research/elt_warehouse_metrics.py --db $(WAREHOUSE_DIR)/warehouse.duckdb --target $(WAREHOUSE_DIR)/target

slo-test:
	docker run --rm -v "$(CURDIR)/platform/config:/c:ro" --entrypoint promtool prom/prometheus:v3.16.0 test rules /c/slo_rules.test.yml

# The project workflows without Airflow (docs/roadmap/ORCHESTRATION.md); the DAGs run the same stages.
VARIANT ?= ok
WORKFLOW = WORK="$(abspath $(WAREHOUSE_DIR))/workflows" PY=python DBT_BIN="$(DBT_BIN)" platform/workflow.sh

workflow-refresh:
	$(WORKFLOW) snapshot
	$(WORKFLOW) load
	$(WORKFLOW) build
	$(WORKFLOW) report

workflow-scenarios:
	$(WORKFLOW) scenarios
	$(MAKE) workflow-refresh DBT_BIN="$(DBT_BIN)"

workflow-campaign:
	RUN="make-$$(date +%Y%m%dT%H%M%S)" $(WORKFLOW) all $(VARIANT)

pipeline:
	python -m etl_benchmark

benchmark:
	python experiments/run_benchmark.py --dataset credit_card

benchmark-water:
	python experiments/run_benchmark.py --dataset water_quality

benchmark-cardio:
	python experiments/fetch_cardio.py
	python experiments/run_benchmark.py --dataset cardio

synthetic:
	python experiments/generate_synthetic.py

heatmap: synthetic
	python experiments/run_synthetic_benchmark.py

severity:
	python experiments/run_severity.py

slides:
	python slides/build.py
	python slides/render.py pdf

paper:
	PYTHON=$(shell command -v python) paper/build.sh

# Slide quality: require the committed deck to match its generator, run the content tests, then the
# layout, motion and axe QA in headless Chromium (slides/qa.py, via pytest). Fails when no Chromium or Node
# is found; it is never skipped. Needs CHROME or a Playwright Chromium; the npm packages playwright and
# axe-core are pinned in slides/package.json and installed by the target.
# Development feedback only, never evidence: focused native mutation run of one module, e.g.
#   make mutation-focus MODULE=research.typed_run
# mutants/mutmut-stats.json maps tests to functions and is derived data (it holds no verdicts). A test
# file added since it was written is not in the map, so mutmut would report those mutants as "no tests";
# the target drops that file so it is rebuilt from the current tests. Verdicts in mutants/ are kept.
# macOS needs OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES for the forked workers; Linux does not.
mutation-focus:
	@test -n "$(MODULE)" || { echo "usage: make mutation-focus MODULE=research.typed_run"; exit 2; }
	rm -f mutants/mutmut-stats.json
	OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES python -m mutmut run "$(MODULE).*"
	python -m mutmut results --all true | grep "$(MODULE)\." | awk '{print $$NF}' | sort | uniq -c

# Development and job accelerator, never milestone evidence: tests selected from the domain map
# (tools/affected.py). The full gate (verify-fast) still runs at milestones.
verify-affected:
	python -m tools.affected --base $(or $(BASE),origin/main) --run

verify-slides:
	cd slides && bun install --frozen-lockfile
	python slides/build.py --check
	SLIDES_REQUIRE_BROWSER=1 python -m pytest $(PYTEST_FLAGS) slides/tests -o addopts="-ra -q" -p no:cacheprovider

export-site-data:
	python research/site_export.py --copy-publications

build-site: export-site-data
	cd site && bun install --frozen-lockfile && bun run build

verify-site: export-site-data
	git diff --exit-code site/public/data site/public/media
	cd site && bun install --frozen-lockfile && bun run typecheck && bun run test && bun run build

curves:
	python experiments/run_curves.py

run: pipeline benchmark

clean:
	rm -rf experiments/results/*.csv experiments/results/*.md experiments/results/*.png
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache

explorer-check:
	python tools/explorer_sync.py
