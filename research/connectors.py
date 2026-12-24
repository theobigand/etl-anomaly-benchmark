"""Connectors of the reference scenario: partner file, reference API and event stream (#352).

Each one loads the scenario sink that builds the two order marts, is safe to run again, and
returns a run record (what was delivered, loaded, quarantined, deferred or retried) that the
warehouse reads. The PostgreSQL connector is ``connector_postgres``. Requirements and failure
behaviour: ``docs/roadmap/CONNECTORS.md``. Synthetic data only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import logging
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import obs_events
import obs_failures
import scenario as sc
import scenario_pipeline as sp

LOG = logging.getLogger("etl.connectors")
POLICY = obs_failures.Policy(max_attempts=5, base_delay_s=0.01, max_delay_s=1, deadline_s=30)
#: a new event this far behind the newest of its stream is counted as late; it is still applied
LATENESS = timedelta(hours=1)
#: tables whose rows a source may change later; the others keep the first row of each key
MUTABLE = ("customers", "products")

#: the operational Great Expectations contract of the partner file; violating rows are quarantined
FILE_CONTRACT = (
    ("order_id_missing", "ExpectColumnValuesToNotBeNull", {"column": "order_id"}),
    (
        "order_id_not_a_number",
        "ExpectColumnValuesToMatchRegex",
        {"column": "order_id", "regex": r"^[0-9]+$"},
    ),
    ("order_id_repeated", "ExpectColumnValuesToBeUnique", {"column": "order_id"}),
    (
        "unknown_carrier",
        "ExpectColumnValuesToBeInSet",
        {"column": "carrier", "value_set": list(sc.CARRIERS)},
    ),
    (
        "shipped_at_not_a_time",
        "ExpectColumnValuesToMatchRegex",
        {"column": "shipped_at", "regex": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$"},
    ),
)


class AuthenticationFailure(obs_failures.ProcessingFailure):
    """The service refused the credential; retrying cannot help."""


class SchemaRefused(obs_failures.DataQualityFailure):
    """A delivery whose header is not the agreed one is refused whole."""


def run_record(connector: str, **counts: Any) -> dict[str, Any]:
    """Counts of records, except refused, deferred and duplicated files, which count deliveries."""
    fields = ("delivered", "loaded", "quarantined", "duplicates", "deferred", "refused", "late")
    record: dict[str, Any] = {"connector": connector, "retries": 0, "reasons": {}}
    record.update(dict.fromkeys(fields, 0))
    record.update(counts)
    return record


def upsert(con: Any, table: str, rows: Sequence[Sequence[Any]]) -> None:
    """Insert, keeping the newest row of a mutable table and the first row of the others."""
    if not rows:
        return
    marks = ", ".join("?" * len(sc.COLUMNS[table]))
    if table in MUTABLE:
        con.executemany(f"insert or replace into {table} values ({marks})", [list(r) for r in rows])
        return
    # one statement for all rows: a statement costs far more than a row, and a backlog must drain
    values = ", ".join([f"({marks})"] * len(rows))
    con.execute(f"insert or ignore into {table} values {values}", [v for r in rows for v in r])


@contextmanager
def transaction(con: Any) -> Iterator[None]:
    con.execute("begin")
    try:
        yield
        con.execute("commit")
    except BaseException:
        con.execute("rollback")
        raise


def open_sink(path: Path | str) -> Any:
    """The scenario sink plus what connectors must remember, in the same transactions as rows."""
    con = sp.open_sink(path)
    con.execute("create table if not exists ingested_file (digest varchar primary key)")
    con.execute("create table if not exists applied_event (event_id varchar primary key)")
    con.execute(
        "create table if not exists stream_offset (stream varchar primary key, position bigint)"
    )
    return con


# --- partner file ------------------------------------------------------------------------------


def deliver(inbox: Path, name: str, text: str) -> None:
    """The producer's side of the file contract: the data first, then its digest marker."""
    inbox.mkdir(parents=True, exist_ok=True)
    data = text.encode()
    (inbox / name).write_bytes(data)
    (inbox / f"{name}.sha256").write_text(hashlib.sha256(data).hexdigest() + "\n")


def check_rows(rows: list[list[str]]) -> dict[int, list[str]]:
    """Row number to broken rules, by Great Expectations over the delivery as text."""
    import great_expectations as gx
    import pandas as pd
    from great_expectations import expectations as gxe

    frame = pd.DataFrame(rows, columns=list(sc.COLUMNS["shipments"]), dtype=object)
    frame = frame.where(frame != "", None)
    context = gx.get_context(mode="ephemeral")
    context.variables.progress_bars = {"globally": False}
    batch = (
        context.data_sources.add_pandas(name="pandas")
        .add_dataframe_asset(name="asset")
        .add_batch_definition_whole_dataframe(name="batch")
        .get_batch(batch_parameters={"dataframe": frame})
    )
    broken: dict[int, list[str]] = {}
    for reason, name, arguments in FILE_CONTRACT:
        result = batch.validate(getattr(gxe, name)(**arguments), result_format="COMPLETE")
        if not result.success and not result.result.get("unexpected_index_list"):
            raise obs_failures.ProcessingFailure(f"the {reason} check could not run")
        for index in result.result.get("unexpected_index_list") or []:
            broken.setdefault(int(index), []).append(reason)
    return broken


def _read_delivery(data: bytes) -> list[list[str]]:
    reader = csv.reader(io.StringIO(data.decode()))
    header = next(reader, [])
    if tuple(header) != sc.COLUMNS["shipments"]:
        raise SchemaRefused(f"partner file schema changed: {header}")
    rows = list(reader)
    if any(len(row) != len(header) for row in rows):
        raise SchemaRefused("partner file has a row with the wrong number of fields")
    return rows


def ingest_files(inbox: Path, con: Any) -> dict[str, Any]:
    """Load every complete, unseen delivery; incomplete ones wait for the next run."""
    record = run_record("file")
    for path in sorted(inbox.glob("*.csv")):
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        marker = path.with_name(path.name + ".sha256")
        if not marker.is_file() or marker.read_text().strip() != digest:
            record["deferred"] += 1
            obs_events.emit(LOG, "stage.retrying", stage="file", failure_class="infrastructure")
            continue
        if con.execute("select 1 from ingested_file where digest = ?", [digest]).fetchone():
            record["duplicates"] += 1
            continue
        try:
            rows = _read_delivery(data)
            broken = check_rows(rows) if rows else {}
        except SchemaRefused as error:
            record["refused"] += 1
            record["reasons"]["schema"] = record["reasons"].get("schema", 0) + 1
            obs_failures.log_failure(
                LOG, "file", error, attempt=1, max_attempts=1, final_status="failed"
            )
            continue
        good = [(int(r[0]), r[1], r[2]) for i, r in enumerate(rows) if i not in broken]
        for reasons in broken.values():
            for reason in reasons:
                record["reasons"][reason] = record["reasons"].get(reason, 0) + 1
        record["delivered"] += len(rows)
        with transaction(con):
            upsert(con, "shipments", good)
            con.execute("insert into ingested_file values (?)", [digest])
        record["loaded"] += len(good)
        record["quarantined"] += len(broken)
    obs_events.emit(LOG, "stage.completed", stage="file", rows=record["loaded"])
    return record


# --- reference API -----------------------------------------------------------------------------


@contextmanager
def mock_api(
    resources: Mapping[str, Sequence[Sequence[Any]]],
    token: str,
    page_size: int = 50,
    faults: Sequence[int] = (),
) -> Iterator[str]:
    """A local service: ``GET /<resource>?after=<sequence>``, one page at a time.

    ``faults`` are the status codes of the next requests, consumed one per request; 0 is normal.
    """
    pending = list(faults)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: Any, headers: Mapping[str, str] = {}) -> None:  # noqa: B006
            self.send_response(status)
            for key, value in {"Content-Type": "application/json", **headers}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self) -> None:
            url = urlparse(self.path)
            status = pending.pop(0) if pending else 0
            if self.headers.get("Authorization") != f"Bearer {token}":
                return self._send(401, {"error": "bad token"})
            if status:
                return self._send(status, {"error": status}, {"Retry-After": "0.02"})
            rows = resources.get(url.path.strip("/"))
            if rows is None:
                return self._send(404, {"error": "unknown resource"})
            after = int(parse_qs(url.query).get("after", ["0"])[0])
            page = [list(r) for r in rows[after : after + page_size]]
            last = after + len(page)
            self._send(200, {"rows": page, "next": last, "more": last < len(rows)})

        def log_message(self, *args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def _page(url: str, token: str, sleep: Callable[[float], None]) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise AuthenticationFailure(f"HTTP {error.code} from the reference service") from error
        if error.code == 429:
            sleep(float(error.headers.get("Retry-After", "1")))
        if error.code == 429 or error.code >= 500:
            raise obs_failures.InfrastructureFailure(f"HTTP {error.code}") from error
        raise obs_failures.ProcessingFailure(f"HTTP {error.code}") from error


def ingest_api(
    url: str,
    token: str,
    con: Any,
    cursors: dict[str, int],
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Pull the pages after each cursor; a cursor moves only once its page is committed."""
    record = run_record("api")
    calls = {"n": 0}
    for resource in MUTABLE:
        while True:

            def call(resource: str = resource) -> dict[str, Any]:
                calls["n"] += 1
                return _page(f"{url}/{resource}?after={cursors.get(resource, 0)}", token, sleep)

            pages_before = calls["n"]
            page = obs_failures.run_with_retries(
                call, stage=f"api.{resource}", policy=POLICY, idempotent=True, logger=LOG
            )
            record["retries"] += calls["n"] - pages_before - 1
            with transaction(con):
                upsert(con, resource, page["rows"])
            cursors[resource] = page["next"]
            record["delivered"] += len(page["rows"])
            record["loaded"] += len(page["rows"])
            if not page["more"]:
                break
    obs_events.emit(LOG, "stage.completed", stage="api", rows=record["loaded"])
    return record


# --- event stream ------------------------------------------------------------------------------


def log_source(path: Path) -> Callable[[int, int], list[tuple[int, dict[str, Any]]]]:
    """A replayable stream kept as JSON lines; a position is a line number."""

    def poll(position: int, limit: int) -> list[tuple[int, dict[str, Any]]]:
        with path.open() as handle:
            return [
                (number + 1, json.loads(line))
                for number, line in enumerate(handle)
                if position <= number < position + limit
            ]

    return poll


def apply_events(
    con: Any,
    stream: str,
    batch: Sequence[tuple[int, Mapping[str, Any]]],
    record: dict[str, Any],
    seen: dict[str, str],
    fail: Callable[[], None] | None = None,
) -> None:
    """One transaction: the rows, the event identifiers and the position, or none of them."""
    reference = {
        name: con.execute(f"select * from {name}").fetchall() for name in ("customers", "products")
    }
    events = [dict(e) for _, e in batch]
    bad = {v["event_id"]: v["reasons"] for v in sc.violations({**reference, "events": events})}
    loaded: dict[str, list[Sequence[Any]]] = {}
    with transaction(con):
        for event in events:
            record["delivered"] += 1
            known = con.execute(
                "select 1 from applied_event where event_id = ?", [event["event_id"]]
            ).fetchone()
            if known:
                record["duplicates"] += 1
            elif event["event_id"] in bad:
                record["quarantined"] += 1
                for reason in bad[event["event_id"]]:
                    record["reasons"][reason] = record["reasons"].get(reason, 0) + 1
            else:
                newest = seen.get(stream, event["event_time"])  # lateness is per stream
                if datetime.fromisoformat(event["event_time"]) < (
                    datetime.fromisoformat(newest) - LATENESS
                ):
                    record["late"] += 1
                seen[stream] = max(newest, event["event_time"])
                for table, rows in sc.rows_of([event]).items():
                    loaded.setdefault(table, []).extend(rows)
                con.execute("insert into applied_event values (?)", [event["event_id"]])
                record["loaded"] += 1
        for table, rows in loaded.items():
            upsert(con, table, rows)
        if fail:
            fail()
        con.execute("insert or replace into stream_offset values (?, ?)", [stream, batch[-1][0]])


def position(con: Any, stream: str) -> int:
    row = con.execute("select position from stream_offset where stream = ?", [stream]).fetchone()
    return row[0] if row else 0


def consume(
    poll: Callable[[int, int], list[tuple[int, dict[str, Any]]]],
    con: Any,
    stream: str,
    batch_size: int = 500,
    fail: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Apply everything after the committed position; a restart resumes there."""
    record = run_record("events")
    seen: dict[str, str] = {}
    while batch := poll(position(con, stream), batch_size):
        apply_events(con, stream, batch, record, seen, fail)
    obs_events.emit(LOG, "stage.completed", stage="events", rows=record["loaded"])
    return record


# --- the ingestion run -------------------------------------------------------------------------


def run(out: Path, seed: int, orders: int, dsn: str | None = None) -> dict[str, Any]:
    """Feed the sink from the file, the API and the stream and compare its marts with the oracle.

    With ``dsn`` the orders also pass through PostgreSQL and are captured from its write-ahead log
    into a second sink.
    """
    out.mkdir(parents=True, exist_ok=True)
    data = sc.generate(seed, orders)
    con = open_sink(out / "ingest.duckdb")
    try:
        with mock_api({k: data[k] for k in MUTABLE}, "scenario-token", faults=(429, 0, 503)) as url:
            records = [ingest_api(url, "scenario-token", con, {})]
        half = len(data["shipments"]) // 2
        inbox = out / "inbox"
        deliver(inbox, "shipments_1.csv", sc.shipments_csv(data["shipments"][:half]))
        deliver(inbox, "shipments_2.csv", sc.shipments_csv(data["shipments"][half:]))
        records.append(ingest_files(inbox, con))
        log = out / "events.jsonl"
        log.write_text("".join(line + "\n" for line in sc.event_lines(data["events"])))
        records.append(consume(log_source(log), con, f"orders-{seed}-{orders}"))
        matches = {"files_api_events": sp.marts(con) == sc.expected(data)}
    finally:
        con.close()
    if dsn:
        import connector_postgres

        records.append(connector_postgres.run(dsn, out, data))
        matches["postgres_capture"] = records[-1].pop("matches_oracle")
    with (out / "connector_runs.jsonl").open("a") as handle:
        handle.writelines(
            json.dumps({**r, "batch": f"{seed}-{orders}"}, sort_keys=True) + "\n" for r in records
        )
    return {"records": records, "matches_oracle": matches}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--orders", type=int, default=1000)
    parser.add_argument("--dsn", help="PostgreSQL with wal_level=logical")
    args = parser.parse_args(argv)
    result = run(args.out, args.seed, args.orders, args.dsn)
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0 if all(result["matches_oracle"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
