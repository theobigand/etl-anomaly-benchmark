# Research and operational warehouse (#341, #333)

One DuckDB file, built by dbt from snapshots of committed facts, the project's own job records and the synthetic order
scenario. It copies and models; it never computes a scientific result and opens no dataset file, row-level label or raw
score.

```
make warehouse DBT_BIN=<dbt> JOBS_ROOT=<directory> JOB_SOURCES='<ledgers, attempt logs, events, STATUS.json>'
python research/elt_warehouse_report.py --db build/warehouse/warehouse.duckdb --trace 0.188
```

Outputs, all under `build/warehouse/` (not committed): `warehouse.duckdb`, `report.html` (operator report),
`docs/static_index.html` (dbt documentation with the lineage graph; open it in a browser).

`dbt` is installed in its own environment (`dbt-core==1.12.7`, `dbt-duckdb==1.11.1`, `duckdb==2.0.1`).

## Who owns what

| Responsibility | Owner |
|---|---|
| Dataset identity, disposition, exposure | `research/dataset_inventory.py` over committed registries |
| KPI definitions | `research/kpi_catalog.py`; the warehouse recomputes four ratios only to check them (`assert_kpi_parity`) |
| Job records and their redaction | `research/telemetry_jobs.py` |
| Loading raw tables | `research/elt_warehouse.py` |
| Transformations, tests, contracts, lineage | `platform/dbt_warehouse` |
| Running the steps | `make warehouse` |

## Models and grains

| Family | Models | Grain |
|---|---|---|
| Catalog | `stg_catalog`, `dim_dataset`, `mart_corpus_disposition` | `(kind, dataset_id)`; disposition group |
| Coverage | `mart_corpus_coverage` | KPI |
| Study estimates | `fct_study_estimate` | `(study, report, arm)`, with the report path and SHA-256 |
| Job operations | `stg_job_attempt`, `stg_job_event`, `int_job`, `mart_job_reliability`, `mart_failure_episode`, `mart_job_duration` | attempt; event; job; batch; batch and failure class; attempt |
| Scenario | `stg_scn_*`, `int_scn_rejection`, `int_scn_paid_order`, `mart_scn_*` | order; line; rejection; day and tier |

Models are views and tables rebuilt in full. No model is incremental: the largest input is about twenty thousand attempt
rows and a full build takes under a second, so incremental state would add failure modes and save nothing. The job raw
tables are the incremental part: they only append (`research/telemetry_jobs.py`).

## Data contracts and quality

| Check class | Owner | Failure behaviour |
|---|---|---|
| Source schema (removed or retyped column) | `tests/assert_source_schema` | the build fails; an added column is accepted and ignored |
| Partner file header or row width | `scenario.read_shipments` | the load stops; nothing from the file is stored |
| Business rules of an order (unknown customer or product, invalid amount) | `int_scn_rejection` | the order is kept out of the marts and listed in `mart_scn_quarantine` with its reason |
| Keys, grains, accepted values | dbt data tests | the build fails |
| Published mart shape | enforced dbt contracts on `mart_job_reliability`, `mart_scn_daily_revenue` | the model fails to build |
| Result equals the engine-free expectation | `tests/assert_revenue_matches_oracle` | the build fails |
| Keys and checks of the system of record | PostgreSQL constraints (`research/scenario_source.py`) | the transaction is rejected |

Great Expectations has two separate uses that share no configuration or result: the operational checks of the order
pipeline (`research/ge_validation.py`) and the detector under study (`src/etl_benchmark/quality/`). Only the second is
part of the benchmark.

Lineage from a source to a mart is the dbt graph. Lineage from a published estimate to its stored runs is
`fct_estimate_run` (grain: report, arm, run): the run directory, run folder, run digest and the SHA-256 of its result
file. `python research/elt_warehouse_report.py --db <db> --trace <mean>` counts them per estimate. The index is
`verification/evidence/report_lineage_*/lineage.csv.gz`, derived read only from the artifact store by
`research/report_lineage.py`; no report was edited. It is accepted only when it reproduces each arm's clusters.
The runs of the first three studies are replays at the registering commit (`run_origin = replay_reproduction`): the
original run files were lost, so those rows show a reproduction, not the original execution. The structural study's
replay completed four runs that had timed out originally; they belong to no published estimate.

## Is dbt worth its cost here

| Family | Judgement | Reason |
|---|---|---|
| Job operations | keep | three layers reused by two marts and the report; grain and accepted-value tests catch real shapes |
| Scenario | keep | contracts, quarantine and the oracle test are declared beside the SQL and shown in the lineage |
| Catalog and coverage | keep, thin | one-step models; their value is the documented dimension and the parity test, not transformation |
| Study estimates | restrict | a copy with tests; keep it as a lineage lookup and add no computation |

Costs: a second locked environment, about ten model files to maintain, and a subprocess in place of a function call. SQL
in plain DuckDB would be shorter for the catalog alone; it would lose the documented graph, the declared tests and the
contracts.

## Lakehouse table formats: not adopted

The warehouse is rebuilt in full from files that are themselves versioned (Git for committed facts, append-only logs for
jobs). It has no row-level upsert, no need for time travel beyond Git, one writer, and its schema changes are caught by
the schema test. Iceberg or Delta would add a catalog and a runtime and solve none of these. Revisit when a table is
updated in place by concurrent writers or outgrows a rebuild.
