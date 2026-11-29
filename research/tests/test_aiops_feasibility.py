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


def test_root_cause_candidate_scoring_and_bucket_mapping_boundaries():
    base_dq = {
        "schema_drift_columns": 0,
        "null_fraction": 0.1,
        "duplicate_fraction": 0.08,
        "freshness_lag_s": 1000,
        "psi_numeric_shift": 0.25,
        "constraint_fail_rate": 0.06,
    }
    base_m = {"mem_pct": 72.0, "duration_s": 20.0}
    base_t = {"span_error": 0}
    base_ls = {"error_events": 0, "warning_events": 0}
    assert af._score_root_cause_candidates(base_dq, base_m, base_t, base_ls, 20.0) == []

    for key, val in (
        ("schema_drift_columns", 1),
        ("null_fraction", 0.11),
        ("duplicate_fraction", 0.09),
        ("freshness_lag_s", 1001),
        ("psi_numeric_shift", 0.26),
        ("constraint_fail_rate", 0.07),
    ):
        dq = dict(base_dq, **{key: val})
        assert af._score_root_cause_candidates(dq, base_m, base_t, base_ls, 20.0) == [
            ("data_quality", 0.85)
        ]

    # Resource vs service_or_stage boundary at mem_pct == 80.0
    assert af._score_root_cause_candidates(
        base_dq,
        {"mem_pct": 80.0, "duration_s": 5.0},
        {"span_error": 1},
        {"error_events": 1, "warning_events": 0},
        20.0,
    ) == [("service_or_stage", 0.78)]
    assert af._score_root_cause_candidates(
        base_dq,
        {"mem_pct": 80.1, "duration_s": 5.0},
        {"span_error": 1},
        {"error_events": 1, "warning_events": 0},
        20.0,
    ) == [("resource", 0.80)]

    # Latency requires duration_s > slow_thr and error_events == 0
    assert af._score_root_cause_candidates(
        base_dq, {"mem_pct": 40.0, "duration_s": 20.1}, base_t, base_ls, 20.0
    ) == [("latency", 0.85)]
    assert (
        af._score_root_cause_candidates(
            base_dq,
            {"mem_pct": 40.0, "duration_s": 20.1},
            base_t,
            {"error_events": 1, "warning_events": 0},
            20.0,
        )
        == []
    )

    # Competing signal requires warning_events >= 2, error_events >= 1, mem_pct > 72.0
    assert af._score_root_cause_candidates(
        base_dq,
        {"mem_pct": 72.1, "duration_s": 5.0},
        {"span_error": 1},
        {"error_events": 1, "warning_events": 2},
        20.0,
    ) == [("service_or_stage", 0.78), ("competing_signal", 0.76)]
    assert af._score_root_cause_candidates(
        base_dq,
        {"mem_pct": 72.0, "duration_s": 5.0},
        {"span_error": 1},
        {"error_events": 1, "warning_events": 2},
        20.0,
    ) == [("service_or_stage", 0.78)]
    assert af._score_root_cause_candidates(
        base_dq,
        {"mem_pct": 72.1, "duration_s": 5.0},
        {"span_error": 1},
        {"error_events": 1, "warning_events": 1},
        20.0,
    ) == [("service_or_stage", 0.78)]

    assert af._expected_root_cause_bucket("silent_data_quality", "value_drift") == "data_quality"
    assert af._expected_root_cause_bucket("infra_ops", "delay") == "latency"
    for kind in ("resource_pressure", "progressive_degradation", "concurrent_incidents"):
        assert af._expected_root_cause_bucket("complex_multi_stage", kind) == "resource"
    assert af._expected_root_cause_bucket("infra_ops", "timeout") == "service_or_stage"


def test_v2_reassessment_separates_pre_onset_prediction_slow_runs_and_abstention(tmp_path):
    import operational_corpus as oc

    corp = tmp_path / "corp_v2"
    oc.generate(seed=2026, out=corp, scale=1)
    res = af.evaluate_v2_reassessment(corp)
    assert res == {
        "status": "exploratory_synthetic",
        "corpus_version": "2.0.0",
        "episodes_total": 240,
        "pre_onset_prediction": {
            "separated_from_post_onset_detection": True,
            "test_auprc": 0.7166,
            "test_f1_at_10pct_val_fpr": 0.4068,
            "progressive_degradation_recall": 0.0,
            "sudden_fault_recall": 0.2857,
            "normal_benign_fpr": 0.1875,
        },
        "slow_run_detection": {
            "duration_threshold_s": 26.34,
            "delay_recall": 1.0,
            "non_incident_fpr": 0.0,
        },
        "root_cause_abstention": {
            "test_incidents": 44,
            "diagnosed": 35,
            "abstained": 9,
            "coverage": 0.7955,
            "top1_precision_over_diagnosed": 0.9714,
            "ambiguous_or_unknown_abstention_rate": 0.375,
        },
        "deterministic_replay_ok": True,
    }
