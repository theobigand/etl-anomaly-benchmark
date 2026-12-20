"""Run reconciliation on a constructed result folder."""

from __future__ import annotations

import json

from tools import run_reconciliation as rr

SPEC = {
    "study": "t",
    "purpose": "exploratory",
    "owner_seed": 1,
    "detectors": ["zscore", "iqr"],
    "arms": [{"protocol": "P-TAB", "operator": "registered", "severity": 0.0}],
    "participations": [{"category": "C1", "group": "g", "protocol": "P-TAB", "train_rows": 500}],
}


def test_attempts_final_status_and_late_results_are_kept_apart(tmp_path):
    digests = [rr.cr.config_for(r, SPEC).digest() for r in rr.cr.expand(SPEC)]
    assert len(digests) == 2
    first, second = digests
    lines = [
        {"digest": first, "status": "timeout"},
        {"digest": first, "status": "completed"},
        {"digest": second, "status": "timeout"},
        {"digest": "f" * 64, "status": "completed"},
    ]
    (tmp_path / "attempts-shard0.jsonl").write_text("\n".join(map(json.dumps, lines)) + "\n")
    for d in digests:  # the second run has a late result although its last attempt timed out
        (tmp_path / d[:16]).mkdir()
        (tmp_path / d[:16] / "result.json").write_text("{}")
    out = rr.reconcile(tmp_path, SPEC)
    assert (out["planned_runs"], out["attempts"], out["attempted_runs"]) == (2, 4, 2)
    assert out["runs_attempted_more_than_once"] == 1
    assert out["attempts_by_status"] == {"completed": 2, "timeout": 2}
    assert out["final_status"] == {"completed": 1, "timeout": 1}
    assert out["stored_results"] == 2
    assert out["stored_results_whose_last_attempt_was_not_completed"] == 1
    assert out["runs_without_stored_result"] == 0
    assert out["runs_that_timed_out_at_least_once"] == 2
    assert out["runs_retried_after_a_timeout_and_stored"] == 2
    assert out["attempted_digests_outside_the_plan"] == 1
