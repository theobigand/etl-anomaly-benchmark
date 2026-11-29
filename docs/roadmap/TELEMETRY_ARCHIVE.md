# Telemetry archive (#169)

`research/telemetry_archive.py` archives operational telemetry from the backends so it can be analysed without live
services. Each `Source` is one query (Loki LogQL, Tempo trace identifiers, Prometheus PromQL range, or any callable);
`archive` writes one JSON-lines file per source and a `manifest.json`; `verify` and `load` work from the files alone.

## Manifest, per source

Backend and query; the window asked for; archive time; schema (field names); event-time field and its min and max;
sampling (query limit and whether it was reached, so a truncated archive says so); drops; versions; row count; SHA-256;
retention note; access used (read-only query API on the loopback interface, no credential).

## Rules

* **Query APIs only.** No dashboard scraping, no credential stored. An unreachable backend is a transient infrastructure
  failure and nothing is written for it; the archive is built in a `.partial` directory and replaced whole.
* **No ground truth.** A record whose field names or text name a ground-truth concept (`obs_redaction` vocabulary) is
  dropped and counted in `drops`; secrets are scrubbed before writing. Loki stream labels are stored under `stream`,
  because the word `labels` itself is in the ground-truth vocabulary.
* **Offline verification.** `verify` recomputes digests, row counts and schemas and reports every difference.
* **Scope.** Operational data of the synthetic pipelines only; not an archive of the scientific benchmark, and it sits
  outside the scientific fingerprint.

The end-to-end check (`platform/e2e_check.py`) archives the logs, trace and metrics of the successful run and verifies the
archive without the services. Retention of the backends is 2 to 48 hours, so an archive must be taken within that
window; the archive itself is kept as repository evidence only when it is committed.
