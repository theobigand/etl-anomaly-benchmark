# Reference order scenario (#467)

A seeded, synthetic order-processing system: the shared workload of the platform. Its evidence class is
"synthetic operational scenario"; its numbers are never pooled with benchmark results and support no
detector or production claim.

## Model and interfaces

| Source | Carries | Interface |
|---|---|---|
| System of record | customers, products, orders, order lines, order status | PostgreSQL, disposable database `etl_scn_*` |
| Change stream | `order_placed`, `order_paid`, `order_cancelled`, ordered by event time | JSON lines |
| Reference service | customers and products | local REST, `/customers`, `/products` |
| Partner | shipments | CSV file with a fixed header |

Money is in integer cents. A sink keeps the first row of each key, so repeated or reordered events give the
same result. The operational contract quarantines orders with an unknown customer or product or an invalid
amount; it is not the benchmark's detector.

## Workloads

| Workload | Requirement | Data | Output | Consumer | Decision it informs |
|---|---|---|---|---|---|
| Full load | rebuild the marts from scratch | all sources | daily revenue by customer tier; paid orders not shipped | the two incremental workloads (as reference) and the failure scenarios (#353) | whether a recovered or incremental state is correct |
| Micro-batch (500 events) | bounded delay without per-row commits | change stream, reference, partner file | the same two marts | failure scenarios (#353); engine comparison (#332) | what a crash leaves behind and what a replay repairs |
| Per event | commit each change on arrival | change stream | the same two marts | event delivery work (#348) | what a broker would have to preserve; no broker here |
| Concurrent source | several writers, atomic orders, no double payment | change stream into PostgreSQL, then one extract | the same two marts | contracts (#333), connectors (#352), orchestration (#468) | where integrity is enforced |

The consumers named by issue number other than #353 do not exist yet. Their workloads are not built beyond
the entry point above. The list of unshipped paid orders is the business output: the orders an operator
would follow up.

## Roles of the stores

PostgreSQL holds the system of record: concurrent writers, transactions across tables, foreign keys and
checks. DuckDB is the analytical sink: one writer, columnar queries. SQLite stays with job and link ledgers.

## Entry points for failure scenarios

The generated data is plain Python (drop, repeat, reorder or corrupt it), the partner file is text, and
`scenario_pipeline.load` takes a `fail` hook called before each commit.

## Failure scenarios

`scenario_failures.py` breaks one thing at a time (reference service down, renamed partner column, lost,
repeated or late events, unknown product, failed transformation, crash before commit, memory limit; with
PostgreSQL: refused connection, lock contention, constraint violation), checks that the recovered result
matches the expected one and writes each scenario's events. The existing incident grouping reads those
events in the tests; no dashboard or alert consumes them yet, and none of the scenarios runs under Airflow.

```sh
python research/scenario_failures.py --out <dir>
```

Since 2026-12-22 a tenth pipeline scenario breaks a warehouse load midway (the previous snapshot must stay) and every
record carries `recovery_seconds`, from the first failure seen to the recovered result. The warehouse loads the report
(`mart_scn_failure`), and Grafana shows the times and alerts on a scenario that did not recover. The Airflow DAG
`failure_scenarios` runs the stages; job-level failures under Airflow are in `docs/roadmap/ORCHESTRATION.md`.

## Sizes

Tiers of 1,000, 10,000, 100,000 and 1,000,000 orders are climbed until free disk falls below 20 GB, a tier
would take over 600 s (the last measured time, scaled by the size ratio), peak memory passes 6 GB or the engine fails. The per-event arrangement runs on the first
tier only. There is no size target.

## Run it

```sh
python research/scenario_pipeline.py --out <dir> --seed 1                # climb the tiers
python research/scenario_pipeline.py --out <dir> --orders 10000          # one size
PG_DSN=... python research/scenario_pipeline.py --out <dir> --orders 1000  # with the PostgreSQL source
```

Needs the `elt` and `research` dependency groups (DuckDB, PyArrow) and, for the source, `postgres`.
`platform/compose.yaml`, profile `relational`, starts a server.

## Recorded run

2026-12-22, MacBook Air M4 (16 GB), seed 1. Every arrangement matched the expected result at every tier.

| Orders | Events | Full load (s) | Micro-batch (s) | Per event (s) | PostgreSQL write, 4 writers (s) | Peak memory (GB) |
|---|---|---|---|---|---|---|
| 1,000 | 1,914 | 0.71 | 0.56 | 2.58 | 0.89 | 0.20 |
| 10,000 | 19,014 | 0.57 | 0.69 | not run | 8.72 | 0.25 |
| 100,000 | 190,079 | 0.98 | 2.26 | not run | 79.08 | 0.59 |

The climb stopped before 1,000,000 orders: at the measured rate that tier would take about 844 s. Each time
is one run; the arrangements do different work, so this is not an engine or arrangement comparison.
