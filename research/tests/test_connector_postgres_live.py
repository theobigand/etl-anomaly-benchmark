"""PostgreSQL connector against a real server with wal_level=logical (#352); needs PG_DSN."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")
psycopg = pytest.importorskip("psycopg")

import connector_postgres as cp  # noqa: E402
import connectors as cn  # noqa: E402
import pg_relational as pg  # noqa: E402
import scenario as sc  # noqa: E402
import scenario_pipeline as sp  # noqa: E402
import scenario_source as source  # noqa: E402

DSN = os.environ.get("PG_DSN")
if not DSN:
    pytest.skip("PG_DSN is not set", allow_module_level=True)
DATA = sc.generate(2, 120)


@pytest.fixture
def server():
    with pg.connect(DSN) as admin:
        if admin.execute("show wal_level").fetchone()[0] != "logical":
            pytest.skip("the server does not run with wal_level=logical")
    with source.source_database(DSN, DATA, "cdclive") as name, pg.connect(DSN, name) as conn:
        cp.create_slot(conn, "etl_live")
        try:
            yield name, conn
        finally:
            with pg.connect(DSN, name) as last:  # the test may have lost its own connection
                cp.drop_slot(last, "etl_live")


def sink(tmp_path):
    con = cn.open_sink(tmp_path / "s.duckdb")
    for name in cn.MUTABLE:
        cn.upsert(con, name, DATA[name])
    cn.upsert(con, "shipments", DATA["shipments"])
    return con


def test_capture_redelivers_after_a_crash_and_survives_a_lost_connection(server, tmp_path):
    name, conn = server
    con = sink(tmp_path)
    source.write_source(DSN, name, DATA, writers=4)
    assert cp.lag_bytes(conn, "etl_live") > 0

    def die():
        raise OSError("killed before confirming")

    with pytest.raises(OSError):
        cp.capture(conn, con, "etl_live", fail=die)
    assert sp.marts(con) == sc.expected(DATA)  # applied, not yet confirmed
    with pg.connect(DSN, name) as other:
        other.execute("select pg_terminate_backend(%s)", [conn.info.backend_pid])
    with pytest.raises(psycopg.OperationalError):
        cp.capture(conn, con, "etl_live")
    with pg.connect(DSN, name) as again:
        record = cp.capture(again, con, "etl_live")
        assert record["loaded"] > 0 and cp.capture(again, con, "etl_live")["loaded"] == 0
        again.execute("update customers set tier = 'premium' where customer_id = 1")
        cp.capture(again, con, "etl_live")
    assert con.execute("select tier from customers where customer_id = 1").fetchone() == (
        "premium",
    )
    assert con.execute("select count(*) from orders").fetchone() == (120,)


def test_a_watermark_misses_a_late_commit_that_capture_keeps(server, tmp_path):
    name, conn = server
    con = sink(tmp_path)
    insert = "insert into orders values (%s, 1, '2026-01-01T00:00:00')"
    with pg.connect(DSN, name) as slow, pg.connect(DSN, name) as fast:
        slow.autocommit = False
        slow.execute(insert, [1])
        fast.execute(insert, [2])
        rows, watermark = cp.extract_since(conn, 0)
        slow.commit()
    assert [r[0] for r in rows] == [2] and watermark == 2
    assert cp.extract_since(conn, watermark) == ([], 2)
    cp.capture(conn, con, "etl_live")
    assert con.execute("select order_id from orders order by 1").fetchall() == [(1,), (2,)]


def test_the_ingestion_run_checks_the_captured_marts_against_the_oracle(tmp_path):
    with pg.connect(DSN) as admin:
        if admin.execute("show wal_level").fetchone()[0] != "logical":
            pytest.skip("the server does not run with wal_level=logical")
    found = cn.run(tmp_path, 2, 120, dsn=DSN)
    assert found["matches_oracle"] == {"files_api_events": True, "postgres_capture": True}
    record = found["records"][-1]
    assert record["loaded"] == record["delivered"] > 0
    assert record["lag_bytes_before"] > record["lag_bytes_after"]
    with pg.connect(DSN) as admin:
        assert admin.execute("select count(*) from pg_replication_slots").fetchone() == (0,)
