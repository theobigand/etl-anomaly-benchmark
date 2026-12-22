"""Exact records, arguments and stand-in database paths of the scenario (#467, #353)."""

import json
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
pytest.importorskip("duckdb")
pytest.importorskip("pyarrow")
import scenario as sc  # noqa: E402
import scenario_failures as sf  # noqa: E402
import scenario_pipeline as sp  # noqa: E402
import scenario_source as source  # noqa: E402

DATA = sc.generate(1, 60)


def _canonical(value):
    return json.dumps(value, indent=1, sort_keys=True) + "\n"


@pytest.mark.parametrize("platform, factor", [("darwin", 1), ("linux", 1024)])
def test_measurements_are_in_gigabytes(monkeypatch, tmp_path, platform, factor):
    seen = []
    monkeypatch.setattr(
        sp.shutil, "disk_usage", lambda p: seen.append(p) or SimpleNamespace(free=25e9)
    )
    monkeypatch.setattr(
        sp.resource,
        "getrusage",
        lambda who: seen.append(who) or SimpleNamespace(ru_maxrss=2_000_000),
    )
    monkeypatch.setattr(sp.sys, "platform", platform)
    assert sp._measure(tmp_path, 7.0) == {
        "free_disk_gb": 25.0,
        "seconds": 7.0,
        "peak_rss_gb": 2_000_000 * factor / 1e9,
    }
    assert seen == [sp.resource.RUSAGE_SELF, tmp_path]


def _clock(monkeypatch, step=1.23456):
    ticks = iter(i * step for i in range(1000))
    monkeypatch.setattr(sp.time, "perf_counter", lambda: next(ticks))


def test_a_run_writes_its_record_and_passes_every_argument_on(monkeypatch, tmp_path):
    _clock(monkeypatch)
    calls = []
    monkeypatch.setattr(sp, "from_postgres", lambda *a: calls.append(a) or {"matches_oracle": True})
    sizes = []
    real = sp.process
    monkeypatch.setattr(
        sp, "process", lambda data, con, every: sizes.append(every) or real(data, con, every)
    )
    out = tmp_path / "a" / "b"
    record = sp.run(out, 1, 60, dsn="dsn")
    assert calls == [("dsn", out, DATA)]
    assert sizes == [None, 500, 1]
    assert record["arrangements"]["postgres_extract"] == {"matches_oracle": True}
    assert record["arrangements"]["batch"]["seconds"] == 1.235
    assert (out / "run.json").read_text() == _canonical(record)
    assert "run.json" in [p.name for p in out.iterdir()]
    assert sp.run(out, 1, 60)["equivalent"] is True


def _fake_run(calls, equivalent=True):
    def run(out, seed, orders, names, dsn=None):
        calls.append((out, seed, orders, list(names), dsn))
        return {"orders": orders, "equivalent": equivalent}

    return run


def test_tiers_project_the_run_time_of_the_next_size(monkeypatch, tmp_path):
    _clock(monkeypatch)
    calls, measured = [], []
    monkeypatch.setattr(sc, "TIERS", (10, 40, 120))
    monkeypatch.setattr(sp, "run", _fake_run(calls))
    monkeypatch.setattr(
        sp,
        "_measure",
        lambda out, s: (
            measured.append((out, s)) or {"free_disk_gb": 99.0, "seconds": s, "peak_rss_gb": 1.0}
        ),
    )
    summary = sp.climb(tmp_path, 5, {**sc.LIMITS, "seconds": 1.235 * 4}, "dsn")
    assert calls == [
        (tmp_path / "10", 5, 10, ["batch", "micro_batch", "event"], "dsn"),
        (tmp_path / "40", 5, 40, ["batch", "micro_batch"], "dsn"),
        (tmp_path / "120", 5, 120, ["batch", "micro_batch"], "dsn"),
    ]
    assert measured == [(tmp_path, 1.235)] * 3
    assert summary["stop_reason"] == "largest defined tier reached"
    assert (tmp_path / "tiers.json").read_text() == _canonical(summary)
    assert "tiers.json" in [p.name for p in tmp_path.iterdir()]
    calls.clear()
    # 1.235 s now and four times the size next: 4.94 s does not fit in 4.9 s
    assert len(sp.climb(tmp_path, 5, {**sc.LIMITS, "seconds": 4.9})["tiers"]) == 1
    # the last tier is measured as it is, not scaled
    monkeypatch.setattr(sc, "TIERS", (10,))
    assert sp.climb(tmp_path, 5, {**sc.LIMITS, "seconds": 1.3})["stop_reason"] == (
        "largest defined tier reached"
    )


def test_the_pipeline_command_passes_its_arguments(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(sp, "run", lambda *a, **k: calls.append((a, k)) or {"equivalent": True})
    monkeypatch.setattr(
        sp,
        "climb",
        lambda *a, **k: calls.append((a, k)) or {"tiers": [{"equivalent": True}]},
    )
    monkeypatch.delenv("PG_DSN", raising=False)
    assert sp.main(["--out", str(tmp_path / "x"), "--orders", "9"]) == 0
    assert sp.main(["--out", str(tmp_path / "y" / "z"), "--seed", "4", "--dsn", "d"]) == 0
    monkeypatch.setenv("PG_DSN", "from-env")
    assert sp.main(["--out", str(tmp_path / "y" / "z")]) == 0
    assert calls == [
        ((tmp_path / "x", 1, 9), {"dsn": None}),
        ((tmp_path / "y" / "z", 4), {"dsn": "d"}),
        ((tmp_path / "y" / "z", 1), {"dsn": "from-env"}),
    ]
    assert (tmp_path / "y" / "z").is_dir()
    with pytest.raises(SystemExit):
        sp.main([])


def test_the_extract_path_writes_snapshots_and_compares(monkeypatch, tmp_path):
    _clock(monkeypatch)
    seen = []

    @contextmanager
    def database(dsn, data, token):
        seen.append(("database", dsn, data is DATA, token))
        yield "etl_scn_x"

    @contextmanager
    def connect(dsn, name):
        seen.append(("connect", dsn, name))
        yield "conn"

    written = {}
    monkeypatch.setattr(source, "source_database", database)
    monkeypatch.setattr(source.pg, "connect", connect)
    monkeypatch.setattr(
        source,
        "write_source",
        lambda dsn, name, data, writers: written.update(data=data, at=(dsn, name, writers)),
    )

    def snapshot(conn):
        seen.append(("snapshot", conn))
        tables = sc.rows_of(written["data"]["events"])
        return {**tables, "customers": DATA["customers"], "products": DATA["products"]}

    monkeypatch.setattr(source, "snapshot", snapshot)
    record = sp.from_postgres("dsn", tmp_path, DATA)
    assert record == {
        "writers": 4,
        "write_seconds": 1.235,
        "result_sha256": sc.digest(sc.expected(DATA)),
        "matches_oracle": True,
    }
    assert written["at"] == ("dsn", "etl_scn_x", 4)
    assert written["data"] == DATA
    assert seen == [
        ("database", "dsn", True, "run"),
        ("connect", "dsn", "etl_scn_x"),
        ("snapshot", "conn"),
    ]
    assert (tmp_path / "postgres_extract.duckdb").is_file()
    bad = {**DATA, "events": [{**DATA["events"][0], "customer_id": -1}, *DATA["events"][1:]]}
    sp.from_postgres("dsn", tmp_path, bad, writers=2, token="t")
    assert written["data"]["events"] == bad["events"][1:]
    assert written["at"][2] == 2 and seen[-3] == ("database", "dsn", False, "t")


class FakeServer:
    """Just enough of a server for the three database scenarios."""

    def __init__(self):
        self.log, self.locked = [], False

    def connect(self, dsn, name=None):
        if dsn.endswith(" port=1"):
            raise source.pg.PgUnavailable("cannot connect to PostgreSQL: OperationalError")
        self.log.append(("connect", dsn, name))
        return FakeConn(self)


class FakeConn:
    def __init__(self, server):
        self.server = server

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    @contextmanager
    def transaction(self):
        yield

    def execute(self, sql):
        self.server.log.append(("execute", sql))
        return self

    def fetchone(self):
        return (0,)


class Held:
    def __init__(self, server):
        self.server = server

    def __enter__(self):
        self.server.locked = True

    def __exit__(self, *args):
        self.server.locked = False


class Holder(FakeConn):
    def transaction(self):
        return Held(self.server)


class Writer(FakeConn):
    def execute(self, sql):
        super().execute(sql)
        if self.server.locked and sql.endswith("for update"):
            raise TimeoutError("lock timeout")
        return self


@pytest.fixture
def server(monkeypatch):
    server = FakeServer()
    monkeypatch.setattr(source.pg, "connect", server.connect)

    def snapshot(conn):
        assert isinstance(conn, FakeConn)
        return {"orders": [(1,)]}

    monkeypatch.setattr(source, "snapshot", snapshot)
    return server


def test_outage_scenario_connects_on_the_second_attempt(server):
    with sf.captured() as events:
        assert sf.database_outage("dbname=dsn", "db") == "connected on attempt 2"
    assert [(e["event"], e["stage"]) for e in events] == [
        ("stage.retrying", "extract"),
        ("stage.completed", "extract"),
    ]
    assert server.log == [("connect", "dbname=dsn", "db")]


def test_lock_scenario_times_out_then_succeeds_after_the_release(server, monkeypatch):
    order = iter([Holder(server), Writer(server)])
    opened = []
    monkeypatch.setattr(
        source.pg, "connect", lambda dsn, name: opened.append((dsn, name)) or next(order)
    )
    exits = []
    release = Held.__exit__
    monkeypatch.setattr(Held, "__exit__", lambda self, *a: exits.append(a) or release(self, *a))
    with sf.captured() as events:
        assert sf.lock_contention("dsn", "db") == "succeeded after release"
    query = "select 1 from orders where order_id = 1 for update"
    assert [e[1] for e in server.log] == ["set lock_timeout = '200ms'", query, query, query]
    assert [(e["event"], e["stage"]) for e in events] == [
        ("stage.retrying", "write"),
        ("stage.completed", "write"),
    ]
    assert server.locked is False
    assert opened == [("dsn", "db"), ("dsn", "db")]
    assert exits == [(None, None, None)]


def test_constraint_scenario_refuses_the_whole_order(server, monkeypatch):
    def refuse(conn, event):
        server.log.append(("apply", event))
        raise ValueError("check violation")

    monkeypatch.setattr(source, "apply_event", refuse)
    with sf.captured() as events:
        assert sf.constraint_violation("dsn", "db") == "refused"
    event = server.log[1][1]
    assert event == {
        "type": "order_placed",
        "order_id": 10**9,
        "customer_id": 1,
        "event_time": "2026-01-01T00:00:00",
        "lines": [{"line_no": 1, "sku": "sku-001", "qty": 0, "unit_price_cents": 1}],
    }
    assert server.log[2] == ("execute", "select count(*) from orders where order_id = 1000000000")
    assert [(e["stage"], e["failure_class"]) for e in events] == [("write", "data_quality")]
    monkeypatch.setattr(FakeConn, "fetchone", lambda self: (1,))
    assert sf.constraint_violation("dsn", "db") == "partial order kept"


@pytest.mark.parametrize("changed", [False, True])
def test_a_database_scenario_compares_the_source_before_and_after(monkeypatch, server, changed):
    seen = []

    @contextmanager
    def database(dsn, data, token):
        seen.append((dsn, data is DATA, token))
        yield "etl_scn_db"

    ticks = iter([1.0, 2.23456])
    monkeypatch.setattr(sf.time, "perf_counter", lambda: next(ticks))
    opened = []
    connect = server.connect
    monkeypatch.setattr(source.pg, "connect", lambda *a: opened.append(a) or connect(*a))
    snapshots = iter([[1], [2] if changed else [1]])
    monkeypatch.setattr(source, "source_database", database)
    monkeypatch.setattr(source, "write_source", lambda *a: seen.append(a))
    monkeypatch.setattr(source, "snapshot", lambda conn: conn and next(snapshots))
    monkeypatch.setitem(sf.DATABASE_SCENARIOS, "a_very_long_scenario_name", lambda d, n: f"{d}:{n}")
    record = sf.run_database_scenario("a_very_long_scenario_name", DATA, "dsn")
    assert record.pop("seconds") == 1.235
    assert [e["event"] for e in record.pop("telemetry")] == record["events"]
    assert opened == [("dsn", "etl_scn_db")] * 2
    assert record == {
        "scenario": "a_very_long_scenario_name",
        "detected": "dsn:etl_scn_db",
        "recovered": not changed,
        "stable": not changed,
        "events": ["run.started", "run.failed" if changed else "run.completed"],
        "recovery_seconds": None,
        "retried": False,
        "failures": [],
    }
    assert seen == [("dsn", True, "a_very_long_scenario"), ("dsn", "etl_scn_db", DATA, 2)]


def test_the_report_is_written_and_its_verdict_needs_every_part(monkeypatch, tmp_path):
    good = {"recovered": True, "stable": True}
    calls = []
    monkeypatch.setattr(
        sf, "run_scenario", lambda name, data, out: calls.append((name, out)) or dict(good)
    )
    monkeypatch.setattr(
        sf, "run_database_scenario", lambda name, data, dsn: calls.append((name, dsn)) or dict(good)
    )
    out = tmp_path / "a" / "b"
    report = sf.run_all(out, 1, 60, "dsn")
    assert calls == [(n, out) for n in sf.SCENARIOS] + [(n, "dsn") for n in sf.DATABASE_SCENARIOS]
    assert (report["database_scenarios"], report["passed"]) == ("run", True)
    assert (out / "failures.json").read_text() == _canonical(report)
    assert "failures.json" in [p.name for p in out.iterdir()]
    for part in good:
        monkeypatch.setattr(sf, "run_scenario", lambda *a, part=part: {**good, part: False})
        assert sf.run_all(out, 1, 60)["passed"] is False


def test_the_failure_command_passes_its_arguments(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(sf, "run_all", lambda *a: calls.append(a) or {"passed": True})
    monkeypatch.delenv("PG_DSN", raising=False)
    assert sf.main(["--out", str(tmp_path)]) == 0
    monkeypatch.setenv("PG_DSN", "env")
    assert sf.main(["--out", str(tmp_path), "--seed", "3", "--orders", "7"]) == 0
    assert sf.main(["--out", str(tmp_path), "--dsn", "d"]) == 0
    assert calls == [
        (tmp_path, 1, 1000, None),
        (tmp_path, 3, 7, "env"),
        (tmp_path, 1, 1000, "d"),
    ]
    with pytest.raises(SystemExit):
        sf.main([])


def test_a_scenario_is_timed_and_gets_its_own_sink(monkeypatch, tmp_path):
    ticks = iter([1.0, 2.23456])
    monkeypatch.setattr(sf.time, "perf_counter", lambda: next(ticks))
    monkeypatch.setitem(
        sf.SCENARIOS,
        "mine",
        lambda run: {"detected": "d", "result": run.oracle, "extra_ok": False, "expected": {}},
    )
    record = sf.run_scenario("mine", DATA, tmp_path)
    assert record["seconds"] == 1.235
    assert (tmp_path / "mine.duckdb").is_file()
    assert sorted(record) == [
        "detected",
        "events",
        "failures",
        "recovered",
        "recovery_seconds",
        "retried",
        "scenario",
        "seconds",
        "stable",
        "telemetry",
    ]


def test_each_injection_gives_the_pipeline_exactly_the_intended_input(monkeypatch, tmp_path):
    seen, texts = [], []
    real_process, real_read = sp.process, sc.read_shipments
    monkeypatch.setattr(
        sp, "process", lambda data, *a, **k: seen.append(data) or real_process(data, *a, **k)
    )
    monkeypatch.setattr(sc, "read_shipments", lambda text: texts.append(text) or real_read(text))
    events = DATA["events"]

    def inputs(name):
        seen.clear()
        texts.clear()
        assert sf.run_scenario(name, DATA, tmp_path)["recovered"]
        return [d["events"] for d in seen]

    lost = [e for e in events if not (e["type"] == "order_placed" and e["order_id"] % 10 == 0)]
    assert inputs("missing_events") == [lost, events]
    assert inputs("duplicate_events") == [[e for e in events for _ in range(2)]]
    assert inputs("late_events") == [events[::-1]]
    [changed] = inputs("invalid_reference")
    first = next(i for i, e in enumerate(events) if e["type"] == "order_placed")
    assert changed[first]["lines"] == [{**events[first]["lines"][0], "sku": "unknown"}]
    assert changed[:first] + changed[first + 1 :] == events[:first] + events[first + 1 :]
    inputs("schema_change")
    good = sc.shipments_csv(DATA["shipments"])
    assert texts[0] == good.replace("carrier", "transporter", 1)


def test_a_check_logs_one_terminal_failed_stage(monkeypatch):
    calls = []
    monkeypatch.setattr(sf.obs_failures, "log_failure", lambda *a, **k: calls.append((a, k)))
    error = sf.obs_failures.DataQualityFailure("bad")
    sf._detected("stage-x", error)
    assert calls == [
        ((sf.LOG, "stage-x", error), {"attempt": 1, "max_attempts": 1, "final_status": "failed"})
    ]
