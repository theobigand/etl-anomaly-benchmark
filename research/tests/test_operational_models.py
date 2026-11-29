"""Operational models: grains, keys, idempotent ingestion, no aggregation inflation (#170)."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import operational_models as om  # noqa: E402
import telemetry_archive as ta  # noqa: E402

NOW = datetime(2026, 1, 1, tzinfo=UTC)
T = 1_000_000_000


def _line(ts, event, **fields):
    body = {"schema_version": 1, "event": event, **fields}
    return {"timestamp": ts * T, "stream": {"job": "etl"}, "line": json.dumps(body, sort_keys=True)}


def _archive(tmp_path, logs, spans=(), samples=(), name="a"):
    sources = [
        ta.Source("loki", "loki", "q", lambda: (list(logs), False)),
        ta.Source("tempo", "tempo", "t", lambda: (list(spans), False)),
        ta.Source("prometheus", "prometheus", "p", lambda: (list(samples), False)),
    ]
    ta.archive(sources, tmp_path / name, (0.0, 1.0), NOW)
    return tmp_path / name


def _span(trace, span_id, parent=""):
    return {
        "timestamp": 5 * T,
        "trace_id": trace,
        "span_id": span_id,
        "parent_span_id": parent,
        "name": "op",
        "end": 9 * T,
        "status": 0,
    }


def _sample(ts, value, **metric):
    return {
        "timestamp": float(ts),
        "metric": {"__name__": "etl_runs_total", **metric},
        "value": value,
    }


SCENARIOS = [
    _line(1, "run.started", dag_run_id="ok"),
    _line(2, "stage.completed", dag_run_id="ok", stage="load"),
    _line(3, "stage.completed", dag_run_id="ok", stage="mart"),
    _line(4, "run.completed", dag_run_id="ok", trace_id="a" * 32),
    _line(10, "run.started", dag_run_id="retry"),
    _line(11, "run.failed", dag_run_id="retry", failure_class="infrastructure", transient=True),
    _line(12, "run.started", dag_run_id="retry"),
    _line(13, "run.completed", dag_run_id="retry"),
    _line(20, "run.started", dag_run_id="dead"),
    _line(21, "run.failed", dag_run_id="dead", failure_class="infrastructure", transient=True),
    _line(22, "run.started", dag_run_id="dead"),
    _line(23, "run.failed", dag_run_id="dead", failure_class="infrastructure", transient=False),
    _line(30, "run.started", dag_run_id="cut"),
    _line(40, "run.started", pipeline_run_id="p1"),
    _line(41, "run.completed", pipeline_run_id="p1"),
    _line(50, "run.started"),
]


@pytest.fixture
def con(tmp_path):
    connection = om.connect()
    om.ingest(connection, _archive(tmp_path, SCENARIOS))
    return connection


def _runs(con):
    return {
        r[0]: r[1:]
        for r in con.execute(
            "select run_key, attempts, outcome from workflow_run order by run_key"
        ).fetchall()
    }


def test_each_run_has_one_row_with_its_attempts_and_outcome(con):
    assert _runs(con) == {
        "cut": (1, "unknown"),
        "dead": (2, "failed"),
        "ok": (1, "completed"),
        "p1": (1, "completed"),
        "retry": (2, "recovered"),
    }


def test_attempts_are_numbered_per_run_and_keep_their_own_failure(con):
    rows = con.execute(
        "select run_key, attempt_no, outcome, failure_class, transient from task_attempt "
        "where run_key in ('retry', 'dead') order by run_key, attempt_no"
    ).fetchall()
    assert rows == [
        ("dead", 1, "failed", "infrastructure", True),
        ("dead", 2, "failed", "infrastructure", False),
        ("retry", 1, "failed", "infrastructure", True),
        ("retry", 2, "completed", None, None),
    ]


def test_an_attempt_without_a_terminal_event_is_unknown_not_a_success(con):
    row = con.execute("select outcome, ended_ns from task_attempt where run_key = 'cut'").fetchone()
    assert row == ("unknown", None)


def test_the_pipeline_run_id_keys_a_run_that_has_no_orchestrator_id(con):
    assert "p1" in _runs(con)


def test_run_events_without_any_run_id_are_counted_not_attributed(con):
    assert om.unattributed_events(con) == 1
    assert sum(a for a, _ in _runs(con).values()) == 7


def test_several_events_of_one_attempt_do_not_multiply_attempts_or_runs(con):
    assert con.execute("select count(*) from log_event where dag_run_id = 'ok'").fetchone()[0] == 4
    assert con.execute("select count(*) from task_attempt where run_key = 'ok'").fetchone()[0] == 1
    joined = con.execute(
        "select count(*) from workflow_run w join task_attempt a using (run_key)"
    ).fetchone()[0]
    assert joined == con.execute("select count(*) from task_attempt").fetchone()[0]


def test_ingesting_the_same_archive_twice_adds_nothing(tmp_path):
    connection = om.connect()
    archive = _archive(
        tmp_path, SCENARIOS, [_span("a" * 32, "s1")], [_sample(1, 1.0), _sample(2, 3.0)]
    )
    first = om.ingest(connection, archive)
    counts = [
        connection.execute(f"select count(*) from {t}").fetchone()[0]
        for t in ("log_event", "span", "metric_observation", "source_archive")
    ]
    second = om.ingest(connection, archive)
    assert first["added"] == len(SCENARIOS) + 1 + 2 and second["added"] == 0
    assert counts == [len(SCENARIOS), 1, 2, 3]
    assert [
        connection.execute(f"select count(*) from {t}").fetchone()[0]
        for t in ("log_event", "span", "metric_observation", "source_archive")
    ] == counts


def test_an_overlapping_archive_adds_only_the_new_rows(tmp_path):
    connection = om.connect()
    om.ingest(connection, _archive(tmp_path, SCENARIOS[:8], name="a"))
    report = om.ingest(connection, _archive(tmp_path, SCENARIOS[4:12], name="b"))
    assert report["added"] == 4
    assert connection.execute("select count(*) from log_event").fetchone()[0] == 12


def test_a_duplicate_export_of_one_event_is_one_event(tmp_path):
    connection = om.connect()
    line = _line(1, "run.started", dag_run_id="d")
    om.ingest(connection, _archive(tmp_path, [line, dict(line)]))
    assert connection.execute("select count(*) from log_event").fetchone()[0] == 1


def test_an_archive_that_does_not_verify_is_refused(tmp_path):
    archive = _archive(tmp_path, SCENARIOS)
    (archive / "loki.jsonl").write_text("{}\n")
    with pytest.raises(ValueError, match="does not verify"):
        om.ingest(om.connect(), archive)


def test_a_line_that_is_not_an_event_is_counted_and_not_loaded(tmp_path):
    connection = om.connect()
    junk = [
        {"timestamp": T, "stream": {}, "line": "plain text"},
        {"timestamp": 2 * T, "stream": {}, "line": '{"no_event": 1}'},
        {"timestamp": 3 * T, "stream": {}, "line": "[1]"},
    ]
    report = om.ingest(connection, _archive(tmp_path, junk + SCENARIOS[:1]))
    assert (
        report["unparsed"] == 3
        and connection.execute("select count(*) from log_event").fetchone()[0] == 1
    )


def test_a_trace_link_is_unique_ambiguous_or_none_and_never_inferred(tmp_path):
    connection = om.connect()
    logs = [
        _line(1, "run.started", dag_run_id="u", trace_id="a" * 32),
        _line(2, "run.completed", dag_run_id="u", trace_id="a" * 32),
        _line(3, "run.started", dag_run_id="m", trace_id="a" * 32),
        _line(4, "run.completed", dag_run_id="m", trace_id="b" * 32),
        _line(5, "run.started", dag_run_id="n"),
    ]
    om.ingest(connection, _archive(tmp_path, logs))
    assert om.trace_links(connection) == {"u": "unique", "m": "ambiguous", "n": "none"}


def test_spans_are_keyed_by_trace_and_span_and_keep_a_missing_parent_null(tmp_path):
    connection = om.connect()
    spans = [_span("a" * 32, "s1"), _span("a" * 32, "s2", "s1"), _span("b" * 32, "s1")]
    om.ingest(connection, _archive(tmp_path, SCENARIOS[:1], spans))
    rows = connection.execute(
        "select trace_id[1:1], span_id, parent_span_id from span order by 1, 2"
    ).fetchall()
    assert rows == [("a", "s1", None), ("a", "s2", "s1"), ("b", "s1", None)]


def test_a_counter_increase_sums_rises_and_treats_a_drop_as_a_reset(tmp_path):
    connection = om.connect()
    samples = [_sample(i, v, outcome="ok") for i, v in enumerate([5, 7, 2, 3], start=1)]
    om.ingest(connection, _archive(tmp_path, SCENARIOS[:1], samples=samples))
    key = om.series_key({"__name__": "etl_runs_total", "outcome": "ok"})
    assert om.counter_increase(connection, key) == 2 + 2 + 1


def test_a_series_with_one_sample_or_none_has_no_increase_not_zero(tmp_path):
    connection = om.connect()
    om.ingest(
        connection, _archive(tmp_path, SCENARIOS[:1], samples=[_sample(1, 4.0, outcome="ok")])
    )
    assert (
        om.counter_increase(
            connection, om.series_key({"__name__": "etl_runs_total", "outcome": "ok"})
        )
        is None
    )
    assert om.counter_increase(connection, "absent") is None


def test_series_with_different_labels_are_separate_and_the_key_ignores_label_order():
    assert om.series_key({"b": "1", "a": "2"}) == om.series_key({"a": "2", "b": "1"})
    assert om.series_key({"a": "1"}) != om.series_key({"a": "2"})


def test_the_database_persists_and_is_queryable_after_reopening(tmp_path):
    path = tmp_path / "ops.duckdb"
    connection = om.connect(path)
    om.ingest(connection, _archive(tmp_path, SCENARIOS))
    connection.close()
    reopened = om.connect(path)
    assert _runs(reopened)["retry"] == (2, "recovered")
    assert reopened.execute("select count(*) from source_archive").fetchone()[0] == 3


def test_a_stored_event_keeps_every_field_its_digest_and_a_fixed_width_identity(tmp_path):
    connection = om.connect()
    line = _line(
        7,
        "stage.failed",
        dag_run_id="d",
        pipeline_run_id="p",
        trace_id="c" * 32,
        level="ERROR",
        stage="load",
        attempt=2,
        failure_class="data_quality",
        transient=False,
        final_status="failed",
    )
    archive = _archive(tmp_path, [line])
    om.ingest(connection, archive)
    row = connection.execute("select * from log_event").fetchone()
    digest = json.loads((archive / "manifest.json").read_text())["sources"]["loki"]["sha256"]
    assert len(row[0]) == 32
    assert row[1:] == (
        7 * T,
        "p",
        "d",
        "c" * 32,
        "stage.failed",
        "ERROR",
        "load",
        2,
        "data_quality",
        False,
        "failed",
        digest,
    )


def test_fields_of_the_wrong_type_are_stored_as_missing_not_coerced(tmp_path):
    connection = om.connect()
    line = _line(1, "stage.failed", dag_run_id="d", attempt=True, transient="yes")
    om.ingest(connection, _archive(tmp_path, [line]))
    assert connection.execute("select attempt, transient from log_event").fetchone() == (None, None)
    line = _line(2, "stage.failed", dag_run_id="d", attempt="2")
    om.ingest(connection, _archive(tmp_path, [line], name="b"))
    assert connection.execute(
        "select attempt from log_event where ts_ns = ?", [2 * T]
    ).fetchone() == (None,)


def test_the_report_counts_every_row_read_and_added_across_the_sources(tmp_path):
    connection = om.connect()
    archive = _archive(
        tmp_path,
        SCENARIOS[:3],
        [_span("a" * 32, "s1"), _span("a" * 32, "s2")],
        [_sample(1, 1.0), _sample(2, 2.0), _sample(3, 3.0)],
    )
    assert om.ingest(connection, archive) == {"read": 8, "added": 8, "unparsed": 0}


def test_provenance_rows_name_each_source_its_digest_and_row_count(tmp_path):
    connection = om.connect()
    archive = _archive(tmp_path, SCENARIOS[:3], [_span("a" * 32, "s1")], [_sample(1, 1.0)])
    om.ingest(connection, archive)
    manifest = json.loads((archive / "manifest.json").read_text())["sources"]
    rows = connection.execute(
        "select source, sha256, rows, archived_at from source_archive order by source"
    ).fetchall()
    assert rows == [
        (n, manifest[n]["sha256"], manifest[n]["rows"], manifest[n]["archived_at"])
        for n in ("loki", "prometheus", "tempo")
    ]
    for table, name in (("span", "tempo"), ("metric_observation", "prometheus")):
        stored = connection.execute(f"select distinct source_sha256 from {table}").fetchall()
        assert stored == [(manifest[name]["sha256"],)]


def test_a_sample_keeps_its_metric_name_nanosecond_time_and_value(tmp_path):
    connection = om.connect()
    sample = {"timestamp": 1700000000.25, "metric": {"__name__": "m_total", "k": "v"}, "value": 4.5}
    om.ingest(connection, _archive(tmp_path, SCENARIOS[:1], samples=[sample]))
    assert connection.execute("select metric, ts_ns, value from metric_observation").fetchone() == (
        "m_total",
        1700000000250000000,
        4.5,
    )
    other = {"timestamp": 1.0, "metric": {"k": "v"}, "value": 1.0}
    om.ingest(connection, _archive(tmp_path, SCENARIOS[:1], samples=[other], name="b"))
    assert connection.execute(
        "select metric from metric_observation where value = 1.0"
    ).fetchone() == ("",)


def test_the_series_key_is_compact_sorted_json():
    assert om.series_key({"b": "1", "a": "2"}) == '{"a":"2","b":"1"}'
    assert om.series_key({}) == "{}"


def test_a_counter_with_two_samples_has_an_increase_and_every_pair_counts(tmp_path):
    connection = om.connect()
    om.ingest(
        connection,
        _archive(tmp_path, SCENARIOS[:1], samples=[_sample(1, 2.0, a="x"), _sample(2, 5.0, a="x")]),
    )
    assert (
        om.counter_increase(connection, om.series_key({"__name__": "etl_runs_total", "a": "x"}))
        == 3.0
    )
    om.ingest(
        connection,
        _archive(
            tmp_path,
            SCENARIOS[:1],
            name="b",
            samples=[_sample(i, v, a="y") for i, v in enumerate([1, 2, 4, 8], 1)],
        ),
    )
    assert (
        om.counter_increase(connection, om.series_key({"__name__": "etl_runs_total", "a": "y"}))
        == 7.0
    )


def test_a_flat_counter_has_an_increase_of_zero_and_a_flat_start_is_not_a_reset(tmp_path):
    connection = om.connect()
    samples = [_sample(i, v, a="z") for i, v in enumerate([5, 5, 6, 6], 1)]
    om.ingest(connection, _archive(tmp_path, SCENARIOS[:1], samples=samples))
    assert (
        om.counter_increase(connection, om.series_key({"__name__": "etl_runs_total", "a": "z"}))
        == 1.0
    )
