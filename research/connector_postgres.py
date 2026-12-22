"""PostgreSQL connector: watermark extraction and change capture from the write-ahead log (#352).

Capture uses a logical replication slot with the built-in ``test_decoding`` output, so changes
arrive in commit order and only for committed transactions. The slot is advanced after the sink
has committed: a crash in between redelivers, and the keyed sink absorbs it. A watermark on the
key is also offered, and misses a row whose transaction commits after a higher key was read.
Needs a server started with ``wal_level=logical``. Synthetic data, disposable databases.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import connectors as cn
import obs_events
import pg_relational as pg
import scenario as sc
import scenario_pipeline as sp
import scenario_source as source

LOG = logging.getLogger("etl.connectors")
_CHANGE = re.compile(r"^table public\.(\w+): (INSERT|UPDATE|DELETE): (.*)$", re.DOTALL)
_COLUMN = re.compile(r"(\w+)\[[^\]]+\]:('(?:[^']|'')*'|\S+)")


def parse(line: str) -> tuple[str, str, dict[str, Any]] | None:
    """(table, operation, column values) of one decoded change; None for begin and commit."""
    found = _CHANGE.match(line)
    if not found:
        return None
    table, operation, rest = found.groups()
    values: dict[str, Any] = {}
    for name, text in _COLUMN.findall(rest):
        if text.startswith("'"):
            values[name] = text[1:-1].replace("''", "'")
        else:
            values[name] = None if text == "null" else int(text)
    return table, operation, values


def create_slot(conn: Any, slot: str) -> None:
    conn.execute("select pg_create_logical_replication_slot(%s, 'test_decoding')", [slot])


def drop_slot(conn: Any, slot: str) -> None:
    conn.execute("select pg_drop_replication_slot(%s)", [slot])


def lag_bytes(conn: Any, slot: str) -> int:
    """Write-ahead log the server keeps because the consumer has not confirmed it."""
    return int(
        conn.execute(
            "select pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn)"
            " from pg_replication_slots where slot_name = %s",
            [slot],
        ).fetchone()[0]
    )


def apply_change(con: Any, table: str, operation: str, values: Mapping[str, Any]) -> None:
    if table not in sc.COLUMNS:
        return
    if operation == "DELETE":
        where = " and ".join(f"{name} = ?" for name in values)
        con.execute(f"delete from {table} where {where}", list(values.values()))
        return
    row = [values[name] for name in sc.COLUMNS[table]]
    if operation == "UPDATE":
        key = [k.strip() for k in source.KEYS[table].split(",")]
        where = " and ".join(f"{name} = ?" for name in key)
        con.execute(f"delete from {table} where {where}", [values[name] for name in key])
    cn.upsert(con, table, [row])


def capture(
    conn: Any, con: Any, slot: str, fail: Callable[[], None] | None = None, limit: int = 5000
) -> dict[str, Any]:
    """Apply the committed changes waiting in the slot, then confirm them to the server."""
    record = cn.run_record("postgres_capture")
    while True:
        rows = conn.execute(
            "select lsn::text, data from pg_logical_slot_peek_changes(%s, null, %s,"
            " 'include-xids', '0', 'skip-empty-xacts', '1')",
            [slot, limit],
        ).fetchall()
        if not rows:
            break
        changes = [change for _, data in rows if (change := parse(data))]
        with cn.transaction(con):
            for change in changes:
                apply_change(con, *change)
        if fail:
            fail()
        conn.execute("select pg_replication_slot_advance(%s, %s::pg_lsn)", [slot, rows[-1][0]])
        record["delivered"] += len(changes)
        record["loaded"] += len(changes)
    obs_events.emit(LOG, "stage.completed", stage="postgres_capture", rows=record["loaded"])
    return record


def extract_since(conn: Any, watermark: int) -> tuple[list[tuple[Any, ...]], int]:
    """Orders with a key above the watermark, and the new watermark."""
    rows = conn.execute(
        "select order_id, customer_id, ordered_at from orders where order_id > %s order by 1",
        [watermark],
    ).fetchall()
    return rows, rows[-1][0] if rows else watermark


def run(dsn: str, out: Path, data: Mapping[str, Any], writers: int = 4) -> dict[str, Any]:
    """Concurrent writers on a disposable source, captured into a sink while they write."""
    quarantined = {v["event_id"] for v in sc.violations(data)}
    clean = {**data, "events": [e for e in data["events"] if e["event_id"] not in quarantined]}
    path = out / "postgres_capture.duckdb"
    path.unlink(missing_ok=True)
    con = cn.open_sink(path)
    with source.source_database(dsn, data, "cdc") as name, pg.connect(dsn, name) as conn:
        create_slot(conn, "etl_cdc")
        try:
            cn.upsert(con, "customers", data["customers"])
            cn.upsert(con, "products", data["products"])
            cn.upsert(con, "shipments", data["shipments"])
            source.write_source(dsn, name, clean, writers)
            behind = lag_bytes(conn, "etl_cdc")
            record = capture(conn, con, "etl_cdc")
            record["lag_bytes_before"] = behind
            record["lag_bytes_after"] = lag_bytes(conn, "etl_cdc")
            record["matches_oracle"] = sp.marts(con) == sc.expected(data)
        finally:
            drop_slot(conn, "etl_cdc")
            con.close()
    return record
