"""Relational load and integrity experiment against a real PostgreSQL (#145); needs PG_DSN."""

import logging
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pg_relational as pg  # noqa: E402

DSN = os.environ["PG_DSN"]


def _names():
    with pg.connect(DSN) as admin:
        rows = admin.execute(
            "select datname from pg_database where datname like 'etl\\_%'"
        ).fetchall()
    return {r[0] for r in rows}


def test_the_experiment_records_both_outcome_classes_and_the_isolated_fault():
    report = pg.experiment(DSN, seed=1, faults=5)
    assert report["load"] == {"parents": 20, "children": 60, "loaded": 58, "rejected": 2}
    assert report["integrity"] == {
        "faults": 5,
        "key_refused": True,
        "orphans_found": 5,
        "matches_injected": True,
        "source_unchanged": True,
    }


def test_both_databases_are_dropped_afterwards():
    before = _names()
    pg.experiment(DSN, seed=2, faults=3, token="drop1")
    assert _names() == before


def test_a_failure_still_drops_both_databases(monkeypatch):
    before = _names()

    def boom(*args, **kwargs):
        raise RuntimeError("load failed")

    monkeypatch.setattr(pg, "inject", boom)
    with pytest.raises(RuntimeError, match="^load failed$"):
        pg.experiment(DSN, seed=2, faults=3, token="fail1")
    assert _names() == before


def test_an_unreachable_server_is_a_permanent_infrastructure_failure():
    with pytest.raises(pg.PgUnavailable, match="^cannot connect to PostgreSQL: OperationalError$"):
        pg.connect("postgresql://nobody@127.0.0.1:9/postgres")


def test_the_key_really_refuses_an_orphan_on_the_source():
    import psycopg

    with pg.connect(DSN) as admin:
        pg.create_database(admin, "etl_src_live1")
        try:
            with pg.connect(DSN, "etl_src_live1") as conn:
                pg.load(conn, [1, 2], [1, 2, 9])
                assert pg.counts(conn) == (2, 2) and pg.orphans(conn) == 0
                with pytest.raises(psycopg.errors.ForeignKeyViolation):
                    conn.execute("insert into child values (99, 12345)")
        finally:
            pg.drop_database(admin, "etl_src_live1")


def test_a_fault_changes_the_copy_and_leaves_the_source(caplog):
    with pg.connect(DSN) as admin:
        pg.create_database(admin, "etl_src_live2")
        try:
            with pg.connect(DSN, "etl_src_live2") as conn:
                pg.load(conn, list(range(1, 11)), list(range(1, 11)))
            pg.create_database(admin, "etl_copy_live2", template="etl_src_live2")
            try:
                with pg.connect(DSN, "etl_copy_live2") as conn:
                    ids = pg.inject(conn, "etl_copy_live2", "etl_src_live2", 3, 5)
                    assert len(ids) == 3 and pg.orphans(conn) == 3
                with pg.connect(DSN, "etl_src_live2") as conn:
                    assert pg.orphans(conn) == 0
            finally:
                pg.drop_database(admin, "etl_copy_live2")
        finally:
            pg.drop_database(admin, "etl_src_live2")


def test_events_and_reports_carry_no_sql_value_or_connection_string(caplog):
    caplog.set_level(logging.INFO, logger="etl.pg_relational")
    report = pg.experiment(DSN, seed=3, faults=2)
    text = " ".join(r.getMessage() + str(r.__dict__.get("stage")) for r in caplog.records) + str(
        report
    )
    for forbidden in (DSN, "insert", "update", "select", "password", "etl_src_", "etl_copy_"):
        assert forbidden not in text
    assert [r.__dict__["stage"] for r in caplog.records] == [
        "pg_load",
        "pg_load",
        "pg_integrity",
        "pg_integrity",
    ]


def test_the_load_and_the_integrity_outcome_are_counted_and_the_run_has_spans(monkeypatch):
    import contextlib

    counts, spans = [], []
    monkeypatch.setattr(
        pg.obs_metrics, "count", lambda name, value=1, **a: counts.append((name, value, a))
    )

    @contextlib.contextmanager
    def span(name, **attributes):
        spans.append((name, attributes))
        yield None

    monkeypatch.setattr(pg.obs_tracing, "span", span)
    pg.experiment(DSN, seed=1, faults=5, token="obs1")
    assert counts == [
        ("etl.pg.rows", 58, {"outcome": "loaded"}),
        ("etl.pg.rows", 2, {"outcome": "rejected"}),
        ("etl.pg.integrity", 1, {"outcome": "key_refused"}),
    ]
    assert spans == [
        ("pg_relational.experiment", {"faults": 5}),
        ("pg_relational.load", {"rows": 60}),
    ]
