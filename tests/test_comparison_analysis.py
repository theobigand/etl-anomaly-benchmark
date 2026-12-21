"""The registered analysis of the rules-versus-models comparison on constructed records."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import comparison_analysis as ca  # noqa: E402
from tools import comparison_spec as cs  # noqa: E402


def rec(group, condition, recall, operator="scale", status="completed", detector="iforest"):
    done = status == "completed"
    return {
        "group": group, "operator": operator, "condition": condition, "detector": detector,
        "level": "capped", "status": status, "completed": done, "recall": recall if done else 0.0,
        "max_recall": 1.0, "false_alert_share": 1 - recall if done else None, "seconds": 1.0,
        "features": 10,
    }  # fmt: skip


def table(group, values):
    return [rec(group, c, v) for c, v in values.items()]


def test_conditions_are_read_from_the_row_of_the_plan():
    assert ca.condition_of({"detector": "rule_baseline"}) == "train_rules"
    assert ca.condition_of({"detector": "rule_baseline", "rule_set": "ge_generic"}) == "ge_generic"
    assert ca.condition_of({"detector": "rule_baseline", "rule_set": "domain_oracle"}) == (
        "domain_oracle"
    )
    assert ca.condition_of({"detector": "knn", "representation": "encoded"}) == "ml_encoded"
    assert ca.condition_of({"detector": "knn", "representation": "numeric_only"}) == (
        "ml_numeric_only"
    )
    assert ca.base_of("knn_tuned") == "knn" and ca.base_of("autoencoder_lean") == "autoencoder"


def test_contrasts_are_first_minus_second_and_flag_unequal_information():
    records = []
    for i, g in enumerate("abcd"):
        records += table(
            g,
            {"ge_generic": 0.1, "domain_oracle": 0.9, "ml_numeric_only": 0.2 + i * 0.01,
             "ml_encoded": 0.6, "train_rules": 0.1},
        )  # fmt: skip
    out = ca.contrasts(records)
    assert (
        out["representation_effect"]["mean"] < 0.41 and out["representation_effect"]["mean"] > 0.38
    )
    assert out["representation_effect"]["reading"] == "first is higher"
    assert out["domain_knowledge_effect"]["unequal_information"] is True
    assert out["representation_effect"]["unequal_information"] is False
    assert out["generic_vs_train_rules"]["reading"] == "no detectable difference"
    assert out["domain_knowledge_effect"]["mean"] == 0.8


def test_too_few_tables_are_undetermined():
    records = table("a", {"ml_encoded": 0.5, "ml_numeric_only": 0.1})
    assert ca.contrasts(records)["representation_effect"]["reading"].startswith("undetermined")


def test_failures_count_as_zero_but_a_fault_that_cannot_be_injected_is_excluded():
    records = [
        rec("a", "ml_encoded", 0.5),
        rec("a", "ml_encoded", 0.0, status="timeout"),
        rec("a", "ml_encoded", 0.0, status="not_applicable", operator="misaligned_fields"),
    ]
    assert ca.failures(records) == {
        "planned": 3, "not_applicable": 1, "not_completed": 1, "by_status": {"timeout": 1},
    }  # fmt: skip
    kept = ca.applicable(records)
    assert len(kept) == 2 and ca.cells(kept)["a"]["ml_encoded"] == 0.25


def test_load_reads_the_attempt_log_and_results_of_a_planned_run(tmp_path):
    from campaign_runner import config_for, expand

    spec = cs.build("equal_resource")
    spec["participations"] = spec["participations"][:1]
    rows = expand(spec)
    first, second = rows[0], rows[1]
    d1 = config_for(first, spec).digest()
    d2 = config_for(second, spec).digest()
    (tmp_path / "attempts-shard0.jsonl").write_text(
        json.dumps({"digest": d1, "status": "completed"}) + "\n"
        + json.dumps({"digest": d2, "status": "failed",
                      "stderr": "refused: injection_effective"}) + "\n"
    )  # fmt: skip
    (tmp_path / d1[:16]).mkdir()
    (tmp_path / d1[:16] / "result.json").write_text(json.dumps(
        {"recall_at_k": 0.5, "max_recall": 1.0, "k": 10, "positives": 10,
         "runtime": {"seconds": 2.0}, "detector_audit": {"features": 12}}
    ))  # fmt: skip
    records = ca.load(tmp_path, spec)
    assert len(records) == len(rows)
    assert records[0]["completed"] and records[0]["recall"] == 0.5
    assert records[0]["false_alert_share"] == 0.5 and records[0]["features"] == 12
    assert records[1]["status"] == "not_applicable"
    assert records[2]["status"] == "missing"
