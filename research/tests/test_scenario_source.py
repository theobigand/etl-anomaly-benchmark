"""The PostgreSQL source against a stand-in server: statements, transactions, isolation (#467)."""

import itertools
import sys
import threading
from contextlib import contextmanager
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scenario as sc  # noqa: E402
import scenario_source as source  # noqa: E402

DATA = sc.generate(1, 12)


class Server:
    def __init__(self):
        self.log, self.databases, self.lock = [], [], threading.Lock()
        self.fail = None

    def note(self, *entry):
        with self.lock:
            self.log.append(entry)


SERIAL = itertools.count()


class Conn:
    def __init__(self, server, database):
        self.server, self.database, self.number = server, database, next(SERIAL)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.server.note("close", self.database)

    @contextmanager
    def transaction(self):
        self.server.note("begin", self.database, threading.get_ident())
        yield
        self.server.note("commit", self.database, threading.get_ident())

    @contextmanager
    def cursor(self):
        yield self

    def execute(self, sql):
        self.server.note("execute", self.database, sql)
        return self

    def executemany(self, sql, rows):
        if self.server.fail:
            raise self.server.fail
        self.server.note("many", self.database, sql, list(rows), self.number)

    def fetchall(self):
        return [(self.server.log[-1][2],)]


@pytest.fixture
def server(monkeypatch):
    server = Server()
    monkeypatch.setattr(
        source.pg, "connect", lambda dsn, database=None: Conn(server, database or dsn)
    )
    monkeypatch.setattr(
        source.pg, "create_database", lambda admin, name: server.databases.append(("create", name))
    )
    monkeypatch.setattr(
        source.pg, "drop_database", lambda admin, name: server.databases.append(("drop", name))
    )
    return server


def test_one_event_is_one_transaction_with_idempotent_inserts(server):
    event = DATA["events"][0]
    source.apply_event(Conn(server, "db"), event)
    rows = sc.rows_of([event])
    expected = [
        ("insert into orders values (%s, %s, %s) on conflict do nothing", rows["orders"]),
        (
            "insert into order_lines values (%s, %s, %s, %s, %s) on conflict do nothing",
            rows["order_lines"],
        ),
    ]
    assert [e[0] for e in server.log] == ["begin", "many", "many", "commit"]
    assert [(e[2], e[3]) for e in server.log if e[0] == "many"] == expected


def test_writers_split_orders_between_them_and_keep_each_order_in_sequence(server):
    opened = []
    connect = source.pg.connect
    source.pg.connect = lambda *a: opened.append(a) or connect(*a)
    source.write_source("dsn", "db", DATA, 3)
    assert opened == [("dsn", "db")] * 3
    by_writer = {}
    for entry in server.log:
        if entry[0] == "many":
            by_writer.setdefault(entry[4], []).extend(row[0] for row in entry[3])
    assert len([e for e in server.log if e[0] == "commit"]) == len(DATA["events"])
    assert len([e for e in server.log if e == ("close", "db")]) == 3
    parts = sorted(sorted({order % 3 for order in orders}) for orders in by_writer.values())
    assert all(len(p) == 1 for p in parts)
    assert {o for orders in by_writer.values() for o in orders} == set(range(1, 13))


def test_a_failing_writer_is_reported(server):
    server.fail = RuntimeError("refused")
    with pytest.raises(RuntimeError, match="^refused$"):
        source.write_source("dsn", "db", DATA, 2)


def test_the_source_database_is_disposable_and_dropped_also_on_failure(server):
    with source.source_database("dsn", DATA, "t1") as name:
        assert name == "etl_scn_t1"
        assert server.databases == [("create", name)]
    assert server.databases == [("create", name), ("drop", name)]
    statements = [e[2] for e in server.log if e[0] == "execute"]
    assert statements == list(source._SOURCE_DDL)
    loads = [(e[1], e[2], e[3]) for e in server.log if e[0] == "many"]
    assert loads == [
        (name, "insert into customers values (%s, %s)", DATA["customers"]),
        (name, "insert into products values (%s, %s)", DATA["products"]),
    ]
    with pytest.raises(KeyError), source.source_database("dsn", DATA, "t2"):
        raise KeyError
    assert server.databases[-1] == ("drop", "etl_scn_t2")
    with pytest.raises(source.pg.IsolationError), source.source_database("dsn", DATA, "T 3"):
        pass


def test_a_snapshot_reads_every_table_in_key_order(server):
    assert source.snapshot(Conn(server, "db")) == {
        table: [(f"select * from {table} order by {source.KEYS[table]}",)]
        for table in ("customers", "products", "orders", "order_lines", "order_status")
    }
