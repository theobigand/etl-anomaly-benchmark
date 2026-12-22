# DR-0006: no automatic engine routing

Status: approved by the owner, 2026-12-22 (#358). Evidence: [engine comparison](../../roadmap/ENGINE_COMPARISON.md).

## Decision

No router is built. Analytical work runs on DuckDB; pandas stays where a step already works on small
data frames; PostgreSQL holds records and serving tables; Spark keeps its equivalence path only.

## The rule that was tested

Fixed from seed 1 before the held-out run: pandas for incremental upserts, relational ingestion and
joins up to 100 000 rows, DuckDB otherwise. On seed 2 at 300 000 and 3 000 000 rows, which the rule had
not seen, its ten families took 2.03 s in total against 4.35 s for DuckDB alone (53 % less), and it was
never slower than DuckDB on any family. The two numeric conditions of the protocol are therefore met.

## Why it is still rejected

The whole gain comes from upsert and ingestion, where pandas merges and filters in memory while DuckDB
maintains a keyed table and enforces the rules: the two do not give the same guarantee, although their
result tables are equal. The protocol's conditions were necessary, not sufficient, and did not mention
this; the objection was written down after the seed 1 results and before the held-out ones. No
workload of the platform accepts unenforced keys for speed, so the router would have no consumer. The
times at stake are under two seconds a run. A router would add a second code path for each operation,
with its own failure behaviour.

## Reopen when

A workload appears that needs only the in-memory result, at a size where the difference matters, or a
family is found where the best engine changes with size among engines giving the same guarantee.
