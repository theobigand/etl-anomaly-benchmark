# DR-0003: Technology evaluation criteria and the standing stack

Status: accepted, 2026-12-11. Component facts remain in ADR-0001 to ADR-0017.

## Criteria

A candidate is scored on: functional need named by an issue; correctness evidence; linux/arm64 and Apple Silicon support; resource use on the
16 GB MacBook Air M4 (measured, not quoted); licence (free software, AGPL images only unmodified and local); maintainability; integration cost with the
existing stack; operational value. A candidate with no measured need stays a record, not a dependency.

## Adoption policy (approved by the owner, 2026-12-21)

The criteria above rank candidates; no numeric score is computed. Whether a technology is integrated is judged by the policy and
table in [PLATFORM_DIRECTION_2026-12-21.md](../../roadmap/PLATFORM_DIRECTION_2026-12-21.md).

## Standing stack (kept)

DuckDB and Parquet (local ELT), dbt Core, Spark in local mode (comparison engine), PostgreSQL (relational integrity), Great Expectations (contracts and
a benchmark baseline), Airflow (orchestration), MLflow (tracking, to become the registry in the MLOps issue), OpenTelemetry with Alloy, Loki,
Tempo, Prometheus and Grafana (observability), structlog, Docker Compose profiles with resource limits.

## Open evaluations (decided by measurement in their issues, not here)

| Question | Candidates | Issue |
|---|---|---|
| Event backbone and streaming engine | Kafka-compatible broker (Apache Kafka KRaft, Redpanda), Spark Structured Streaming, a DuckDB-based micro-batch loop | IN-02 |
| Lakehouse table format | Apache Iceberg, Delta Lake, plain partitioned Parquet | IN-04 |
| BI tool | Metabase, Apache Superset, Tableau (not free), others | BI-01 |
| Log template mining | in-repo miner, Drain3, embeddings | OB-03 |
| Hyperparameter optimisation | Optuna, scikit-optimize, in-house nested search | E-04 |

The existing records already show that adding a technology does not add maturity. The DuckDB and Spark timings recorded so far cover different scopes and environments and are not a comparison (#332).
A candidate is adopted only when its issue shows a result the standing stack cannot give.

## Verification

Each adoption adds a component record or a design record, an optional dependency group or container profile, a smoke check that starts it live, and
a resource measurement; a claim of "integrated" needs a live end-to-end run, not an import check.
