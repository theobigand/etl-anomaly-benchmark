"""Fault scenarios: reproducible telemetry, an independent manifest, clean inputs (#175)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import incident_catalog as ic  # noqa: E402


@pytest.fixture
def built(tmp_path):
    manifest = ic.generate(3, ic.KINDS, tmp_path / "c")
    return tmp_path / "c", manifest


def test_one_incident_is_recorded_per_scenario_with_the_documented_fields(built):
    _, manifest = built
    assert [r["kind"] for r in manifest["incidents"]] == list(ic.KINDS)
    assert all(
        set(r) == set(ic.MANIFEST_FIELDS) and r["incidents"] == 1 for r in manifest["incidents"]
    )
    assert ic.validate_manifest(manifest) == []
    assert [r["scenario_id"] for r in manifest["incidents"]] == [f"s{i:03d}" for i in range(7)]


def test_generation_is_reproducible_for_a_seed_and_differs_for_another(tmp_path):
    one = ic.generate(5, ic.KINDS, tmp_path / "a")
    two = ic.generate(5, ic.KINDS, tmp_path / "b")
    other = ic.generate(6, ic.KINDS, tmp_path / "c")
    assert one == two and one["telemetry_sha256"] != other["telemetry_sha256"]
    assert (tmp_path / "a" / "telemetry" / "events.jsonl").read_bytes() == (
        tmp_path / "b" / "telemetry" / "events.jsonl"
    ).read_bytes()


def test_the_detector_view_has_no_ground_truth_scenario_id_or_fault_kind(built):
    directory, _ = built
    events = ic.detector_view(directory)
    assert events and ic.audit_telemetry(events) == []
    text = (directory / "telemetry" / "events.jsonl").read_text()
    assert "scenario" not in text and "incident" not in text
    assert sorted(p.name for p in (directory / "telemetry").iterdir()) == ["events.jsonl"]


def test_the_audit_flags_a_leaked_kind_a_scenario_id_and_ground_truth_vocabulary():
    clean = {"timestamp": 1, "event": "run.started", "dag_run_id": "r000"}
    assert ic.audit_telemetry([clean]) == []
    assert ic.audit_telemetry([{**clean, "note": "retry_storm"}])
    assert ic.audit_telemetry([{**clean, "note": "s004"}])
    assert ic.audit_telemetry([{**clean, "is_anomaly": 1}])
    assert ic.audit_telemetry([{**clean, "note": "the ground_truth"}])


def test_events_are_time_ordered_and_follow_the_event_schema(built):
    directory, _ = built
    events = ic.detector_view(directory)
    stamps = [e["timestamp"] for e in events]
    assert stamps == sorted(stamps)
    assert all(e["schema_version"] == 1 and e["event"].count(".") == 1 for e in events)


def test_an_incident_is_the_fault_not_its_log_lines(built):
    directory, manifest = built
    events = ic.detector_view(directory)
    failed = [e for e in events if e["event"] == "run.failed"]
    storm = next(r for r in manifest["incidents"] if r["kind"] == "retry_storm")
    storm_failures = [e for e in failed if e["dag_run_id"] in storm["runs"]]
    assert len(storm_failures) >= 4 and storm["incidents"] == 1
    assert len(failed) > len(manifest["incidents"])  # more failed events than incidents


def test_an_outage_and_a_dependency_failure_affect_several_runs_as_one_incident(built):
    _, manifest = built
    by_kind = {r["kind"]: r for r in manifest["incidents"]}
    assert len(by_kind["unavailability"]["runs"]) >= 2
    assert len(by_kind["dependency_failure"]["runs"]) == 2
    assert all(r["incidents"] == 1 for r in manifest["incidents"])


def test_the_downstream_run_of_a_dependency_failure_names_its_upstream_run(built):
    directory, manifest = built
    events = ic.detector_view(directory)
    up, down = next(r for r in manifest["incidents"] if r["kind"] == "dependency_failure")["runs"]
    failure = next(e for e in events if e["event"] == "stage.failed" and e["dag_run_id"] == down)
    assert failure["upstream"] == up


def test_a_timeout_recovers_and_a_delay_succeeds_slowly_and_a_failure_does_not_recover(built):
    directory, manifest = built
    events = ic.detector_view(directory)
    final = {}
    for e in events:
        if e["event"] in ("run.completed", "run.failed"):
            final[e["dag_run_id"]] = e["event"]
    runs = {r["kind"]: r["runs"][0] for r in manifest["incidents"]}
    assert final[runs["timeout"]] == "run.completed"
    assert final[runs["failure"]] == "run.failed" and final[runs["retry_storm"]] == "run.failed"
    slow = next(
        e for e in events if e["event"] == "run.completed" and e["dag_run_id"] == runs["delay"]
    )
    assert slow["duration_s"] >= 300
    background = [
        e["duration_s"]
        for e in events
        if e["dag_run_id"].startswith("ok") and e["event"] == "run.completed"
    ]
    assert len(background) == 12 and max(background) < 10


def test_the_manifest_window_covers_the_events_of_its_runs(built):
    directory, manifest = built
    events = ic.detector_view(directory)
    for record in manifest["incidents"]:
        stamps = [e["timestamp"] for e in events if e["dag_run_id"] in record["runs"]]
        assert (min(stamps), max(stamps)) == (record["start_ns"], record["end_ns"])


def test_evaluation_labels_come_from_the_manifest_only_when_the_digest_matches(built):
    directory, manifest = built
    assert ic.evaluation_labels(directory) == manifest
    path = directory / "telemetry" / "events.jsonl"
    path.write_text(path.read_text() + "\n")
    with pytest.raises(ValueError, match="digest differs"):
        ic.evaluation_labels(directory)


def test_a_manifest_that_breaks_the_schema_is_rejected_with_each_reason(built):
    _, manifest = built
    record = manifest["incidents"][0]
    bad = {
        "schema_version": 2,
        "incidents": [
            {**record, "kind": "magic"},
            {**record, "runs": []},
            {**record, "end_ns": record["start_ns"] - 1},
            {**record, "incidents": 2},
            {"scenario_id": "x"},
        ],
    }
    problems = ic.validate_manifest(bad)
    for expected in (
        "schema_version",
        "s000: unknown kind",
        "s000: no affected run",
        "s000: window ends before it starts",
        "s000: a scenario is one incident",
        "s000: duplicate scenario id",
        "x: fields differ from the schema",
    ):
        assert expected in problems
    assert ic.validate_manifest({"schema_version": 1, "incidents": []}) == []


def test_an_invalid_manifest_with_a_matching_digest_is_still_refused(built):
    directory, manifest = built
    manifest["incidents"][0]["kind"] = "magic"
    (directory / "ground_truth" / "incident_manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="invalid manifest"):
        ic.evaluation_labels(directory)


def test_an_unknown_kind_is_refused_and_an_archived_path_is_never_written(tmp_path):
    with pytest.raises(ValueError, match="unknown fault kind"):
        ic.generate(1, ["failure", "magic"], tmp_path / "c")
    assert not (tmp_path / "c").exists()
    with pytest.raises(ic.elt_duckdb.ArchivedPathError):
        ic.generate(1, ["failure"], ic.elt_duckdb.ROOT / "verification" / "evidence" / "t")


def test_regenerating_replaces_the_previous_catalog_whole(tmp_path):
    ic.generate(1, ["failure"], tmp_path / "c")
    (tmp_path / "c" / "stale.txt").write_text("x")
    ic.generate(1, ["failure"], tmp_path / "c")
    assert not (tmp_path / "c" / "stale.txt").exists()
    assert not (tmp_path / "c.partial").exists()


S = ic.SECOND


def _run(kind, ts=100 * S, index=4, component="load", seed=0):
    return ic._scenario(kind, ts, index, component, ic.np.random.default_rng(seed))


def _failed(ts, run, cls, transient, stage="load", **extra):
    base = {"schema_version": 1, "dag_run_id": run}
    return [
        {**base, "timestamp": ts, "event": "run.started"},
        {
            **base,
            "timestamp": ts + 2 * S,
            "event": "stage.failed",
            "stage": stage,
            "failure_class": cls,
            "transient": transient,
            **extra,
        },
        {
            **base,
            "timestamp": ts + 3 * S,
            "event": "run.failed",
            "failure_class": cls,
            "transient": transient,
        },
    ]


def test_a_failure_is_one_permanent_processing_failure_of_its_component():
    events, runs = _run("failure")
    assert runs == ["r004"]
    assert events == _failed(100 * S, "r004", "processing", False)


def test_a_timeout_fails_once_with_a_transient_infrastructure_error_then_recovers():
    events, runs = _run("timeout")
    assert runs == ["r004"]
    assert events[:3] == _failed(100 * S, "r004", "infrastructure", True, delay_s=30.0)
    assert events[3] == {
        "schema_version": 1,
        "dag_run_id": "r004",
        "timestamp": 144 * S,
        "event": "run.completed",
        "duration_s": 4.0,
    }
    assert len(events) == 4


def test_a_retry_storm_is_repeated_transient_failures_of_one_run_ten_seconds_apart():
    events, runs = _run("retry_storm")
    attempts = len(events) // 3
    assert runs == ["r004"] and 4 <= attempts < 8 and len(events) == 3 * attempts
    expected = []
    for n in range(attempts):
        expected += _failed(100 * S + n * 10 * S, "r004", "infrastructure", True)
    assert events == expected


def test_a_delay_completes_one_run_slowly():
    events, runs = _run("delay")
    seconds = events[1]["duration_s"]
    assert runs == ["r004"] and 300 <= seconds < 500 and len(events) == 2
    assert events[0] == {
        "schema_version": 1,
        "dag_run_id": "r004",
        "timestamp": 100 * S,
        "event": "run.started",
    }
    assert events[1]["timestamp"] == 100 * S + int(seconds * S)
    assert events[1]["event"] == "run.completed"


def test_an_outage_fails_two_to_four_runs_five_seconds_apart():
    events, runs = _run("unavailability")
    assert runs == [f"r004-{i}" for i in range(len(runs))] and 2 <= len(runs) < 5
    expected = []
    for i, name in enumerate(runs):
        expected += _failed(100 * S + i * 5 * S, name, "infrastructure", True)
    assert events == expected


def test_resource_pressure_is_a_slow_transient_infrastructure_failure():
    events, runs = _run("resource_pressure")
    assert runs == ["r004"]
    assert events == _failed(100 * S, "r004", "infrastructure", True, delay_s=60.0)


def test_a_dependency_failure_fails_the_upstream_run_then_its_dependant_in_the_load_stage():
    events, runs = _run("dependency_failure", component="ingest")
    assert runs == ["r004-up", "r004-down"]
    assert events == _failed(100 * S, "r004-up", "infrastructure", False, stage="ingest") + _failed(
        106 * S, "r004-down", "processing", False, stage="load", upstream="r004-up"
    )


def test_background_runs_succeed_ten_minutes_apart_and_scenarios_start_after_them(tmp_path):
    manifest = ic.generate(2, ["failure"], tmp_path / "c", background=3)
    events = ic.detector_view(tmp_path / "c")
    starts = [e["timestamp"] for e in events if e["event"] == "run.started"]
    assert starts[:3] == [0, 600 * S, 1200 * S]
    assert manifest["incidents"][0]["start_ns"] == 5 * 600 * S
    assert manifest["seed"] == 2 and len(ic.detector_view(tmp_path / "c")) == 3 * 2 + 3
    shorter = ic.generate(2, ["failure"], tmp_path / "d", background=0)
    assert shorter["incidents"][0]["start_ns"] == 2 * 600 * S


def test_scenarios_are_spaced_thirty_minutes_apart_and_ordered_by_kind_position(tmp_path):
    manifest = ic.generate(2, ["failure", "delay", "failure"], tmp_path / "c", background=0)
    starts = [r["start_ns"] for r in manifest["incidents"]]
    assert starts == [2 * 600 * S, 5 * 600 * S, 8 * 600 * S]
    assert [r["runs"] for r in manifest["incidents"]] == [["r000"], ["r001"], ["r002"]]
    assert {r["component"] for r in manifest["incidents"]} <= set(ic.COMPONENTS)


def test_the_telemetry_digest_is_that_of_the_written_file_and_lines_are_sorted_json(tmp_path):
    import hashlib

    manifest = ic.generate(9, ic.KINDS, tmp_path / "c")
    raw = (tmp_path / "c" / "telemetry" / "events.jsonl").read_bytes()
    assert manifest["telemetry_sha256"] == hashlib.sha256(raw).hexdigest()
    first = raw.decode().splitlines()[0]
    assert first == json.dumps(json.loads(first), sort_keys=True)
    stored = json.loads((tmp_path / "c" / "ground_truth" / "incident_manifest.json").read_text())
    assert stored == manifest


def test_verify_catalog_reports_a_digest_mismatch_and_schema_problems_without_returning_labels(
    built,
):
    directory, manifest = built
    assert ic.verify_catalog(directory) == []
    path = directory / "telemetry" / "events.jsonl"
    path.write_text(path.read_text() + "\n")
    assert ic.verify_catalog(directory) == [
        "the manifest does not describe this telemetry (digest differs)"
    ]
    manifest["incidents"][0]["kind"] = "magic"
    (directory / "ground_truth" / "incident_manifest.json").write_text(json.dumps(manifest))
    problems = ic.verify_catalog(directory)
    assert "invalid manifest: s000: unknown kind" in problems and len(problems) == 2
