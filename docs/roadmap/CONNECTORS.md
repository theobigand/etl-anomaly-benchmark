# Connectors of the reference scenario

Four ways data reaches the order marts, each with a contract, a test and a consumer (#352). Code:
`research/connectors.py` and `research/connector_postgres.py`. All data is synthetic. No credential
is stored: the API token and the database URL are given by the caller.

Run them: `python research/connectors.py --out build/ingest [--dsn <PostgreSQL with wal_level=logical>]`.
The command exits non-zero when a sink's marts differ from the engine-free oracle. `make warehouse`
runs it and publishes `mart_connector_delivery`; `PG_DSN=...` adds the capture connector.

| Connector | Requirement | Failure behaviour | Consumer |
|---|---|---|---|
| Partner file | A delivery is complete only when `<file>.sha256` matches it; the header is exact; each file is loaded once | Incomplete: deferred to the next run. Other header or field count: the whole file is refused. Rows breaking the Great Expectations contract: quarantined, with every broken rule counted; the other rows load | `shipments`, then `unshipped_paid_orders` |
| Reference API | Bearer token; cursor pages; `429` carries `Retry-After`; the latest row of a key wins | `401`/`403`: fail at once. `429`: wait as told, retry. `5xx`: bounded retries, then fail; committed pages and cursor are kept | `customers`, `products`, then `daily_revenue` |
| Event stream | Replayable by position; events carry a unique identifier and an event time | Rows, event identifiers and position commit in one transaction, so a crash resumes without loss or repeat. Duplicates skipped, contract breaks quarantined, events more than one hour late counted and applied | order tables, then both marts |
| PostgreSQL capture | Logical replication slot (`test_decoding`), commit order, committed changes only | The slot is advanced after the sink commits: a crash in between redelivers and keys absorb it. A lost connection fails the run; the next one continues from the slot | its own sink, checked against the oracle |

Incremental extraction by a key watermark is also offered (`extract_since`). It is cheaper and needs no
server setting, but it never sees updates or deletes and it misses a row whose transaction commits
after a higher key was read; the live test shows that case. Use capture when rows can change or when
writers are concurrent.

## Operating limits

- An unread replication slot makes the server keep write-ahead log without bound. Drop a slot that
  has no consumer; the run record holds the lag in bytes before and after.
- `test_decoding` is the server's example output plugin. It is enough for this scenario's integer and
  text columns; a general pipeline would use `pgoutput` or a capture tool.
- Capture does not report schema changes. A changed column fails the insert.
- The file and event connectors read a local directory and a JSON-lines log. A broker source is
  decided separately (#348) and feeds the same `apply_events`.
- Great Expectations is used here as an operational contract on a delivery. It is configured apart
  from the Great Expectations detector under study and shares no result with it.
