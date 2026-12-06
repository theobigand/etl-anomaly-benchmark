"""Invariants of the source-level utilization audit, checked against the committed evidence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import utilization_audit as ua

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def inventory():
    return ua.build(ROOT)


def test_units_are_counted_separately(inventory):
    counts = inventory["counts"]
    assert (counts["records"], counts["groups"], counts["clusters"]) == (338, 235, 231)
    assert counts["records_in_groups"] + counts["records_ungrouped"] == 338
    assert sum(counts["reason_codes"].values()) == 235


def test_every_group_has_a_concrete_coded_reason(inventory):
    vague = {"profile-only", "not selected", "out of scope", "closed"}
    for group in inventory["groups"]:
        assert group["reason_code"] in ua.REASON_CODES
        assert len(group["reason"]) > 15 and group["reason"].lower() not in vague


def test_reserved_groups_are_never_selected_for_a_study(inventory):
    for group in inventory["groups"]:
        if group["reason_code"].startswith("reserved"):
            assert group["e4_probe"] is None and group["e4_runs"] is None


def test_the_latest_attempt_per_digest_decides(tmp_path):
    log = tmp_path / "attempts.jsonl"
    rows = [
        {"digest": "a", "status": "failed", "config": {"groups": ["g"]}},
        {"digest": "a", "status": "completed", "config": {"groups": ["g"]}},
        {"digest": "b", "status": "timeout", "config": {"groups": ["g"]}},
    ]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    assert ua.completed_groups(log) == {
        "g": {"completed": 1, "failed": 1, "reasons": {"timeout": 1}}
    }
    assert ua.completed_groups(None) == {}


def test_a_group_with_a_completed_extension_run_counts_as_evaluated():
    code, _ = ua.reason(
        "g", "descriptive_profile_only", {}, {"g": {"completed": 3, "failed": 0, "reasons": {}}}
    )
    assert code == "evaluated"
    code, _ = ua.reason("g", "reserved_holdout", {}, {})
    assert code == "reserved_confirmatory"


def test_the_matrix_lists_every_group(inventory):
    markdown = ua.matrix_markdown(inventory)
    assert markdown.count("\n| ") >= 235


def test_a_directory_of_logs_is_merged(tmp_path):
    for name, status in (("attempts.a.jsonl", "completed"), ("attempts.b.jsonl", "failed")):
        row = {"digest": name, "status": status, "config": {"groups": ["g"]}}
        (tmp_path / name).write_text(json.dumps(row))
    assert ua.completed_groups(tmp_path) == {
        "g": {"completed": 1, "failed": 1, "reasons": {"other_failure": 1}}
    }


def _log(tmp_path, rows):
    for name, status, group, stderr in rows:
        entry = {"digest": name, "status": status, "stderr": stderr, "config": {"groups": [group]}}
        (tmp_path / f"attempts.{name}.jsonl").write_text(json.dumps(entry))
    return ua.completed_groups(tmp_path)


def test_failed_runs_carry_a_reason_per_group(tmp_path):
    runs = _log(
        tmp_path,
        [
            ("a", "failed", "g", "refused: below_floor: 91 units"),
            ("b", "failed", "g", "refused: below_floor: 91 units"),
            ("c", "timeout", "h", ""),
            ("d", "failed", "k", "x choose_within y"),
        ],
    )
    assert runs["g"]["reasons"] == {"refused_below_floor": 2}
    selection = {"selected": [{"group": g} for g in ("g", "h", "k", "m")], "blocked": []}
    expected = {
        "g": "refused_below_floor",
        "h": "timeout_only",
        "k": "injection_not_possible",
        "m": "not_run",
    }
    for group, code in expected.items():
        assert ua.reason(group, "descriptive_profile_only", selection, runs)[0] == code


def test_a_group_with_one_completed_run_is_evaluated_even_if_other_runs_failed(tmp_path):
    runs = _log(
        tmp_path, [("a", "completed", "g", ""), ("b", "failed", "g", "refused: below_floor")]
    )
    selection = {"selected": [{"group": "g"}], "blocked": []}
    assert ua.reason("g", "descriptive_profile_only", selection, runs)[0] == "evaluated"
