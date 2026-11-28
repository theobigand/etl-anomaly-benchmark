# Spark local mode and the cross-engine comparison (#144, #150)

`research/spark_elt.py` computes the mart of the synthetic ELT (`docs/roadmap/ELT.md`) on Spark in local mode (PySpark
4.3.0, JDK 21, one partition, no web interface, ADR-0003) from the `raw` Parquet stage that DuckDB wrote, and compares it
with the DuckDB mart. DuckDB stays the reference backend; no validated transform is replaced and nothing here supports a
claim of scalability.

```
platform/spark_check.sh        # two containers, a temporary directory, prints equivalence.json; exit 0 = equivalent
```

`<out>/spark_manifest.json` holds the Spark version and master, the **application id**, the SQL hash, the row count, the
digest of the Parquet part and the verdict. A failed run writes `<out>/spark_failure.json` (application id, error class,
scrubbed message of at most 300 characters) and raises `SparkError`, so the failure is retrievable for the observability
work. `<out>/equivalence.json` is the report of #150.

## Equivalence under stated tolerances

Equivalent means: the same tiers (the missing tier included), identical order counts and unit sums, and amounts within a
relative tolerance of 1e-9. Every difference is recorded. Two kinds of engine behaviour are accepted with their reason:

| Difference | Reason |
|---|---|
| ordering | an ascending sort puts the null tier last in DuckDB and first in Spark (seen on the real run) |
| float summation | sums of doubles can differ in the last bits when the summation order differs (none on the real run) |

A different schema, a missing or extra row, or a count or amount outside the tolerance is not accepted and makes the marts
not equivalent (exit code 1). Detection performance and backend execution performance are different questions: this
comparison covers results only, and timing and memory belong to #151.

Run on 2026-11-28 (seed 1, 500 rows): equivalent, with the single accepted ordering difference. This is one synthetic
mart, not an exhaustive dataset, detector, fault and backend matrix. The Spark run is a local script, not part of hosted
CI (it needs the JVM image); the logic is tested in the routine suite with a stand-in session.
