"""Feasibility assessments: measured verdicts, negative results stated (#179, #180, #183)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aiops_feasibility as af  # noqa: E402
import incident_catalog as ic  # noqa: E402

S = ic.SECOND


def test_the_synthetic_collection_has_no_precursor_so_failure_prediction_is_unsupported(tmp_path):
    manifest = ic.generate(2, ic.KINDS * 2, tmp_path / "c")
    events = ic.detector_view(tmp_path / "c")
    result = af.assess(events, manifest, lookback_ns=600 * S)
    assert result["failure_prediction"] == {
        "incidents_examined": 12,
        "with_precursor": 0,
        "verdict": "unsupported",
    }


def test_two_incidents_per_kind_do_not_justify_a_deep_model(tmp_path):
    manifest = ic.generate(2, ic.KINDS * 2, tmp_path / "c")
    result = af.assess(ic.detector_view(tmp_path / "c"), manifest, 600 * S)["deep_models"]
    assert result["minimum_per_kind"] == 10 and result["verdict"] == "not_justified"
    assert result["incidents_per_kind"] == {k: 2 for k in sorted(ic.KINDS)}


def test_without_data_quality_events_the_modality_comparison_is_not_feasible(tmp_path):
    manifest = ic.generate(2, ic.KINDS, tmp_path / "c")
    result = af.assess(ic.detector_view(tmp_path / "c"), manifest, 600 * S)
    assert result["modality_comparison"] == {"data_modality_events": 0, "verdict": "not_feasible"}


def test_a_precursor_before_an_incident_is_found_in_its_component_window():
    manifest = {
        "incidents": [
            {"scenario_id": "s0", "component": "load", "runs": ["a"]},
            {"scenario_id": "s1", "component": "load", "runs": ["b"]},
        ]
    }
    events = [
        {"timestamp": 900 * S, "event": "stage.failed", "dag_run_id": "x", "stage": "load"},
        {"timestamp": 950 * S, "event": "stage.failed", "dag_run_id": "y", "stage": "ingest"},
        {"timestamp": 1000 * S, "event": "stage.failed", "dag_run_id": "a", "stage": "load"},
        {"timestamp": 5000 * S, "event": "run.failed", "dag_run_id": "b"},
    ]
    found = af.precursors(events, manifest, lookback_ns=200 * S)
    assert found == {"s0": 1, "s1": 0}
    assert af.precursors(events, manifest, lookback_ns=50 * S)["s0"] == 0


def test_an_incident_with_no_failure_event_is_not_examined():
    manifest = {"incidents": [{"scenario_id": "s0", "component": "x", "runs": ["a"]}]}
    assert (
        af.precursors([{"timestamp": 1, "event": "run.completed", "dag_run_id": "a"}], manifest, 10)
        == {}
    )


def test_enough_precursors_and_incidents_and_data_events_make_each_verdict_feasible():
    manifest = {
        "incidents": [
            {"scenario_id": f"s{i}", "kind": "failure", "component": "load", "runs": [f"r{i}"]}
            for i in range(af.MIN_PER_KIND)
        ]
    }
    events = []
    for i in range(af.MIN_PER_KIND):
        events += [
            {"timestamp": i * 1000 * S + 1, "event": "stage.retrying", "dag_run_id": f"r{i}"},
            {"timestamp": i * 1000 * S + 50 * S, "event": "run.failed", "dag_run_id": f"r{i}"},
        ]
    events.append({"timestamp": 1, "event": "quality.checked", "dag_run_id": "q"})
    result = af.assess(events, manifest, lookback_ns=100 * S)
    assert result["failure_prediction"]["verdict"] == "feasible"
    assert result["deep_models"]["verdict"] == "feasible"
    assert result["modality_comparison"]["verdict"] == "feasible"
    assert af.assess([], {"incidents": []}, 1)["deep_models"]["verdict"] == "not_justified"
