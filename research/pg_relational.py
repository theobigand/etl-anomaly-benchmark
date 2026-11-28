"""Synthetic relational load and integrity experiment on disposable PostgreSQL (#145, ADR-0006).

Engineering workload on seeded synthetic data only: it reads no benchmark view, fits no detector
and touches no scientific result. ``experiment`` creates a source database of its own, loads
synthetic parent and child tables shaped like those of the P-REL runner (two natural orphans among
the children) under a real foreign key and records both outcome classes of the load (rows
accepted, rows rejected by the key), then makes an isolated copy of the source with ``CREATE
DATABASE ... TEMPLATE`` and runs the integrity fault there: the registered ``break_foreign_key``
points some child rows at an absent parent, the key is added back and the database must refuse it,
and the orphans it finds must be exactly the injected rows. The source is checked afterwards and
must be unchanged; both databases are dropped at the end, also on failure.

Isolation rules enforced in code: every database this module touches is named ``etl_`` plus a
token, the fault is applied only to a name with the ``etl_copy_`` prefix that is not the source,
and the administrative connection is the only one that creates or drops databases. Reports and
events hold counts and class names only: no SQL text, no query parameter, no value of a row and no
connection string. psycopg is an optional dependency (group ``postgres``, ADR-0006) imported
lazily. The module sits outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import logging
import re
import secrets
from typing import Any

import numpy as np
import obs_events
import obs_failures
import obs_metrics
import obs_tracing

LOG = logging.getLogger("etl.pg_relational")
NAME = re.compile(r"etl_[a-z0-9_]{1,40}")
FK = "child_parent_fk"
SCHEMA = (
    "create table parent (parent_id integer primary key)",
    "create table child (child_id integer primary key, parent_id integer not null)",
    f"alter table child add constraint {FK} foreign key (parent_id) references parent (parent_id)",
)


class PgUnavailable(obs_failures.InfrastructureFailure):
    """psycopg is not installed or the server cannot be reached."""

    def __init__(self, message: str) -> None:
        super().__init__(message, transient=False)


class IsolationError(ValueError):
    """The request would touch a database that is not a disposable one of this experiment."""


def fixture(seed: int) -> tuple[list[int], list[int]]:
    """Parent keys and child references shaped like the P-REL runner: two natural orphans first."""
    rng = np.random.default_rng(seed)
    refs = rng.integers(1, 21, 60)
    refs[:2] = [900, 901]
    return list(range(1, 21)), [int(x) for x in refs]


def _psycopg() -> Any:
    try:
        import psycopg
    except ImportError as error:
        raise PgUnavailable(
            "psycopg is not installed; install the optional group: pip install --group postgres"
        ) from error
    return psycopg


def check_name(name: str) -> str:
    if not NAME.fullmatch(name):
        raise IsolationError(f"{name!r} is not a disposable database name (etl_ and a token)")
    return name


def connect(dsn: str, database: str | None = None) -> Any:
    """An autocommit connection; ``database`` replaces the one named in ``dsn``."""
    psycopg = _psycopg()
    try:
        if database is None:
            return psycopg.connect(dsn, autocommit=True, connect_timeout=10)
        return psycopg.connect(dsn, dbname=database, autocommit=True, connect_timeout=10)
    except psycopg.OperationalError as error:
        raise PgUnavailable(f"cannot connect to PostgreSQL: {type(error).__name__}") from error


def create_database(admin: Any, name: str, template: str | None = None) -> None:
    check_name(name)
    if template is not None:
        check_name(template)
    from psycopg import sql

    query = sql.SQL("create database {}").format(sql.Identifier(name))
    if template is not None:
        query += sql.SQL(" template {}").format(sql.Identifier(template))
    admin.execute(query)


def drop_database(admin: Any, name: str) -> None:
    check_name(name)
    from psycopg import sql

    admin.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(name)))


def load(conn: Any, parents: list[int], children: list[int]) -> dict[str, Any]:
    """Create the schema and insert every row, recording rows accepted and rows the key rejects."""
    psycopg = _psycopg()
    for statement in SCHEMA:
        conn.execute(statement)
    for key in parents:
        conn.execute("insert into parent values (%s)", (key,))
    loaded = rejected = 0
    with conn.transaction():
        for child_id, reference in enumerate(children):
            try:
                with conn.transaction():  # a savepoint: a refused row does not undo the others
                    conn.execute("insert into child values (%s, %s)", (child_id, reference))
                loaded += 1
            except psycopg.errors.ForeignKeyViolation as error:
                if error.diag.constraint_name != FK:
                    raise
                rejected += 1
    return {
        "parents": len(parents),
        "children": len(children),
        "loaded": loaded,
        "rejected": rejected,
    }


def orphans(conn: Any) -> int:
    row = conn.execute(
        "select count(*) from child c left join parent p on p.parent_id = c.parent_id "
        "where p.parent_id is null"
    ).fetchone()
    return int(row[0])


def counts(conn: Any) -> tuple[int, int]:
    parents = conn.execute("select count(*) from parent").fetchone()[0]
    children = conn.execute("select count(*) from child").fetchone()[0]
    return int(parents), int(children)


def inject(conn: Any, name: str, source: str, faults: int, seed: int) -> list[int]:
    """Break ``faults`` references on the isolated copy ``name`` and return the faulty child ids."""
    import fault_protocols as fp
    import pandas as pd

    check_name(name)
    if not name.startswith("etl_copy_") or name == source:
        raise IsolationError(
            "an integrity fault runs only on an isolated copy, never on the source"
        )
    conn.execute(f"alter table child drop constraint {FK}")
    rows = conn.execute("select child_id, parent_id from child order by child_id").fetchall()
    keys = {r[0] for r in conn.execute("select parent_id from parent").fetchall()}
    frame = pd.DataFrame(rows, columns=["child_id", "parent_id"])
    broken, positions, _ = fp.break_foreign_key(frame, "parent_id", keys, faults, seed)
    ids = [int(frame["child_id"].iloc[i]) for i in positions]
    for i in positions:
        conn.execute(
            "update child set parent_id = %s where child_id = %s",
            (int(broken["parent_id"].iloc[i]), int(frame["child_id"].iloc[i])),
        )
    return ids


def experiment(dsn: str, seed: int, faults: int, token: str | None = None) -> dict[str, Any]:
    """Run the whole experiment on two disposable databases and return the report."""
    with obs_tracing.span("pg_relational.experiment", faults=faults):
        return _experiment(dsn, seed, faults, token)


def _experiment(dsn: str, seed: int, faults: int, token: str | None) -> dict[str, Any]:
    psycopg = _psycopg()
    token = token or secrets.token_hex(4)
    source, copy = f"etl_src_{token}", f"etl_copy_{token}"
    parents, children = fixture(seed)
    admin = connect(dsn)
    try:
        obs_events.emit(LOG, "stage.started", stage="pg_load")
        create_database(admin, source)
        with connect(dsn, source) as conn:
            with obs_tracing.span("pg_relational.load", rows=len(children)):
                report = load(conn, parents, children)
            obs_metrics.count("etl.pg.rows", report["loaded"], outcome="loaded")
            obs_metrics.count("etl.pg.rows", report["rejected"], outcome="rejected")
            before = counts(conn)
        obs_events.emit(LOG, "stage.completed", stage="pg_load")
        obs_events.emit(LOG, "stage.started", stage="pg_integrity")
        create_database(admin, copy, template=source)
        with connect(dsn, copy) as conn:
            injected = inject(conn, copy, source, faults, seed)
            try:
                conn.execute(
                    f"alter table child add constraint {FK} foreign key (parent_id) "
                    "references parent (parent_id)"
                )
                refused = False
            except psycopg.errors.ForeignKeyViolation:
                refused = True
            found = orphans(conn)
            obs_metrics.count(
                "etl.pg.integrity", outcome="key_refused" if refused else "key_accepted"
            )
        with connect(dsn, source) as conn:
            unchanged = counts(conn) == before and orphans(conn) == 0
        obs_events.emit(LOG, "stage.completed", stage="pg_integrity")
    finally:
        drop_database(admin, copy)
        drop_database(admin, source)
        admin.close()
    return {
        "load": report,
        "integrity": {
            "faults": len(injected),
            "key_refused": refused,
            "orphans_found": found,
            "matches_injected": found == len(injected),
            "source_unchanged": unchanged,
        },
    }


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json
    import os

    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--faults", type=int, default=5)
    args = parser.parse_args(argv)
    dsn = os.environ.get("PG_DSN")
    if not dsn:
        raise SystemExit("set PG_DSN to a connection string for an administrative database")

    def run() -> int:
        print(json.dumps(experiment(dsn, args.seed, args.faults), indent=1, sort_keys=True))
        return 0

    return obs_failures.run_guarded(run, stage="pg_relational", logger=LOG)


if __name__ == "__main__":
    raise SystemExit(main())
