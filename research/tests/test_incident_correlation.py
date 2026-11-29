"""Incident grouping: retries, dependencies and outages are one incident (#181)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import incident_catalog as ic  # noqa: E402
import incident_correlation as icr  # noqa: E402

S = ic.SECOND


def fail(ts, run, cls="infrastructure", stage="load", **extra):
    return [
        {
            "timestamp": ts * S,
            "event": "stage.failed",
            "dag_run_id": run,
            "stage": stage,
            "failure_class": cls,
            **extra,
        },
        {"timestamp": ts * S + 1, "event": "run.failed", "dag_run_id": run, "failure_class": cls},
    ]


def ok(ts, run):
    return [{"timestamp": ts * S, "event": "run.completed", "dag_run_id": run}]


def test_many_failed_attempts_of_one_run_are_one_incident_with_all_their_evidence():
    events = fail(10, "r") + fail(20, "r") + fail(30, "r")
    (incident,) = icr.group(events)
    assert (
        incident["runs"] == ["r"] and incident["basis"] == ["retry"] and not incident["ambiguous"]
    )
    assert len(incident["evidence"]) == 6 and incident["first_ns"] == 10 * S
    assert incident["last_ns"] == 30 * S + 1 and incident["recovered"] is False


def test_a_run_that_fails_then_recovers_is_one_recovered_incident():
    (incident,) = icr.group(fail(10, "r") + ok(50, "r"))
    assert incident["recovered"] is True


def test_a_downstream_failure_joins_the_incident_of_its_upstream_run():
    events = fail(10, "up", stage="ingest") + fail(16, "down", "processing", "load", upstream="up")
    (incident,) = icr.group(events)
    assert incident["runs"] == ["down", "up"] and incident["basis"] == ["dependency", "retry"]
    assert incident["failure_class"] == ["infrastructure", "processing"]
    assert incident["components"] == ["ingest", "load"] and not incident["ambiguous"]


def test_an_upstream_that_has_no_failure_record_does_not_merge_anything():
    events = fail(10, "down", "processing", "load", upstream="ghost")
    (incident,) = icr.group(events)
    assert incident["runs"] == ["down"]


def test_an_outage_over_several_runs_is_one_ambiguous_incident():
    events = fail(10, "a") + fail(15, "b") + fail(20, "c")
    (incident,) = icr.group(events)
    assert incident["runs"] == ["a", "b", "c"] and "component" in incident["basis"]
    assert incident["ambiguous"] is True


def test_failures_that_are_close_but_of_another_class_or_stage_stay_separate():
    events = fail(10, "a") + fail(11, "b", "processing") + fail(12, "c", stage="ingest")
    assert [i["runs"] for i in icr.group(events)] == [["a"], ["b"], ["c"]]


def test_failures_of_the_same_kind_far_apart_are_independent_incidents():
    events = fail(10, "a") + fail(500, "b")
    assert [i["runs"] for i in icr.group(events)] == [["a"], ["b"]]
    assert [i["runs"] for i in icr.group(events, gap_s=1000.0)] == [["a", "b"]]


def test_the_gap_is_measured_from_the_previous_failure_of_the_chain_not_the_first():
    events = fail(0, "a") + fail(25, "b") + fail(50, "c")
    (incident,) = icr.group(events)
    assert incident["runs"] == ["a", "b", "c"]
    assert [i["runs"] for i in icr.group(fail(0, "a") + fail(40, "b"))] == [["a"], ["b"]]


def test_a_failure_with_no_stage_is_never_merged_by_closeness():
    bare = [
        {
            "timestamp": t * S,
            "event": "run.failed",
            "dag_run_id": r,
            "failure_class": "infrastructure",
        }
        for t, r in ((1, "a"), (2, "b"))
    ]
    assert [i["runs"] for i in icr.group(bare)] == [["a"], ["b"]]


def test_a_run_that_never_failed_and_events_without_a_run_id_make_no_incident():
    events = ok(5, "fine") + [{"timestamp": 1, "event": "run.failed"}]
    assert icr.group(events) == []


def test_the_same_evidence_gives_the_same_records_in_any_order():
    events = fail(10, "a") + fail(15, "b") + fail(500, "c")
    assert icr.group(events) == icr.group(list(reversed(events)))
    ids = [i["incident_id"] for i in icr.group(events)]
    assert len(set(ids)) == 2 and all(i.startswith("i") and len(i) == 13 for i in ids)
    assert icr.group(events)[0]["incident_id"] != icr.group(events[2:])[0]["incident_id"]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    out = tmp_path_factory.mktemp("c") / "c"
    manifest = ic.generate(2, ic.KINDS * 2, out)
    return manifest, ic.detector_view(out)


def test_the_grouping_finds_one_record_per_failing_incident_and_not_the_slow_run(world):
    manifest, events = world
    result = icr.score(icr.group(events), manifest)
    kinds = {r["scenario_id"]: r["kind"] for r in manifest["incidents"]}
    assert {kinds[s] for s in result["not_found"]} == {"delay"} and len(result["not_found"]) == 2
    assert result["injected"] == 14 and result["predicted"] == 12
    assert result["pure"] and result["split_incidents"] == [] and result["merged_incidents"] == []
    failed_events = sum(1 for e in events if e["event"] in icr.FAILED)
    assert failed_events > 3 * result["predicted"]  # many more error events than incidents


def test_the_dependency_and_outage_incidents_cover_all_their_runs(world):
    manifest, events = world
    records = icr.group(events)
    for r in manifest["incidents"]:
        if r["kind"] in ("dependency_failure", "unavailability"):
            (match,) = [i for i in records if set(i["runs"]) & set(r["runs"])]
            assert set(match["runs"]) == set(r["runs"])
    assert any(i["ambiguous"] for i in records) and not all(i["ambiguous"] for i in records)


def test_the_score_reports_merged_unmatched_and_split_records():
    manifest = {
        "incidents": [
            {"scenario_id": "s0", "runs": ["a", "b"]},
            {"scenario_id": "s1", "runs": ["c"]},
        ]
    }
    records = [
        {"incident_id": "i1", "runs": ["a"]},
        {"incident_id": "i2", "runs": ["b", "c"]},
        {"incident_id": "i3", "runs": ["zz"]},
    ]
    result = icr.score(records, manifest)
    assert result == {
        "injected": 2,
        "predicted": 3,
        "found": ["s0", "s1"],
        "not_found": [],
        "merged_incidents": ["i2"],
        "unmatched_records": ["i3"],
        "split_incidents": ["s0"],
        "pure": False,
    }
    assert icr.score([], manifest)["not_found"] == ["s0", "s1"]
