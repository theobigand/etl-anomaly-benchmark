# DR-0010: Apache Superset as an optional exploration surface over the warehouse

Status: approved by the owner, 2026-12-25 (#350).

## Questions and the surface that answers them

| Question class | Committed reports | Grafana | Gap before this record |
|---|---|---|---|
| Scientific results, comparisons, uncertainty | manuscript, decks, reports | no | none |
| Service levels, job reliability, logs, incidents over time | no | yes | none |
| Ad-hoc SQL over warehouse marts | no | no | yes |
| Cross-filtering and drill-down by dimension | no | no | yes |
| Business reporting over the order scenario | no | no | yes |
| Corpus inventory by kind and exposure | warehouse report | no | ad-hoc only |

## Decision

Superset 6.1.0 runs only on demand (`platform/demo.sh bi`), reads the DuckDB warehouse file read-only and keeps
its own metadata in SQLite. No database is added. Three dashboards are created from code
(`platform/bi/provision.py`) over marts only. Study estimates are not loaded, so there is no second place for
scientific results.

## Alternatives

| Option | Outcome |
|---|---|
| No BI tool | rejected: the three gaps would stay, and SQL would mean the command line |
| Metabase | not chosen: DuckDB comes through a partner driver on a Java image (AGPL-3.0); dashboards as code go through its API |
| DuckDB local UI | not chosen: queries and summaries, no saved dashboards or cross-filtering |
| Grafana with a DuckDB plugin | not chosen: a community plugin, and it would mix reporting into the operations view |

Metabase and the DuckDB UI were assessed from documentation only; neither was run.

## Verified on 2026-12-25 (Apple Silicon)

Ten charts returned rows; a click on one tier filtered the other charts of the order dashboard; a `CREATE TABLE`
through SQL Lab was refused; memory was 347 MiB at rest of a 1.5 GiB limit; image 1.3 GB before the DuckDB layer.
The image needs the Python 3.11 variant because DuckDB 2.0.1 does not support 3.10.

## Limits

Datasets cover the marts only, but SQL Lab can read every table of the warehouse. The connection refuses writes
and any file of the container (`COPY`, `read_text`, `ATTACH`); provisioning checks both. Single local user, SQLite metadata, plain HTTP on 127.0.0.1. The warehouse must be rebuilt while Superset is
stopped, since DuckDB allows one writing process. Without the profile nothing else changes.
