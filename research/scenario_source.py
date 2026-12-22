"""The scenario's PostgreSQL source: the system of record with concurrent writers (#467).

Synthetic data only, in disposable databases it creates and drops (``etl_scn_``). Keys, checks and
transactions are enforced by the server, and writers run concurrently.
"""

from __future__ import annotations

import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

import pg_relational as pg
import scenario as sc

#: primary key of every table of the model
KEYS = {
    "customers": "customer_id",
    "products": "sku",
    "orders": "order_id",
    "order_lines": "order_id, line_no",
    "order_status": "order_id, status",
    "shipments": "order_id",
}

_SOURCE_DDL = (
    "create table customers (customer_id bigint primary key, tier text not null)",
    "create table products (sku text primary key, price_cents bigint check (price_cents >= 0))",
    "create table orders (order_id bigint primary key,"
    " customer_id bigint not null references customers, ordered_at text not null)",
    "create table order_lines (order_id bigint references orders, line_no bigint,"
    " sku text not null references products, qty bigint check (qty > 0),"
    " unit_price_cents bigint check (unit_price_cents >= 0), primary key (order_id, line_no))",
    "create table order_status (order_id bigint references orders, status text,"
    " primary key (order_id, status))",
)
SOURCE_TABLES = ("customers", "products", "orders", "order_lines", "order_status")


def apply_event(conn: Any, event: Mapping[str, Any]) -> None:
    """One business transaction: an order with all its lines, or one status change."""
    with conn.transaction(), conn.cursor() as cur:
        for table, rows in sc.rows_of([event]).items():
            if rows:
                marks = ", ".join(["%s"] * len(sc.COLUMNS[table]))
                cur.executemany(
                    f"insert into {table} values ({marks}) on conflict do nothing", rows
                )


def write_source(dsn: str, database: str, data: Mapping[str, Any], writers: int) -> None:
    """Concurrent writers, one connection each; the events of one order stay on one writer."""
    errors: list[BaseException] = []

    def write(part: int) -> None:
        try:
            with pg.connect(dsn, database) as conn:
                for event in data["events"]:
                    if event["order_id"] % writers == part:
                        apply_event(conn, event)
        except Exception as error:
            errors.append(error)

    threads = [threading.Thread(target=write, args=(part,)) for part in range(writers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if errors:
        raise errors[0]


@contextmanager
def source_database(dsn: str, data: Mapping[str, Any], token: str) -> Iterator[str]:
    """A disposable source database holding the reference data; dropped on exit."""
    name = pg.check_name(f"etl_scn_{token}")
    with pg.connect(dsn) as admin:
        pg.create_database(admin, name)
        try:
            with pg.connect(dsn, name) as conn, conn.cursor() as cur:
                for statement in _SOURCE_DDL:
                    cur.execute(statement)
                cur.executemany("insert into customers values (%s, %s)", data["customers"])
                cur.executemany("insert into products values (%s, %s)", data["products"])
            yield name
        finally:
            pg.drop_database(admin, name)


def snapshot(conn: Any) -> sc.Tables:
    return {
        table: conn.execute(f"select * from {table} order by {KEYS[table]}").fetchall()
        for table in SOURCE_TABLES
    }
