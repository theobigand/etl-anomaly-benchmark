# Platform architecture

The current state. Decisions are in [decisions/](decisions) and [adr/](adr); generated references are in
[../reference/](../reference): [technologies](../reference/TECHNOLOGIES.md), [commands](../reference/COMMANDS.md),
[warehouse models](../reference/WAREHOUSE_MODELS.md), [modules and contracts](../reference/MODULES.md).

## Two parts that do not mix

The **scientific benchmark** (`src/etl_benchmark`, `experiments`, `research` studies, sealed records) produces the
thesis results from registered protocols. The **platform** (connectors, events, warehouse, orchestration,
observability, operational intelligence) runs on synthetic data and the project's own job records. No platform
component feeds a detector input, and Airflow, dashboards and the assistant cannot authorise a run:
`research/unit_executor.py` alone decides.

## Data flow

```mermaid
flowchart LR
  subgraph sources [synthetic sources]
    F[files] ; A[paginated API] ; P[(PostgreSQL)] ; E[order events]
  end
  E --> K[Kafka]
  F --> S[(ingestion sink, DuckDB)]
  A --> S
  P -- change capture --> S
  K --> S
  S -- run records --> W[(warehouse)]
  J[job ledgers and catalogues] --> W
  W -- dbt --> M[marts] --> BI[Superset, report]
  I[incident records] --> M
  I --> L[(Loki)] --> G[Grafana]
  MR[model registry] --> ML[(MLflow, derived copy)]
  R[sealed run records, read only] --> ML
```

Contracts are checked at ingestion (`research/connectors.py`): a record that fails is quarantined with a reason,
a duplicate is counted and not loaded, and position is committed with the rows.

## Control flow

| Path | Who starts it | Retry and recovery |
|---|---|---|
| Make and `platform/demo.sh` | a person | rerun; stages rebuild their output |
| Job runner (`tools/jobs.py`) | a person or a workflow | resumes from its ledger |
| Airflow DAGs | a manual trigger | one retry per task; writers of the warehouse take a lock |
| Kafka consumers | the event run | commit after the transaction; replay is idempotent |
| Model lifecycle | `make aiops` | gates, rollback to the previous version |

## Local interfaces (all on 127.0.0.1)

| Interface | Address | Stage |
|---|---|---|
| Airflow | :58080 | `orchestration` |
| Grafana | :53000 | `observability` |
| Prometheus, Loki, Tempo, Alloy | :59090, :53100, :53200, :52345 | `observability` |
| MLflow | :55000 | `mlflow` |
| Superset | :58088 | `bi` |
| Warehouse report and dbt lineage | `build/warehouse/report.html`, `build/warehouse/docs/static_index.html` | `warehouse` |

## Setup and demonstration

Needs `uv`, Docker for the service stages, and about 20 GB of free disk for the images.

```bash
platform/demo.sh env          # once
platform/demo.sh data         # then any stage; platform/demo.sh lists them
platform/demo.sh down         # containers and volumes of the demonstration only
```

Start one group of services at a time on a 16 GB machine. Container limits add up to about 8 GiB if every
profile runs together.

## What the demonstration owns

Container, volume and project names carry a number derived from the checkout's path (`etl-demo-<number>`,
`etl-bi-<number>`), so `down` in one copy does not reach another copy, the `etl-platform` project or the
`etl-records` project. A container that could not be created, because its name or port was taken, is not removed.
`clean` also deletes `build/demo`; `build/aiops` and `build/warehouse` stay, since the make targets share them.
Records reach Grafana some tens of seconds after `observability` returns.

## Troubleshooting

| Symptom | Cause and action |
|---|---|
| `environment missing` | run `platform/demo.sh env`, or set `PY` and `DBT_BIN` |
| port already allocated | another run is up: `platform/demo.sh status`, then `down`, or set `GRAFANA_PORT` and similar |
| DuckDB lock error | two writers of one file: stop Superset before rebuilding the warehouse |
| Grafana shows old or no records | run `observability` again and widen the time range |
| Kafka does not answer inside its container | the broker advertises the host address; probe from the host |

## Reproducibility

Sealed results: `uv.lock` for work, the Conda locks and `environment.yml` for restoration
([REPRODUCTION](../roadmap/REPRODUCTION_2026-12-24.md)). Platform: pinned images in `platform/compose.yaml`,
pinned dependency groups in `pyproject.toml`, synthetic data from fixed seeds. `make docs` rebuilds references,
deck and manuscript from one revision. Model files differ between operating systems in the last bits while
decisions agree ([AIOPS_SYSTEM](../roadmap/AIOPS_SYSTEM.md)).

## Operational intelligence is advisory

Incident records come from a simulator. No detector met both alert limits under workload change, the abstention
rule does not transfer to live signals, and nothing acts on a record ([DR-0009](decisions/DR-0009-advisory-operation-and-reserved-evidence.md)).
