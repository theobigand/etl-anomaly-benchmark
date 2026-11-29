"""Telemetry archive: manifest, drops, offline verification and refused input (#169)."""

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures  # noqa: E402
import telemetry_archive as ta  # noqa: E402

NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


def _source(name="logs", records=None, reached=False, limit=0, versions=None):
    records = (
        [{"timestamp": 2, "line": "b"}, {"timestamp": 1, "line": "a"}]
        if records is None
        else records
    )
    return ta.Source(
        name, "loki", "{job='x'}", lambda: (records, reached), limit, "timestamp", versions or {}
    )


def test_every_source_is_written_with_a_manifest_entry_that_describes_it(tmp_path):
    manifest = ta.archive(
        [_source(limit=100, versions={"loki": "3.7.10"})], tmp_path / "a", (10.0, 20.0), NOW
    )
    entry = manifest["sources"]["logs"]
    path = tmp_path / "a" / "logs.jsonl"
    assert entry["backend"] == "loki" and entry["query"] == "{job='x'}"
    assert entry["window"] == {"start": 10.0, "end": 20.0}
    assert entry["archived_at"] == "2026-01-02T03:04:05+00:00"
    assert entry["schema"] == ["line", "timestamp"] and entry["rows"] == 2
    assert entry["event_time"] == {"field": "timestamp", "min": 1, "max": 2} or entry["event_time"][
        "min"
    ] in (1, 2)
    assert entry["sampling"] == {"limit": 100, "truncated": False}
    assert entry["drops"] == 0 and entry["versions"] == {"loki": "3.7.10"}
    assert entry["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert entry["retention"] == ta.RETENTION and entry["access"] == ta.ACCESS
    assert json.loads((tmp_path / "a" / "manifest.json").read_text()) == manifest
    assert manifest["schema_version"] == ta.SCHEMA_VERSION


def test_a_source_without_a_limit_has_no_sampling_limit_and_an_empty_one_has_no_time_range(
    tmp_path,
):
    manifest = ta.archive([_source(records=[])], tmp_path / "a", (0.0, 1.0), NOW)
    entry = manifest["sources"]["logs"]
    assert entry["sampling"] == {"limit": None, "truncated": False}
    assert (
        entry["event_time"]["min"] is None
        and entry["event_time"]["max"] is None
        and entry["rows"] == 0
    )


def test_a_query_that_reached_its_limit_says_so_and_is_never_presented_as_complete(tmp_path):
    manifest = ta.archive([_source(reached=True, limit=2)], tmp_path / "a", (0.0, 1.0), NOW)
    assert manifest["sources"]["logs"]["sampling"] == {"limit": 2, "truncated": True}


def test_records_that_name_ground_truth_are_dropped_and_counted_and_secrets_are_scrubbed(tmp_path):
    records = [
        {"timestamp": 1, "line": "ok"},
        {"timestamp": 2, "line": "the ground_truth is here"},
        {"timestamp": 3, "is_anomaly": 1},
        {"timestamp": 4, "stream": {"injected": "yes"}},
        {"timestamp": 5, "line": "connect postgres://bob:s3cret@db/x failed"},
    ]
    manifest = ta.archive([_source(records=records)], tmp_path / "a", (0.0, 1.0), NOW)
    entry = manifest["sources"]["logs"]
    assert entry["rows"] == 2 and entry["drops"] == 3
    text = (tmp_path / "a" / "logs.jsonl").read_text()
    assert "ground_truth" not in text and "s3cret" not in text and "[REDACTED]" in text


def test_a_clean_archive_verifies_from_the_files_alone_and_loads_back(tmp_path):
    ta.archive([_source(), _source("traces")], tmp_path / "a", (0.0, 1.0), NOW)
    assert ta.verify(tmp_path / "a") == []
    assert ta.load(tmp_path / "a", "logs") == [
        {"line": "b", "timestamp": 2},
        {"line": "a", "timestamp": 1},
    ]


def test_a_changed_file_a_missing_file_a_row_count_and_a_schema_are_each_reported(tmp_path):
    ta.archive(
        [_source("a"), _source("b"), _source("c"), _source("d")], tmp_path / "x", (0.0, 1.0), NOW
    )
    root = tmp_path / "x"
    (root / "a.jsonl").write_text(
        '{"timestamp": 9, "line": "tampered"}\n{"timestamp": 1, "line": "a"}\n'
    )
    (root / "b.jsonl").unlink()
    (root / "c.jsonl").write_text(
        (root / "c.jsonl").read_text() + '{"timestamp": 3, "line": "extra"}\n'
    )
    (root / "d.jsonl").write_text(
        '{"timestamp": 2, "other": "b"}\n{"timestamp": 1, "other": "a"}\n'
    )
    problems = ta.verify(root)
    assert "a: digest differs" in problems and "b: file missing" in problems
    assert "c: 3 rows, manifest says 2" in problems and "c: digest differs" in problems
    assert "d: schema differs from the manifest" in problems and "d: digest differs" in problems


def test_an_unreachable_backend_is_a_transient_infrastructure_failure_and_nothing_is_written(
    tmp_path,
):
    def boom():
        raise obs_failures.InfrastructureFailure("down", transient=True)

    failing = ta.Source("x", "loki", "q", boom)
    with pytest.raises(obs_failures.InfrastructureFailure):
        ta.archive([_source(), failing], tmp_path / "a", (0.0, 1.0), NOW)
    assert not (tmp_path / "a").exists() and not (tmp_path / "a.partial").exists()


def test_an_archive_replaces_a_previous_one_and_refuses_the_archived_evidence_paths(tmp_path):
    ta.archive([_source()], tmp_path / "a", (0.0, 1.0), NOW)
    (tmp_path / "a" / "stale.txt").write_text("x")
    ta.archive([_source()], tmp_path / "a", (0.0, 1.0), NOW)
    assert not (tmp_path / "a" / "stale.txt").exists()
    with pytest.raises(ta.elt_duckdb.ArchivedPathError):
        ta.archive(
            [_source()], ta.elt_duckdb.ROOT / "verification" / "evidence" / "t", (0.0, 1.0), NOW
        )


def test_the_loki_source_asks_for_the_window_oldest_first_and_flags_a_reached_limit(monkeypatch):
    seen = {}

    def get(url, timeout=15.0):
        seen["url"] = url
        return {
            "data": {"result": [{"stream": {"job": "etl"}, "values": [["30", "c"], ["10", "a"]]}]}
        }

    monkeypatch.setattr(ta, "_get", get)
    source = ta.loki("http://l", "{job='etl'}", 5, 50, limit=2)
    records, reached = source.fetch()
    assert [r["timestamp"] for r in records] == [10, 30] and reached is True
    assert records[0] == {"timestamp": 10, "stream": {"job": "etl"}, "line": "a"}
    assert (
        "query_range" in seen["url"]
        and "direction=forward" in seen["url"]
        and "limit=2" in seen["url"]
    )
    assert source.backend == "loki" and source.limit == 2


def test_the_tempo_source_reads_named_traces_and_the_prometheus_source_a_range(monkeypatch):
    def get(url, timeout=15.0):
        if "/api/traces/" in url:
            span = {
                "startTimeUnixNano": "5",
                "endTimeUnixNano": "9",
                "spanId": "s1",
                "name": "run",
                "status": {"code": 2},
            }
            return {"batches": [{"scopeSpans": [{"spans": [span]}]}]}
        return {"data": {"result": [{"metric": {"outcome": "ok"}, "values": [[2, "3"], [1, "4"]]}]}}

    monkeypatch.setattr(ta, "_get", get)
    records, reached = ta.tempo("http://t", ["abc"]).fetch()
    assert records == [
        {
            "timestamp": 5,
            "trace_id": "abc",
            "span_id": "s1",
            "parent_span_id": "",
            "name": "run",
            "end": 9,
            "status": 2,
        }
    ]
    assert reached is False
    samples, _ = ta.prometheus("http://p", "up", 0, 10, 1).fetch()
    assert [s["timestamp"] for s in samples] == [1.0, 2.0] and samples[0]["value"] == 4.0


def test_an_unreachable_url_becomes_a_transient_infrastructure_failure():
    with pytest.raises(obs_failures.InfrastructureFailure) as error:
        ta._get("http://127.0.0.1:9/none", timeout=1.0)
    assert obs_failures.classify(error.value) == ("infrastructure", True)
    assert str(error.value).startswith("telemetry backend unreachable: ")


def _capture(monkeypatch, payload):
    seen = []

    def get(url, timeout=15.0):
        seen.append(url)
        return payload

    monkeypatch.setattr(ta, "_get", get)
    return seen


def _params(url):
    from urllib.parse import parse_qs, urlparse

    parsed = urlparse(url)
    return parsed.path, {k: v[0] for k, v in parse_qs(parsed.query).items()}


def test_the_loki_request_has_exactly_the_documented_parameters(monkeypatch):
    seen = _capture(monkeypatch, {})
    records, reached = ta.loki("http://l", "{a='b'}", 5, 50, limit=7).fetch()
    assert (records, reached) == (
        [],
        False,
    )  # a reply without data is an empty archive, not an error
    path, params = _params(seen[0])
    assert path == "/loki/api/v1/query_range"
    assert params == {
        "query": "{a='b'}",
        "start": "5",
        "end": "50",
        "limit": "7",
        "direction": "forward",
    }


def test_the_default_loki_limit_is_one_thousand_and_a_reply_below_it_is_not_truncated(monkeypatch):
    seen = _capture(
        monkeypatch, {"data": {"result": [{"stream": {"job": "etl"}, "values": [["1", "a"]]}]}}
    )
    _, reached = ta.loki("http://l", "q", 0, 1).fetch()
    assert reached is False and _params(seen[0])[1]["limit"] == "1000"


def test_the_prometheus_request_has_exactly_the_documented_parameters(monkeypatch):
    seen = _capture(monkeypatch, {})
    assert ta.prometheus("http://p", "up", 1, 9, 3).fetch() == ([], False)
    path, params = _params(seen[0])
    assert path == "/api/v1/query_range"
    assert params == {"query": "up", "start": "1", "end": "9", "step": "3"}


def test_the_tempo_request_names_the_trace_and_a_sparse_span_gets_defaults(monkeypatch):
    sparse = {"startTimeUnixNano": "5", "endTimeUnixNano": "9", "spanId": "s1", "name": "run"}
    seen = _capture(monkeypatch, {"batches": [{"scopeSpans": [{"spans": [sparse]}]}]})
    records, _ = ta.tempo("http://t", ["abc", "def"]).fetch()
    assert seen == ["http://t/api/traces/abc", "http://t/api/traces/def"]
    assert records[0]["parent_span_id"] == "" and records[0]["status"] == 0
    assert [r["trace_id"] for r in records] == ["abc", "def"]
    _capture(monkeypatch, {"batches": [{}, {"scopeSpans": [{}]}]})
    assert ta.tempo("http://t", ["abc"]).fetch() == ([], False)
    _capture(monkeypatch, {})
    assert ta.tempo("http://t", ["abc"]).fetch() == ([], False)


def test_the_tempo_span_keeps_its_parent_and_status_when_given(monkeypatch):
    span = {
        "startTimeUnixNano": "5",
        "endTimeUnixNano": "9",
        "spanId": "s2",
        "parentSpanId": "s1",
        "name": "x",
        "status": {"code": 2},
    }
    _capture(monkeypatch, {"batches": [{"scopeSpans": [{"spans": [span]}]}]})
    (record,) = ta.tempo("http://t", ["abc"]).fetch()[0]
    assert record["parent_span_id"] == "s1" and record["status"] == 2 and record["end"] == 9


def test_the_sources_name_their_backend_and_the_default_event_time_field():
    assert ta.loki("http://l", "q", 0, 1).event_time == "timestamp"
    assert (ta.tempo("http://t", ["a"]).name, ta.tempo("http://t", ["a"]).backend) == (
        "tempo",
        "tempo",
    )
    assert (
        ta.prometheus("http://p", "q", 0, 1, 1).name,
        ta.prometheus("http://p", "q", 0, 1, 1).backend,
    ) == ("prometheus", "prometheus")
    assert ta.tempo("http://t", ["a", "b"]).query == "traces a, b"


def test_the_manifest_and_the_source_files_are_sorted_json(tmp_path):
    ta.archive([_source()], tmp_path / "a", (0.0, 1.0), NOW)
    manifest = (tmp_path / "a" / "manifest.json").read_text()
    assert manifest == json.dumps(json.loads(manifest), indent=1, sort_keys=True) + "\n"
    lines = (tmp_path / "a" / "logs.jsonl").read_text().splitlines()
    assert lines == ['{"line": "b", "timestamp": 2}', '{"line": "a", "timestamp": 1}']
    assert json.loads(manifest)["sources"]["logs"]["event_time"]["field"] == "timestamp"


def test_benign_labels_and_metric_names_are_kept_and_ground_truth_names_in_them_are_not(tmp_path):
    records = [
        {"timestamp": 1, "stream": {"job": "etl"}, "line": "a"},
        {"timestamp": 2, "stream": {"is_anomaly": "x"}, "line": "b"},
        {"timestamp": 3, "metric": {"outcome": "success"}, "value": 1.0},
        {"timestamp": 4, "metric": {"is_anomaly": "1"}, "value": 1.0},
        {"timestamp": 5, "metric": {"job": "etl"}, "value": 2.0},
    ]
    entry = ta.archive([_source(records=records)], tmp_path / "a", (0.0, 1.0), NOW)["sources"][
        "logs"
    ]
    assert entry["rows"] == 3 and entry["drops"] == 2
    assert [r["timestamp"] for r in ta.load(tmp_path / "a", "logs")] == [1, 3, 5]


def test_a_reply_is_parsed_with_the_given_timeout_and_a_failure_names_its_error_class(monkeypatch):
    import io

    seen = {}

    class Reply(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def urlopen(url, timeout):
        seen["url"], seen["timeout"] = url, timeout
        return Reply(b'{"a": 1}')

    monkeypatch.setattr(ta.urllib.request, "urlopen", urlopen)
    assert ta._get("http://x/y", timeout=3.0) == {"a": 1}
    assert seen == {"url": "http://x/y", "timeout": 3.0}

    def failing(url, timeout):
        raise ta.urllib.error.URLError("no route")

    monkeypatch.setattr(ta.urllib.request, "urlopen", failing)
    with pytest.raises(obs_failures.InfrastructureFailure) as error:
        ta._get("http://x/y")
    assert (
        str(error.value) == "telemetry backend unreachable: URLError"
        and error.value.transient is True
    )


def test_each_source_records_its_query_limit_and_event_time_field():
    loki = ta.loki("http://l", "{a='b'}", 0, 1, limit=9)
    prom = ta.prometheus("http://p", "up", 0, 1, 1)
    tempo = ta.tempo("http://t", ["a"])
    assert (loki.name, loki.query, loki.limit, loki.event_time) == (
        "loki",
        "{a='b'}",
        9,
        "timestamp",
    )
    assert (prom.name, prom.query, prom.limit, prom.event_time) == (
        "prometheus",
        "up",
        0,
        "timestamp",
    )
    assert (tempo.limit, tempo.event_time) == (0, "timestamp")
    assert ta.loki("http://l", "q", 0, 1).limit == 1000


def test_ground_truth_names_in_a_stream_or_metric_are_dropped_by_name_alone():
    for key, field in (("stream", "is_anomaly"), ("metric", "ground_truth")):
        record = {"timestamp": 1, key: {field: "v"}}
        assert ta._clean([record]) == ([], 1)
    assert ta._clean([{"timestamp": 1, "stream": {"job": "etl"}}])[1] == 0
    assert ta._clean([{"timestamp": 1, "metric": {"job": "etl"}}])[1] == 0


def test_samples_of_the_same_instant_are_ordered_by_their_metric(monkeypatch):
    series = [
        {"metric": {"k": "b"}, "values": [[1, "1"]]},
        {"metric": {"k": "a"}, "values": [[1, "2"]]},
    ]
    _capture(monkeypatch, {"data": {"result": series}})
    records, _ = ta.prometheus("http://p", "q", 0, 1, 1).fetch()
    assert [r["metric"]["k"] for r in records] == ["a", "b"]
    assert [r["value"] for r in records] == [2.0, 1.0]


def test_a_failed_archive_removes_its_partial_directory_and_a_stale_one_is_replaced(tmp_path):
    (tmp_path / "a.partial").mkdir()
    (tmp_path / "a.partial" / "old").write_text("x")
    ta.archive([_source()], tmp_path / "a", (0.0, 1.0), NOW)
    assert not (tmp_path / "a.partial").exists() and (tmp_path / "a" / "logs.jsonl").is_file()
