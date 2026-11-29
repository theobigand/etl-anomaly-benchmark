"""Nine-step investigation: every figure comes from the record, unsupported steps say so (#189)."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import case_study as cs  # noqa: E402


@pytest.fixture  # per test: mutation statistics attribute a call to the test that made it
def case():
    return cs.investigate(2)


def test_the_investigation_is_reproducible_for_a_seed_and_differs_for_another(case):
    assert cs.investigate(2) == case
    assert cs.investigate(3)["telemetry_sha256"] != case["telemetry_sha256"]
    assert case["seed"] == 2 and len(case["telemetry_sha256"]) == 64


def test_the_case_is_the_dependency_failure_with_its_two_runs(case):
    assert case["fault"]["kind"] == "dependency_failure" and len(case["fault"]["runs"]) == 2
    assert case["symptoms"]["failed_events"] == 4
    assert case["symptoms"]["failure_classes"] == ["infrastructure", "processing"]
    assert case["symptoms"]["event_counts"] == {
        "run.failed": 2,
        "run.started": 2,
        "stage.failed": 2,
    }


def test_the_fixed_rule_detects_the_case_misses_only_the_slow_run_and_raises_no_false_alert(case):
    detection = case["detection"]
    assert detection["detected"] is True and detection["delay_ns"] == 3 * cs.ic.SECOND
    assert detection["missed_kinds"] == ["delay"] and detection["false_alerts"] == 0
    assert detection["collection_recall"] == pytest.approx(12 / 14)


def test_the_component_step_names_the_diagnosis_and_its_grouping_basis(case):
    component = case["component"]
    assert component["status"] == "diagnosed" and component["top_cause"] == "dependency_failure"
    assert component["basis"] == ["dependency", "retry"] and component["top_score"] == 0.9
    assert component["component"] == "validate"


def test_the_steps_the_catalog_cannot_support_say_so_instead_of_inventing_data(case):
    assert "not in the synthetic catalog" in case["telemetry"]["spans"]
    assert "not in the synthetic catalog" in case["telemetry"]["metrics"]
    assert case["comparison"] == {"data_modality_events": 0, "verdict": "not_feasible"}
    assert case["telemetry"]["log_events"] == 6


def test_the_review_reports_coverage_next_to_accuracy(case):
    review = case["review"]
    assert review["grouping"]["injected"] == 14 and review["grouping"]["predicted"] == 12
    diagnosis = review["diagnosis"]
    assert diagnosis["top1_diagnosed"] == 1.0 and diagnosis["top1_all_injected"] == pytest.approx(
        12 / 14
    )
    assert diagnosis["coverage_diagnosed"] == pytest.approx(12 / 14)


def test_the_markdown_has_the_nine_numbered_steps_in_order_with_record_values(case):
    text = cs.render(case)
    numbers = re.findall(r"^(\d)\. \*\*", text, re.M)
    assert numbers == [str(n) for n in range(1, 10)]
    assert text.startswith("# Investigation of a dependency_failure (seed 2)")
    assert (
        case["telemetry_sha256"] in text and "r006-up" in text or case["fault"]["runs"][0] in text
    )
    assert "33 runs and 111 events; 14 faults injected" in text
    assert (
        "recall 0.857" in text and "coverage 0.857" in text and "top-1 over diagnosed 1.000" in text
    )
    assert "kinds it misses: delay" in text and "not_feasible: 0 data-quality events" in text
    assert "failure prediction is unsupported and deep models not justified" in text
    assert text.endswith("on this collection. No claim is made about real operations.\n")


def test_the_pct_helper_formats_a_missing_value_as_not_defined():
    assert cs._pct(None) == "not defined" and cs._pct(0.5) == "0.500"


def test_a_run_without_missed_incidents_prints_none(case):
    edited = {**case, "detection": {**case["detection"], "missed_kinds": []}}
    assert "kinds it misses: none." in cs.render(edited)


def test_the_record_has_exactly_the_documented_sections_and_keys(case):
    assert set(case) == {
        "seed",
        "telemetry_sha256",
        "run",
        "fault",
        "symptoms",
        "detection",
        "telemetry",
        "component",
        "comparison",
        "review",
        "feasibility",
    }
    assert case["run"] == {"events": 111, "runs": 33, "incidents_injected": 14}
    assert case["fault"] == {
        "scenario": "s006",
        "kind": "dependency_failure",
        "runs": ["r006-up", "r006-down"],
    }
    assert set(case["symptoms"]) == {"failed_events", "event_counts", "failure_classes"}
    assert set(case["detection"]) == {
        "rule",
        "detected",
        "delay_ns",
        "collection_recall",
        "false_alerts",
        "missed_kinds",
    }
    assert case["detection"]["rule"] == "failure count above 0"
    assert set(case["telemetry"]) == {"log_events", "spans", "metrics"}
    assert set(case["component"]) == {
        "record",
        "basis",
        "status",
        "component",
        "top_cause",
        "top_score",
    }
    assert set(case["review"]) == {"grouping", "diagnosis"}
    assert set(case["feasibility"]) == {"failure_prediction", "deep_models", "modality_comparison"}
    assert case["component"]["record"].startswith("i")


def test_the_case_uses_the_collection_of_every_kind_twice_and_a_threshold_of_zero(case):
    assert case["review"]["grouping"]["injected"] == 14
    assert case["feasibility"]["deep_models"]["incidents_per_kind"] == {
        k: 2 for k in sorted(cs.ic.KINDS)
    }
    assert case["detection"]["false_alerts"] == 0 and case["detection"]["detected"] is True
    assert case["symptoms"]["failed_events"] == 4 and case["telemetry"]["log_events"] == 6
    assert cs.CASE == "dependency_failure" and cs.LOOKBACK_NS == 600 * cs.ic.SECOND
