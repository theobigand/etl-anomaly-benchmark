"""Failure scenarios of the reference scenario: injection, assertions and telemetry (#353).

Each scenario breaks one thing in the synthetic pipeline, shows how the failure is seen, recovers
and checks the result against the oracle. The report keeps each scenario's events in the platform
schema, in the form the incident grouping reads; this module does not import that analysis, which
belongs to the AIOps domain. Synthetic data only; nothing here is a production or a chaos test.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import os
import sys
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import elt_duckdb
import elt_warehouse as ew
import obs_events
import obs_failures
import scenario as sc
import scenario_pipeline as sp
import scenario_source as source

LOG = logging.getLogger("etl.scenario")
POLICY = obs_failures.Policy(max_attempts=3, base_delay_s=0.01, max_delay_s=0.05, deadline_s=30)
_EVENT_FIELDS = ("event", "pipeline_run_id", "stage", "failure_class", "attempt", "final_status")


class Capture(logging.Handler):
    """The events of one scenario in the form the incident grouping reads."""

    def __init__(self) -> None:
        super().__init__()
        self.events: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        event = {k: getattr(record, k) for k in _EVENT_FIELDS if hasattr(record, k)}
        if record.exc_info:
            event["error"] = str(record.exc_info[1]).split("\n")[0]
        if "event" in event:
            self.events.append({"timestamp": int(record.created * 1e9), **event})


@contextlib.contextmanager
def captured() -> Iterator[list[dict[str, Any]]]:
    handler = Capture()
    level = LOG.level
    LOG.addHandler(handler)
    LOG.setLevel(logging.DEBUG)
    try:
        yield handler.events
    finally:
        LOG.removeHandler(handler)
        LOG.setLevel(level)


def _attempt(stage: str, call: Callable[[], Any]) -> Any:
    return obs_failures.run_with_retries(
        call, stage=stage, policy=POLICY, idempotent=True, logger=LOG
    )


def _detected(stage: str, failure: obs_failures.Failure) -> None:
    """A problem found by a check, logged as a failed stage."""
    obs_failures.log_failure(LOG, stage, failure, attempt=1, max_attempts=1, final_status="failed")


def _fail_once(error: BaseException, at: int = 1) -> Callable[[], None]:
    """A hook that raises on its ``at``-th call only."""
    calls: list[int] = []

    def hook() -> None:
        calls.append(1)
        if len(calls) == at:
            raise error

    return hook


class Run:
    """One scenario: a fresh sink, the generated data and what was observed."""

    def __init__(self, data: Mapping[str, Any], out: Path, name: str) -> None:
        self.data, self.oracle = data, sc.expected(data)
        self.path = out / f"{name}.duckdb"
        self.path.unlink(missing_ok=True)
        self.con = sp.open_sink(self.path)

    def process(self, data: Mapping[str, Any] | None = None, **kwargs: Any) -> Any:
        return sp.process(data or self.data, self.con, 100, **kwargs)

    def without(self, drop: Callable[[Mapping[str, Any]], bool]) -> dict[str, Any]:
        return {**self.data, "events": [e for e in self.data["events"] if not drop(e)]}


def source_unavailable(run: Run) -> dict[str, Any]:
    """Acquisition: does a bounded retry get past a reference service that is briefly down?"""
    down = _fail_once(ConnectionRefusedError("reference service down"))

    def call() -> Any:
        down()
        return run.process()

    result = _attempt("acquire", call)
    return {"detected": "retried", "result": result}


def schema_change(run: Run) -> dict[str, Any]:
    """Is a renamed partner column refused instead of loaded as something else?"""
    text = sc.shipments_csv(run.data["shipments"])
    try:
        sc.read_shipments(text.replace("carrier", "transporter", 1))
    except ValueError as error:
        _detected("partner_file", obs_failures.DataQualityFailure(str(error)))
        seen = "refused"
    else:
        seen = "not seen"
    return {"detected": seen, "result": run.process()}


def missing_events(run: Run) -> dict[str, Any]:
    """Are lost order events found by reconciliation, and repaired by a replay?"""
    lost = run.without(lambda e: e["type"] == "order_placed" and e["order_id"] % 10 == 0)
    run.process(lost)
    orphans = run.con.execute(
        "select count(distinct order_id) from order_status"
        " where order_id not in (select order_id from orders)"
    ).fetchone()[0]
    if orphans:
        _detected("reconcile", obs_failures.DataQualityFailure(f"{orphans} orders without content"))
    return {"detected": f"{orphans} orphan statuses", "result": run.process()}


def duplicate_events(run: Run) -> dict[str, Any]:
    """Does redelivery of every event change the result?"""
    twice = {**run.data, "events": [e for e in run.data["events"] for _ in range(2)]}
    return {"detected": "tolerated", "result": run.process(twice)}


def late_events(run: Run) -> dict[str, Any]:
    """Does arrival in reverse order, payments before their orders, change the result?"""
    backwards = {**run.data, "events": run.data["events"][::-1]}
    return {"detected": "tolerated", "result": run.process(backwards)}


def invalid_reference(run: Run) -> dict[str, Any]:
    """Is an order naming an unknown product quarantined, not loaded?"""
    events = [dict(e) for e in run.data["events"]]
    broken = next(e for e in events if e["type"] == "order_placed")
    broken["lines"] = [{**broken["lines"][0], "sku": "unknown"}]
    changed = {**run.data, "events": events}
    bad = sc.violations(changed)
    if bad:
        _detected("contract", obs_failures.DataQualityFailure(f"{len(bad)} orders quarantined"))
    result = run.process(changed)
    loaded = run.con.execute(
        "select count(*) from orders where order_id = ?", [broken["order_id"]]
    ).fetchone()[0]
    return {
        "detected": f"{len(bad)} quarantined",
        "result": result,
        "expected": sc.expected(changed),
        "extra_ok": loaded == 0,
    }


def transformation_failure(run: Run) -> dict[str, Any]:
    """Does a failed transformation leave the loaded data usable for a rerun?"""
    run.process()
    broken = _fail_once(obs_failures.ProcessingFailure("mart query failed"))

    def call() -> Any:
        broken()
        return sp.marts(run.con)

    try:
        _attempt("transform", call)
    except obs_failures.ProcessingFailure:
        seen = "failed"
    else:
        seen = "not seen"
    return {"detected": seen, "result": _attempt("transform", call)}


def crash_before_commit(run: Run) -> dict[str, Any]:
    """Storage: does a crash mid-load leave whole batches only, and does a replay finish?"""
    crash = _fail_once(OSError("disk write failed"), at=3)
    try:
        _attempt("load", lambda: run.process(fail=crash))
    except OSError:
        seen = "failed"
    else:
        seen = "not seen"
    return {"detected": seen, "result": _attempt("load", run.process)}


def warehouse_load_failure(run: Run) -> dict[str, Any]:
    """Warehouse: does a load that dies midway keep the last snapshot, and does a rerun finish?"""
    import duckdb

    def count(con: Any) -> int:
        return con.execute("select count(*) from raw_scn_orders").fetchone()[0]

    previous = sc.generate(0, 10)
    crash = _fail_once(OSError("disk write failed"), at=3)
    with duckdb.connect() as warehouse:
        ew.load_scenario(warehouse, previous)
        try:
            _attempt("warehouse_load", lambda: ew.load_scenario(warehouse, run.data, crash))
        except OSError:
            seen = "failed"
        else:
            seen = "not seen"
        intact = count(warehouse) == len(ew.scenario_tables(previous)["raw_scn_orders"][1])
        _attempt("warehouse_load", lambda: ew.load_scenario(warehouse, run.data))
        replaced = count(warehouse) == len(ew.scenario_tables(run.data)["raw_scn_orders"][1])
    return {"detected": seen, "result": run.process(), "extra_ok": intact and replaced}


def memory_pressure(run: Run) -> dict[str, Any]:
    """Does the engine refuse work over its memory limit, and succeed once it is raised?"""
    run.process()
    heavy = (
        "select count(*) from (select i, repeat('x', 100) from range(500000) t(i) order by 2, 1)"
    )
    run.con.execute("set memory_limit = '16MB'")
    run.con.execute("set max_temp_directory_size = '0MB'")
    try:
        run.con.execute(heavy).fetchone()
        seen = "not seen"
    except Exception as error:
        _detected("transform", obs_failures.InfrastructureFailure(type(error).__name__))
        seen = type(error).__name__
    run.con.execute("set memory_limit = '2GB'")
    return {"detected": seen, "result": sp.marts(run.con)}


SCENARIOS: dict[str, Callable[[Run], dict[str, Any]]] = {
    f.__name__: f
    for f in (
        source_unavailable,
        schema_change,
        missing_events,
        duplicate_events,
        late_events,
        invalid_reference,
        transformation_failure,
        crash_before_commit,
        memory_pressure,
        warehouse_load_failure,
    )
}


def database_outage(dsn: str, name: str) -> str:
    """Does a retry get past a server that refuses the first connection?"""
    tries: list[int] = []

    def call() -> Any:
        tries.append(1)
        try:
            from psycopg.conninfo import make_conninfo  # optional dependency; accepts URL DSNs

            target = make_conninfo(dsn, port=1) if len(tries) == 1 else dsn
            with source.pg.connect(target, name) as conn:
                return source.snapshot(conn)
        except source.pg.PgUnavailable as error:
            raise obs_failures.InfrastructureFailure(str(error)) from error

    _attempt("extract", call)
    return f"connected on attempt {len(tries)}"


def lock_contention(dsn: str, name: str) -> str:
    """Does a writer blocked by another transaction time out, then succeed after its release?"""
    query = "select 1 from orders where order_id = 1 for update"
    with source.pg.connect(dsn, name) as holder, source.pg.connect(dsn, name) as writer:
        writer.execute("set lock_timeout = '200ms'")
        held = holder.transaction()
        held.__enter__()
        holder.execute(query)

        def call() -> Any:
            try:
                with writer.transaction():
                    writer.execute(query)
            except Exception as error:
                held.__exit__(None, None, None)
                raise obs_failures.InfrastructureFailure(type(error).__name__) from error

        _attempt("write", call)
    return "succeeded after release"


def constraint_violation(dsn: str, name: str) -> str:
    """Is an invalid line refused by the server together with its whole order?"""
    line = {"line_no": 1, "sku": "sku-001", "qty": 0, "unit_price_cents": 1}
    bad = {"type": "order_placed", "order_id": 10**9, "customer_id": 1}
    bad |= {"event_time": sc.START.isoformat(), "lines": [line]}
    with source.pg.connect(dsn, name) as conn:
        try:
            source.apply_event(conn, bad)
        except Exception as error:
            _detected("write", obs_failures.DataQualityFailure(type(error).__name__))
        left = conn.execute("select count(*) from orders where order_id = 1000000000").fetchone()
    return "refused" if left[0] == 0 else "partial order kept"


DATABASE_SCENARIOS = {
    f.__name__: f for f in (database_outage, lock_contention, constraint_violation)
}


def recovery_seconds(events: list[dict[str, Any]], recovered: bool) -> float | None:
    """From the first failure seen to the completed run; ``None`` without both."""
    failed = [e for e in events if e["event"] in ("stage.failed", "stage.retrying")]
    done = [e for e in events if e["event"] == "run.completed"]
    if not (recovered and failed and done):
        return None
    return round((done[-1]["timestamp"] - failed[0]["timestamp"]) / 1e9, 3)


def _record(name: str, events: list[dict[str, Any]], entry: dict[str, Any]) -> dict[str, Any]:
    retried = any(e["event"] == "stage.retrying" for e in events)
    return {
        "scenario": name,
        **entry,
        "recovery_seconds": recovery_seconds(events, entry["recovered"]),
        "events": [e["event"] for e in events],
        "telemetry": events,
        "retried": retried,
        "failures": [
            [e["stage"], e["failure_class"], e["attempt"], e.get("error", "retrying")]
            for e in events
            if e["event"] in ("stage.failed", "stage.retrying")
        ],
    }


def run_scenario(name: str, data: Mapping[str, Any], out: Path) -> dict[str, Any]:
    with captured() as events, obs_events.bind(pipeline_run_id=f"scn-{name}"):
        run = Run(data, out, name)
        try:
            obs_events.emit(LOG, "run.started")
            start = time.perf_counter()
            seen = SCENARIOS[name](run)
            seconds = round(time.perf_counter() - start, 3)
            expected = seen.pop("expected", run.oracle)
            result = seen.pop("result")
            extra = seen.pop("extra_ok", True)
            recovered = result == expected and extra
            again = sp.marts(run.con) == result
            obs_events.emit(LOG, "run.completed" if recovered else "run.failed")
        finally:
            run.con.close()
    entry = {**seen, "recovered": recovered, "stable": again, "seconds": seconds}
    return _record(name, events, entry)


def run_database_scenario(name: str, data: Mapping[str, Any], dsn: str) -> dict[str, Any]:
    with (
        captured() as events,
        obs_events.bind(pipeline_run_id=f"scn-{name}"),
        source.source_database(dsn, data, name[:20]) as database,
    ):
        source.write_source(dsn, database, data, 2)
        with source.pg.connect(dsn, database) as conn:
            before = sc.digest(source.snapshot(conn))
        obs_events.emit(LOG, "run.started")
        start = time.perf_counter()
        detected = DATABASE_SCENARIOS[name](dsn, database)
        seconds = round(time.perf_counter() - start, 3)
        with source.pg.connect(dsn, database) as conn:
            recovered = sc.digest(source.snapshot(conn)) == before
        obs_events.emit(LOG, "run.completed" if recovered else "run.failed")
    entry = {"detected": detected, "recovered": recovered, "stable": recovered, "seconds": seconds}
    return _record(name, events, entry)


def run_all(out: Path, seed: int, orders: int, dsn: str | None = None) -> dict[str, Any]:
    elt_duckdb.check_output_dir(out)
    out.mkdir(parents=True, exist_ok=True)
    data = sc.generate(seed, orders)
    records = [run_scenario(name, data, out) for name in SCENARIOS]
    if dsn:
        records += [run_database_scenario(name, data, dsn) for name in DATABASE_SCENARIOS]
    report = {
        "evidence_class": sc.EVIDENCE_CLASS,
        "seed": seed,
        "orders": orders,
        "database_scenarios": "run" if dsn else "not run: no PostgreSQL",
        "scenarios": records,
        "passed": all(r["recovered"] and r["stable"] for r in records),
    }
    (out / "failures.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--orders", type=int, default=1000)
    parser.add_argument("--dsn", default=os.environ.get("PG_DSN"))
    args = parser.parse_args(argv)
    return 0 if run_all(args.out, args.seed, args.orders, args.dsn)["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
