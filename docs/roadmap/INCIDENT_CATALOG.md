# Operational fault scenarios and the incident manifest (#175)

`research/incident_catalog.py` generates a reproducible synthetic operational history from a seed and writes two separate
trees:

* `telemetry/events.jsonl`: the only thing a detector or a diagnostic may read, in the platform event schema
  (`run.started`, `stage.failed`, `run.failed`, `run.completed`). It carries no scenario identifier, no fault kind and none
  of the ground-truth vocabulary; `audit_telemetry` checks that.
* `ground_truth/incident_manifest.json`: one record per injected incident (`scenario_id`, `kind`, `component`, `runs`,
  `start_ns`, `end_ns`, `incidents`) and the digest of the telemetry it describes. Only `evaluation_labels` reads it, and
  it refuses a manifest whose digest does not match the telemetry or that breaks the schema (`validate_manifest`).

## Fault kinds

| Kind | What the telemetry shows | Runs affected |
|---|---|---|
| `failure` | one permanent processing failure | 1 |
| `timeout` | a slow transient infrastructure failure, then a recovery | 1 |
| `retry_storm` | 4 to 7 transient failures of one run, ten seconds apart | 1 |
| `delay` | a run that completes in 300 to 500 s against 3 to 6 s normally | 1 |
| `unavailability` | transient infrastructure failures of 2 to 4 runs in a row | 2 to 4 |
| `resource_pressure` | a slow transient infrastructure failure | 1 |
| `dependency_failure` | an upstream failure and a downstream failure that names its upstream run | 2 |

## Incident definition

An incident is the injected fault, not a log line. A retry storm of many failed attempts, an outage that fails several runs
and a dependency failure whose downstream run also fails are each **one** incident; the manifest records every affected
run under it and `incidents` is always 1 per scenario. No natural incident is invented and log severity is not ground
truth. These are synthetic operational scenarios: they say nothing about real-world incident rates and are not a
scientific benchmark.

The incident correlation (#181), root-cause (#182) and anomaly-detection work evaluate against this manifest and read the
telemetry only through `detector_view`.
