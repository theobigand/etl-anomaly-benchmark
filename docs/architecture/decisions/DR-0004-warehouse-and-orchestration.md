# DR-0004: Research and operational warehouse, service levels and orchestration

Status: accepted, 2026-12-22. Approved by the owner with the platform milestone of 2026-12-22.

- One DuckDB warehouse modelled by dbt holds the dataset catalog, coverage, published study estimates, the project's own
  job records and the synthetic scenario. It copies values and computes no scientific result. Per family judgement and the
  lakehouse assessment: `docs/roadmap/WAREHOUSE.md`.
- Service levels are defined over the warehouse and project job records only: `docs/roadmap/SLO.md`.
- Airflow is an optional profile that calls the same stages as the command line and grants no authorization:
  `docs/roadmap/ORCHESTRATION.md`.

Current state of each component: [technology register](../technology_register.json).
