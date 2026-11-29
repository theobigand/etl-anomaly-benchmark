"""Leakage splits and audit: incident-aware, chronological, scenario-held-out (#177)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import incident_catalog as ic  # noqa: E402
import leakage as lk  # noqa: E402


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    out = tmp_path_factory.mktemp("c") / "c"
    manifest = ic.generate(4, ic.KINDS, out)
    events = ic.detector_view(out)
    return manifest, events, lk.units(manifest, events)


def test_units_are_the_incidents_plus_the_runs_no_incident_touches(world):
    manifest, events, units = world
    assert [u["unit_id"] for u in units if u["kind"] != lk.BACKGROUND] == [
        r["scenario_id"] for r in manifest["incidents"]
    ]
    background = [u for u in units if u["kind"] == lk.BACKGROUND]
    assert all(u["runs"] == [u["unit_id"]] and u["unit_id"].startswith("ok") for u in background)
    assert units == sorted(units, key=lambda u: (u["start_ns"], u["unit_id"]))
    claimed = {r for u in units if u["kind"] != lk.BACKGROUND for r in u["runs"]}
    assert claimed.isdisjoint({u["unit_id"] for u in background})


def test_a_chronological_split_trains_before_the_cut_and_tests_after_the_embargo(world):
    _, _, units = world
    cut = sorted(u["end_ns"] for u in units)[len(units) // 2]
    split = lk.chronological(units, cut, embargo_ns=0)
    assert all(u["end_ns"] <= cut for u in split["train"])
    assert all(u["start_ns"] > cut for u in split["test"])
    assert lk.audit(split, units) == []


def test_units_that_straddle_the_cut_or_fall_in_the_embargo_are_dropped_and_named(world):
    _, _, units = world
    cut = units[4]["start_ns"]
    split = lk.chronological(units, cut, embargo_ns=10**18)
    assert split["test"] == [] and "a side of the split is empty" in lk.audit(split, units)
    narrow = lk.chronological(units, cut, embargo_ns=1)
    placed = {u["unit_id"] for u in narrow["train"] + narrow["test"]}
    assert set(narrow["dropped"]) == {u["unit_id"] for u in units} - placed
    assert units[4]["unit_id"] in narrow["dropped"] or units[4]["unit_id"] in placed


def test_a_scenario_held_out_split_keeps_the_held_out_kinds_out_of_training(world):
    _, _, units = world
    split = lk.scenario_held_out(units, ["delay", "unavailability"])
    assert {u["kind"] for u in split["test"]} == {"delay", "unavailability"}
    assert not {u["kind"] for u in split["train"]} & {"delay", "unavailability"}
    assert split["held_out"] == ["delay", "unavailability"] and split["dropped"] == []
    assert lk.audit(split, units) == []


def test_every_run_of_a_multi_run_incident_stays_on_one_side(world):
    manifest, _, units = world
    outage = next(r for r in manifest["incidents"] if r["kind"] == "unavailability")
    split = lk.scenario_held_out(units, ["unavailability"])
    train_runs = {r for u in split["train"] for r in u["runs"]}
    assert not train_runs & set(outage["runs"]) and len(outage["runs"]) >= 2


def test_a_random_split_of_events_is_caught_as_leaking_runs_across_the_sides(world):
    _, events, units = world
    leaky = lk.event_split(events, 0.5, seed=1)
    findings = lk.audit(leaky, units)
    assert any(f.startswith("run ") and f.endswith("is on both sides") for f in findings)
    assert any(f.startswith("unit ") and f.endswith("is on both sides") for f in findings)


def test_a_chronological_split_with_overlap_is_caught():
    a = {"unit_id": "a", "kind": "x", "runs": ["a"], "start_ns": 0, "end_ns": 10}
    b = {"unit_id": "b", "kind": "x", "runs": ["b"], "start_ns": 5, "end_ns": 20}
    split = {"scheme": "chronological", "train": [a], "test": [b], "dropped": []}
    assert "a test unit does not start after every training unit ended" in lk.audit(split, [a, b])


def test_a_held_out_kind_in_training_and_a_foreign_test_unit_are_caught():
    a = {"unit_id": "a", "kind": "delay", "runs": ["a"], "start_ns": 0, "end_ns": 1}
    b = {"unit_id": "b", "kind": "failure", "runs": ["b"], "start_ns": 2, "end_ns": 3}
    split = {
        "scheme": "scenario_held_out",
        "held_out": ["delay"],
        "train": [a],
        "test": [b],
        "dropped": [],
    }
    findings = lk.audit(split, [a, b])
    assert "held-out kind delay appears in training" in findings
    assert "a test unit is not of a held-out kind" in findings


def test_a_unit_missing_from_both_sides_and_not_dropped_is_reported():
    a = {"unit_id": "a", "kind": "x", "runs": ["a"], "start_ns": 0, "end_ns": 1}
    b = {"unit_id": "b", "kind": "y", "runs": ["b"], "start_ns": 2, "end_ns": 3}
    c = {"unit_id": "c", "kind": "z", "runs": ["c"], "start_ns": 4, "end_ns": 5}
    split = {
        "scheme": "scenario_held_out",
        "held_out": ["y"],
        "train": [a],
        "test": [b],
        "dropped": [],
    }
    assert "unit c is in no side and not reported dropped" in lk.audit(split, [a, b, c])
    split["dropped"] = ["c"]
    assert lk.audit(split, [a, b, c]) == []


def test_a_shared_run_across_different_units_is_caught():
    a = {"unit_id": "a", "kind": "x", "runs": ["r"], "start_ns": 0, "end_ns": 1}
    b = {"unit_id": "b", "kind": "y", "runs": ["r"], "start_ns": 2, "end_ns": 3}
    split = {
        "scheme": "scenario_held_out",
        "held_out": ["y"],
        "train": [a],
        "test": [b],
        "dropped": [],
    }
    assert lk.audit(split, [a, b]) == ["run r is on both sides"]


def _u(unit_id, start, end, kind="x", runs=None):
    return {
        "unit_id": unit_id,
        "kind": kind,
        "runs": runs or [unit_id],
        "start_ns": start,
        "end_ns": end,
    }


def test_units_carry_exactly_their_id_kind_runs_and_time_window():
    manifest = {
        "incidents": [
            {"scenario_id": "s000", "kind": "delay", "runs": ["r000"], "start_ns": 5, "end_ns": 9}
        ]
    }
    events = [
        {"timestamp": 5, "event": "run.started", "dag_run_id": "r000"},
        {"timestamp": 1, "event": "run.started", "dag_run_id": "ok1"},
        {"timestamp": 4, "event": "run.completed", "dag_run_id": "ok1"},
        {"timestamp": 3, "event": "run.started"},
        {"timestamp": 2, "event": "run.started", "pipeline_run_id": "p9"},
    ]
    assert lk.units(manifest, events) == [
        {"unit_id": "ok1", "kind": "normal", "runs": ["ok1"], "start_ns": 1, "end_ns": 4},
        {"unit_id": "p9", "kind": "normal", "runs": ["p9"], "start_ns": 2, "end_ns": 2},
        {"unit_id": "s000", "kind": "delay", "runs": ["r000"], "start_ns": 5, "end_ns": 9},
    ]


def test_a_unit_ending_at_the_cut_trains_and_a_unit_starting_at_the_embargo_edge_does_not_test():
    units = [_u("a", 0, 10), _u("b", 11, 20), _u("c", 12, 30), _u("d", 20, 40)]
    split = lk.chronological(units, 10, embargo_ns=2)
    assert [u["unit_id"] for u in split["train"]] == ["a"]
    assert [u["unit_id"] for u in split["test"]] == ["d"]  # start 12 is not after 10 + 2
    assert split["dropped"] == ["b", "c"] and split["scheme"] == "chronological"


def test_a_test_unit_that_starts_when_a_training_unit_ends_is_leaking():
    a, b = _u("a", 0, 10), _u("b", 10, 20)
    split = {"scheme": "chronological", "train": [a], "test": [b], "dropped": []}
    assert lk.audit(split, [a, b]) == ["a test unit does not start after every training unit ended"]
    clear = {"scheme": "chronological", "train": [a], "test": [_u("c", 11, 20)], "dropped": []}
    assert lk.audit(clear, [a, _u("c", 11, 20)]) == []


def test_the_held_out_split_names_its_scheme_and_sorted_kinds():
    units = [_u("a", 0, 1, "delay"), _u("b", 2, 3, "failure")]
    split = lk.scenario_held_out(units, ["failure", "delay"])
    assert split["scheme"] == "scenario_held_out" and split["held_out"] == ["delay", "failure"]
    assert split["train"] == [] and len(split["test"]) == 2


def test_the_random_event_split_is_seeded_covers_every_run_and_has_the_unit_shape():
    events = [
        {"timestamp": i, "event": "run.started", "dag_run_id": f"r{i % 6}"} for i in range(60)
    ]
    split = lk.event_split(events, 0.5, seed=3)
    assert split == lk.event_split(events, 0.5, seed=3)
    assert split["scheme"] == "random_events" and split["dropped"] == []
    single = [{"timestamp": i, "event": "run.started", "dag_run_id": f"q{i}"} for i in range(40)]
    assert lk.event_split(single, 0.5, seed=3) != lk.event_split(single, 0.5, seed=4)
    runs = {u["unit_id"] for u in split["train"]} | {u["unit_id"] for u in split["test"]}
    assert runs == {f"r{i}" for i in range(6)}
    assert split["train"][0] == {
        "unit_id": split["train"][0]["unit_id"],
        "kind": "normal",
        "runs": [split["train"][0]["unit_id"]],
        "start_ns": 0,
        "end_ns": 0,
    }
    everything = lk.event_split(events, 1.1, seed=3)
    assert everything["test"] == [] and len(everything["train"]) == 6
    nothing = lk.event_split(events, 0.0, seed=3)
    assert nothing["train"] == [] and len(nothing["test"]) == 6


def test_a_split_without_a_dropped_key_is_still_audited():
    a, b = _u("a", 0, 1, "x"), _u("b", 2, 3, "y")
    split = {"scheme": "scenario_held_out", "held_out": ["y"], "train": [a], "test": [b]}
    assert lk.audit(split, [a, b]) == []
