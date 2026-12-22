# Engine and arrangement comparison: results

Protocol, recorded before the first run: [ENGINE_PROTOCOL](ENGINE_PROTOCOL.md). Run on 2026-12-22, one
Apple M4 machine, Linux containers with 4 CPUs and 4 GB. Synthetic data; engineering measurement only.
Records: `verification/evidence/engine_comparison_2026-12-22/`. Every tier that was timed gave the same
result on every engine that ran it.

## Median warm end-to-end seconds at 10 000 000 rows

| Family | DuckDB | pandas | Spark | PostgreSQL |
|---|---:|---:|---:|---:|
| Wide aggregation | 2.25 | out of memory | out of memory | out of memory |
| Large join | 0.43 | 1.47 | 6.9 | 11.8 |
| Skewed join | 0.37 | 1.36 | 6.5 | 10.2 |
| Window functions | 2.22 | 10.4 | 10.1 | 19.2 |
| Nested records | 0.38 | out of memory | 2.30 | out of memory |
| Partitioned Parquet | 0.012 | 0.059 | 0.35 | 11.8 |
| Incremental upsert | 1.90 | 0.42 | 4.4 | 15.9 |
| Data quality profile | 0.93 | 1.17 | out of memory | 14.1 |
| Micro-batch windows | 0.39 | 0.41 | 8.1 | 3.1 |
| Ingestion with rules | 9.0 | 0.41 | 5.1 | 45.4 |

All sizes, cold times, ranges and peak memory come from
`python research/engine_comparison.py summary <dir>` over the records.

## Size and failures

- DuckDB failed at no tier: it finished every family at its largest tier (100 000 000 rows, and
  1 000 000 000 for partitioned reads).
- Within 4 GB, pandas, Spark and PostgreSQL ran out of memory at 100 000 000 rows or earlier in most
  families; PostgreSQL also exceeded 300 s on the upsert. Exceptions: all finished the micro-batch
  windows at 100 000 000, Spark finished partitioned reads at 1 000 000 000.
- Spark's start adds about 5 s to every cold run.
- These limits belong to this container size. They say nothing about a cluster.

## ETL, ELT and hybrid into a PostgreSQL serving table

| Rows | ETL (transform in pandas) | Hybrid (clean in DuckDB, join in PostgreSQL) | ELT (all in PostgreSQL) |
|---:|---:|---:|---:|
| 100 000 | 0.014 s | 0.09 s | 0.09 s |
| 1 000 000 | 0.06 s | 0.47 s | 0.76 s |
| 10 000 000 | 0.81 s, 0.1 GB server | 5.1 s, 2.1 GB | 10.4 s, 2.7 GB |

All three ran out of memory at 100 000 000. ETL is fastest because only the three result rows reach the
server; it also leaves nothing in the target to re-transform or audit. ELT keeps the delivered rows and
enforces rules where they are stored, at the cost of loading them. The hybrid sits between. The platform
keeps ELT over DuckDB for analytics (the warehouse) and the constrained PostgreSQL source for records.

## Roles

| Engine | Role from these measurements |
|---|---|
| DuckDB | default analytical engine |
| pandas | small in-memory steps and feature code already written for it; not for wide or large inputs |
| PostgreSQL | system of record and serving table; not for analytical scans of large tables |
| Spark | no family where it is preferred on one machine; kept only as the tested equivalence path, with no scaling claim |

## Routing

A rule choosing between pandas and DuckDB met the speed conditions on held-out data and was rejected:
see [DR-0006](../architecture/decisions/DR-0006-engine-routing.md).

## Not compared

pandas and Spark apply the ingestion rules as filters and merge in memory; DuckDB and PostgreSQL enforce
declared keys and checks. Their faster times on upsert and ingestion therefore buy a weaker guarantee.
PostgreSQL ran without indexes beyond keys. The page cache could not be dropped, and load on the virtual
machine is only recorded, not controlled.
