# Backend performance and resource measurement (#151)

`research/backend_benchmark.py` measures the wall time and the peak resident memory of the synthetic ELT on its two
backends, each run in a fresh child process of a small launcher (`wait4` gives the memory of that one child; on Linux a child
inherits the peak memory of a big parent, so the launcher keeps the figure to the command alone, checked with a 300 MB parent
that left a trivial command at 14 MB), and records the hardware, the configuration and the telemetry state of every run. Synthetic data only; it says
nothing about detection performance.

```
python research/backend_benchmark.py --output bench.json --repeats 3 --rows 1000 10000 100000 \
    --duckdb-python ~/.cache/etl-elt-venv/bin/python --spark     # Spark needs the compose `etl` image
```

## Hardware and configuration of the recorded run (2026-11-28)

| Item | Value |
|---|---|
| Machine | Apple Silicon Mac (arm64), macOS 27.2.1, 10 CPUs, 16 GiB RAM |
| Docker VM (Spark container) | 10 CPUs, 7.7 GiB; container limit 2 GiB |
| DuckDB backend | `elt_duckdb.py`, DuckDB 2.0.1, PyArrow 25, one thread, host Python 3.13 |
| Spark backend | `spark_elt.py`, PySpark 4.3.0, JDK 21, local mode `local[1]`, one shuffle partition, no web UI, container image `etl` |
| Repeats | 3 per backend and size; every run is kept in `bench.json` |
| Telemetry | **off for every run** (no OpenTelemetry exporter, no MLflow, no event handler beyond the defaults); the field is recorded per run |

The raw record is `docs/thesis-remediation/evidence/backend-benchmark-2026-11-28/bench.json`.

## Results (median of 3)

| Backend | Rows | Telemetry | Runs | Failed | Wall (s) | Peak memory |
|---|---:|---|---:|---:|---:|---|
| duckdb | 1,000 | off | 3 | 0 | 0.28 | 148 MB |
| duckdb | 10,000 | off | 3 | 0 | 0.31 | 161 MB |
| duckdb | 100,000 | off | 3 | 0 | 0.57 | 225 MB |
| spark | 1,000 | off | 3 | 0 | 4.95 | not measured (container client) |
| spark | 10,000 | off | 3 | 0 | 4.95 | not measured (container client) |
| spark | 100,000 | off | 3 | 0 | 4.97 | not measured (container client) |

## How to read it

* The DuckDB figure includes writing the synthetic Parquet stages and the manifest, so it measures the whole ELT run.
* The Spark figure is the container run of the mart only (reading the raw Parquet, the SQL, writing the Parquet and the
  comparison with the DuckDB mart); the data is prepared beforehand. It is dominated by the start of the JVM and Spark
  (about five seconds at every size here), so the three sizes do not separate the backends.
* Spark's peak memory is not reported: the child process of the measurement is the container client, not the JVM, and
  no figure is better than a wrong one.
* The sizes are small synthetic tables on one development machine with three repeats. This is **not** a claim about
  scalability, and no backend is called faster in general: DuckDB is the reference backend and Spark is a second
  backend for the equivalence check of #150.
* The cost of the instrumentation itself (telemetry on against off) is the question of #166 and is not measured here.
