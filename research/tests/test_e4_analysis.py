"""E4 analysis helpers: failure classification, attempt table, size dependence, sign agreement."""

from __future__ import annotations

import json

import e4_analysis as e4
import pytest


def test_failure_reasons_are_classified_from_the_recorded_error():
    assert e4.failure_reason({"status": "timeout"}) == "timeout"
    assert (
        e4.failure_reason({"status": "failed", "stderr": "refused: below_floor: 91"})
        == "refused_below_floor"
    )
    assert (
        e4.failure_reason({"status": "failed", "stderr": "x choose_within y"})
        == "injection_not_possible"
    )
    assert e4.failure_reason({"status": "failed", "stderr": "boom"}) == "other_failure"
    assert e4.failure_reason({"status": "failed"}) == "other_failure"


def test_attempt_table_uses_the_latest_status_per_digest_across_logs(tmp_path):
    def row(digest, status, group, protocol="P-TAB", stderr=""):
        return {
            "digest": digest,
            "status": status,
            "stderr": stderr,
            "config": {"groups": [group], "protocol": protocol},
        }

    (tmp_path / "attempts.a.jsonl").write_text(
        "\n".join(json.dumps(r) for r in [row("1", "failed", "g1"), row("2", "completed", "g2")])
    )
    (tmp_path / "attempts.b.jsonl").write_text(
        "\n".join(
            json.dumps(r)
            for r in [row("1", "completed", "g1"), row("3", "timeout", "g3", "P-NEST")]
        )
    )
    table = e4.attempt_table(tmp_path)
    assert table["attempted"] == 3
    assert table["by_protocol"] == {"P-NEST": {"timeout": 1}, "P-TAB": {"completed": 2}}
    assert table["groups_without_completed_run"] == ["g3"]


def test_spearman_needs_four_clusters_and_detects_a_monotone_link():
    values = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 4.0}
    size = {"a": 10.0, "b": 20.0, "c": 30.0, "d": 40.0}
    assert e4.spearman(values, size)["rho"] == pytest.approx(1.0)
    assert e4.spearman({"a": 1.0, "b": 2.0, "c": 3.0}, size) is None


def test_sign_agreement_skips_arms_without_analysis_or_reference():
    arms = {
        "P-TAB|scale|3.0|pooled": {"analysis": {"mean": 0.1}},
        "P-TAB|shift|2.0|pooled": {"analysis": {"mean": -0.1}},
        "P-TAB|shift|8.0|pooled": {"analysis": None},
        "P-TS|x|1.0|pooled": {"analysis": {"mean": 0.2}},
    }
    reference = {
        "P-TAB|scale|3.0|pooled": {"pooled": {"mean": 0.05}},
        "P-TAB|shift|2.0|pooled": {"pooled": {"mean": 0.04}},
        "P-TAB|shift|8.0|pooled": {"pooled": {"mean": 0.1}},
    }
    out = e4.sign_agreement(arms, reference)
    assert set(out) == {"P-TAB|scale|3.0|pooled", "P-TAB|shift|2.0|pooled"}
    assert out["P-TAB|scale|3.0|pooled"]["same_sign"] is True
    assert out["P-TAB|shift|2.0|pooled"]["same_sign"] is False


def test_a_completed_attempt_wins_over_an_interrupted_one_in_another_log(tmp_path):
    def row(status, code):
        return json.dumps(
            {"digest": "1", "status": status, "returncode": code, "config": {"groups": ["g"]}}
        )

    (tmp_path / "attempts.a.jsonl").write_text(row("completed", 0))
    (tmp_path / "attempts.b.jsonl").write_text(row("failed", -10))
    latest = e4.latest_attempts(sorted(tmp_path.glob("attempts*.jsonl")))
    assert latest["1"]["status"] == "completed"
