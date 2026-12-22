"""Run the reference scenario: source interfaces, three processing arrangements, records (#467).

DuckDB is the analytical sink of every arrangement (one writer). PostgreSQL, when a DSN is given, is
the system of record: it takes concurrent writers inside transactions and enforces the keys and
checks. ``fail`` hooks and the plain data arguments are the entry points for the failure scenarios.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import shutil
import sys
import threading
import time
import urllib.request
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import elt_duckdb
import scenario as sc
import scenario_source as source

#: arrangement name -> events per commit (None: the whole source at once)
ARRANGEMENTS: dict[str, int | None] = {"batch": None, "micro_batch": 500, "event": 1}
_TYPES = {"sku": "VARCHAR", "tier": "VARCHAR", "status": "VARCHAR", "carrier": "VARCHAR",
          "ordered_at": "VARCHAR", "shipped_at": "VARCHAR"}  # fmt: skip
PAID = (
    "select order_id from order_status where status = 'paid' except "
    "select order_id from order_status where status = 'cancelled'"
)
MARTS = {
    "daily_revenue": f"""
        select substr(o.ordered_at, 1, 10) as day, c.tier, count(distinct o.order_id),
               sum(l.qty * l.unit_price_cents)::bigint
        from orders o join customers c using (customer_id) join order_lines l using (order_id)
        where o.order_id in ({PAID}) group by 1, 2 order by 1, 2""",
    "unshipped_paid_orders": f"""
        select order_id from ({PAID}) where order_id not in (select order_id from shipments)
        order by 1""",
}


@contextmanager
def reference_api(data: Mapping[str, Any]) -> Iterator[str]:
    """A local REST service for the reference data: ``/customers`` and ``/products``."""
    bodies = {f"/{name}": json.dumps(data[name]).encode() for name in ("customers", "products")}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = bodies.get(self.path)
            self.send_response(404 if body is None else 200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body or b"{}")

        def log_message(self, *args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def fetch(url: str) -> list[tuple[Any, ...]]:
    with urllib.request.urlopen(url, timeout=10) as response:
        return [tuple(row) for row in json.load(response)]


def open_sink(path: Path | str) -> Any:
    """The DuckDB sink with its keys; reopening an existing file keeps what was committed."""
    import duckdb

    con = duckdb.connect(str(path))
    for table, columns in sc.COLUMNS.items():
        spec = ", ".join(f"{c} {_TYPES.get(c, 'BIGINT')}" for c in columns)
        con.execute(
            f"create table if not exists {table} ({spec}, primary key ({source.KEYS[table]}))"
        )
    return con


def load(con: Any, tables: Mapping[str, sc.Rows], fail: Callable[[], None] | None = None) -> None:
    """One transaction: every row or none; a key already present is left as it is (idempotent)."""
    import pyarrow as pa

    con.execute("begin")
    try:
        for table, rows in tables.items():
            if not rows:
                continue
            names = sc.COLUMNS[table]
            batch = pa.table({n: [r[i] for r in rows] for i, n in enumerate(names)})
            con.register("batch", batch)
            con.execute(f"insert into {table} select * from batch on conflict do nothing")
            con.unregister("batch")
        if fail:
            fail()
        con.execute("commit")
    except BaseException:
        con.execute("rollback")
        raise


def marts(con: Any) -> dict[str, list[list[Any]]]:
    return {name: [list(r) for r in con.execute(sql).fetchall()] for name, sql in MARTS.items()}


def process(
    data: Mapping[str, Any],
    con: Any,
    commit_every: int | None,
    fail: Callable[[], None] | None = None,
) -> dict[str, list[list[Any]]]:
    """Reference data from the API, shipments from the partner file, orders from the events."""
    with reference_api(data) as url:
        reference = {name: fetch(f"{url}/{name}") for name in ("customers", "products")}
    shipments = sc.read_shipments(sc.shipments_csv(data["shipments"]))
    quarantined = {v["event_id"] for v in sc.violations({**data, **reference})}
    events = [e for e in data["events"] if e["event_id"] not in quarantined]
    load(con, {**reference, "shipments": shipments})
    size = commit_every or max(1, len(events))
    for start in range(0, len(events), size):
        load(con, sc.rows_of(events[start : start + size]), fail)
    return marts(con)


def from_postgres(
    dsn: str, out: Path, data: Mapping[str, Any], writers: int = 4, token: str = "run"
) -> dict[str, Any]:
    """Write the source concurrently, extract one snapshot, build the marts from it."""
    quarantined = {v["event_id"] for v in sc.violations(data)}
    clean = {**data, "events": [e for e in data["events"] if e["event_id"] not in quarantined]}
    start = time.perf_counter()
    with source.source_database(dsn, data, token) as name:
        source.write_source(dsn, name, clean, writers)
        written = time.perf_counter()
        with source.pg.connect(dsn, name) as conn:
            tables = source.snapshot(conn)
    path = out / "postgres_extract.duckdb"
    path.unlink(missing_ok=True)
    con = open_sink(path)
    try:
        load(con, {**tables, "shipments": sc.read_shipments(sc.shipments_csv(data["shipments"]))})
        result = marts(con)
    finally:
        con.close()
    return {
        "writers": writers,
        "write_seconds": round(written - start, 3),
        "result_sha256": sc.digest(result),
        "matches_oracle": result == sc.expected(data),
    }


def _measure(out: Path, seconds: float) -> dict[str, float]:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "free_disk_gb": shutil.disk_usage(out).free / 1e9,
        "seconds": seconds,
        # ru_maxrss is bytes on macOS and kibibytes on Linux
        "peak_rss_gb": peak * (1 if sys.platform == "darwin" else 1024) / 1e9,
    }


def run(
    out: Path,
    seed: int,
    orders: int,
    arrangements: Sequence[str] = tuple(ARRANGEMENTS),
    dsn: str | None = None,
) -> dict[str, Any]:
    """Process one size with each arrangement and record whether all match the oracle."""
    elt_duckdb.check_output_dir(out)
    out.mkdir(parents=True, exist_ok=True)
    data = sc.generate(seed, orders)
    oracle = sc.expected(data)
    results = {}
    for name in arrangements:
        path = out / f"{name}.duckdb"
        path.unlink(missing_ok=True)
        start = time.perf_counter()
        con = open_sink(path)
        try:
            result = process(data, con, ARRANGEMENTS[name])
        finally:
            con.close()
        results[name] = {
            "seconds": round(time.perf_counter() - start, 3),
            "result_sha256": sc.digest(result),
            "matches_oracle": result == oracle,
        }
    if dsn:
        results["postgres_extract"] = from_postgres(dsn, out, data)
    record = {
        "evidence_class": sc.EVIDENCE_CLASS,
        "seed": seed,
        "orders": orders,
        "events": len(data["events"]),
        "data_sha256": sc.digest(data),
        "expected_sha256": sc.digest(oracle),
        "unshipped_paid_orders": len(oracle["unshipped_paid_orders"]),
        "arrangements": results,
        "equivalent": all(r["matches_oracle"] for r in results.values()),
    }
    (out / "run.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return record


def climb(
    out: Path, seed: int, limits: Mapping[str, float] = sc.LIMITS, dsn: str | None = None
) -> dict[str, Any]:
    """Run tier after tier until a stop criterion; the event arrangement stops at the first tier."""
    tiers: list[dict[str, Any]] = []
    reason = "largest defined tier reached"
    for index, orders in enumerate(sc.TIERS):
        names = [n for n in ARRANGEMENTS if n != "event" or index == 0]
        start = time.perf_counter()
        try:
            record = run(out / str(orders), seed, orders, names, dsn)
        except (MemoryError, OSError) as error:
            reason = f"engine or system failure: {type(error).__name__}"
            break
        measured = _measure(out, round(time.perf_counter() - start, 3))
        tiers.append({**record, "measured": measured})
        # run time is projected to the next tier: a tier that cannot finish is not started
        growth = sc.TIERS[index + 1] / orders if index + 1 < len(sc.TIERS) else 1
        stop = sc.stop_reason({**measured, "seconds": measured["seconds"] * growth}, limits)
        if stop:
            reason = stop
            break
    summary = {"tiers": tiers, "stop_reason": reason, "limits": dict(limits)}
    (out / "tiers.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--orders", type=int)
    parser.add_argument("--dsn", default=os.environ.get("PG_DSN"), help="PostgreSQL source")
    args = parser.parse_args(argv)
    if args.orders:
        ok = run(args.out, args.seed, args.orders, dsn=args.dsn)["equivalent"]
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        ok = all(t["equivalent"] for t in climb(args.out, args.seed, dsn=args.dsn)["tiers"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
