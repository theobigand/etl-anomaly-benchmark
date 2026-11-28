# Instrumentation overhead of the tracked pipeline (#166)

`platform/overhead_check.py` runs the synthetic ELT and dbt pipeline (`research/elt_pipeline.py`) in the `etl-e2e-pipeline`
image under two conditions that differ only in telemetry. **Off**: no exporter (`OTEL_SDK_DISABLED=true`), spans and
metrics are no-ops. **On**: the pipeline runs under `opentelemetry-instrument` and exports traces and metrics over OTLP/HTTP
to a collector that is a small server of the script on the host, so the cost of delivery is included; the collector
received 29 trace and 106 metric requests over the whole experiment, which proves the condition. The
conditions alternate run by run. Logging is the pipeline's default in both.

```
platform/e2e_check.sh                      # builds the image (any run of it is enough)
python platform/overhead_check.py --output overhead.json --repeats 10 --rows 1000 20000
```

## Result (median of 10 runs per condition, 2026-11-28)

Hardware: Apple Silicon Mac, 10 CPUs, 16 GiB; Docker VM 10 CPUs, 7.7 GiB; container limit 1 GiB. Memory and CPU are the
cgroup counters of the whole container (`memory.peak`, `cpu.stat`), so they include the interpreter, DuckDB, dbt and the
OpenTelemetry SDK.

| Rows | Wall off (s) | Wall on (s) | Wall overhead | CPU off (s) | CPU on (s) | CPU overhead | Peak memory off (MB) | Peak memory on (MB) | Memory overhead |
|---:|---:|---:|---|---:|---:|---|---:|---:|---|
| 1,000 | 4.93 | 5.34 | +0.41 s (8.2 %) | 3.93 | 4.52 | +14.8 % | 287 | 333 | +46 MB (16.0 %) |
| 20,000 | 5.04 | 5.38 | +0.33 s (6.6 %) | 4.00 | 4.58 | +14.5 % | 350 | 397 | +46 MB (13.3 %) |

Throughput (rows over wall time, median): 203 to 187 rows/s at 1,000 rows and 3965 to 3720 rows/s at 20,000 rows (off to on). Bytes written
by the run are equal in both conditions (3.8 and 4.6 MB); telemetry stored nothing in the
container (the traces and metrics went to the collector).

## How to read it

* The cost is about 0.3 to 0.4 s of wall time, 0.6 s of CPU and 46 MB of memory per run, nearly the same at both sizes. With only two
  sizes this suggests a mostly fixed cost (loading the SDK, starting the exporter, flushing at exit) rather than a cost per
  row, but two sizes do not establish it. Percentages are large because the run is short (about five seconds, most of it
  container start, imports and dbt).
* One "on" run at 20,000 rows took 13.4 s against a median of 5.4 s; it is kept in `overhead.json`
  and left out of the median by the median itself. It is not explained here.
* One machine, a small synthetic table, ten repeats. This is a measurement for this pipeline, not a claim about
  OpenTelemetry in general, and not multiplied across the scientific benchmark (a non-goal of the issue).
* The scripts of #151 (`docs/roadmap/BACKEND_BENCHMARK.md`) ran with telemetry off; their numbers are the baseline of the
  "off" column in kind, not in value.
