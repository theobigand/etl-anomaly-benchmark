# Operational data models (#170)

`research/operational_models.py` loads a verified telemetry archive (`TELEMETRY_ARCHIVE.md`) into a DuckDB file that can be
queried without any live service. Base tables hold one row per distinct observation; the run and attempt models are views
over them, so a join cannot multiply a count.

| Model | Grain | Key | Timestamp | Notes |
|---|---|---|---|---|
| `log_event` | one distinct log event | `event_id` = digest of timestamp and line (32 hex) | `ts_ns`, event time in UTC nanoseconds | the same event exported twice is one row; ids absent from the event stay NULL |
| `span` | one traced operation | `(trace_id, span_id)` | `start_ns`, `end_ns` | a missing parent stays NULL |
| `metric_observation` | one sample of one series | `(series_key, ts_ns)` | sample time, converted without float rounding | `series_key` is the label set as sorted compact JSON |
| `source_archive` | one archived source file | `(source, sha256)` | `archived_at` | provenance: which archive and digest each row came from (`source_sha256`) |
| `task_attempt` (view) | one `run.started` and what followed it | `(run_key, attempt_no)` | `started_ns`, `ended_ns` | outcome `completed`, `failed` or `unknown` (no terminal event; never a success) |
| `workflow_run` (view) | one run | `run_key` | first and last attempt time | outcome `completed`, `recovered` (completed after an earlier attempt), `failed`, `unknown` |

`run_key` is the orchestrator run id when known, otherwise the pipeline run id. A run event with neither is not attributed to
a run and is counted by `unattributed_events`.

## Rules

* **Idempotent ingestion.** Every base table has a key and inserts skip existing keys, so ingesting the same or an
  overlapping archive adds only new rows. An archive that does not verify is refused; a line that is not an event is counted
  as `unparsed` and not loaded.
* **No inference of correlation.** A missing identifier stays NULL. `trace_links` reports, per run, whether its events name
  one trace (`unique`), several (`ambiguous`) or none; nothing is guessed.
* **Counters.** `counter_increase` sums rises and treats a drop as a reset (the new value is the increase since the reset);
  a series with fewer than two samples has no increase (NULL, not zero). A gauge or histogram must not be summed this way.
* **Populations are different.** Count runs, attempts, events, spans and samples from their own model; joining a run to its
  attempts keeps one row per attempt.
* **Scope.** Operational telemetry of the synthetic pipelines only; outside the scientific fingerprint (ADR-0001).

Tests (`research/tests/test_operational_models.py`) cover a success, a transient failure with recovery, a permanent
failure, an attempt with no end, run events without an id, several events per attempt, repeated and overlapping ingestion,
duplicate export, refused archives, trace links, counter resets and a single-sample series, and reopening the file.

## The project's own job records

`research/telemetry_jobs.py` (#466) loads what the job infrastructure itself wrote into four tables. This is telemetry of
the project's executions, kept apart from synthetic pipeline telemetry and from benchmark evidence; every row carries the
class `project_operational`. Sources are named on the command line and must lie below `--root`; nothing is discovered.

```
python research/telemetry_jobs.py --db warehouse.duckdb --root <directory> <ledger, attempts, events or STATUS.json>...
```

| Table | Grain and key | Source |
|---|---|---|
| `job_attempt` | one ledger or campaign attempt line, `(source, line_no)` | `tools.jobs` ledgers, campaign attempt logs |
| `job_event` | one structured job event, digest of source and line | `tools.jobs --events`, executor events |
| `job_seal` | one sealed run directory, `run_ref` | `STATUS.json` |
| `job_rejected` | one line of no known shape, `(source, line_no)` | any of the above |

Attempts, events and seals correlate on `batch`, `job_id`, `attempt` and `run_ref` (the run directory relative to
`--root`); `trace_id` links an event to its trace. Only allow-listed identifiers, counts, times and states are stored:
commands, error text, free-text reasons and paths outside the root are never written, and a failure is reduced to a closed
`failure_class`. Ledgers and attempt logs carry no timestamps, so durations exist only where events were recorded.
A line already ingested that later differs is refused, because the sources are append-only.
