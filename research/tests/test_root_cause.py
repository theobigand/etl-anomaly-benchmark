"""Root-cause candidates: ranking, abstention, evidence and evaluation (#182)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import incident_catalog as ic  # noqa: E402
import incident_correlation as icr  # noqa: E402
import root_cause as rc  # noqa: E402

S = ic.SECOND


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    out = tmp_path_factory.mktemp("c") / "c"
    manifest = ic.generate(2, ic.KINDS * 2, out)
    events = ic.detector_view(out)
    incidents = icr.group(events)
    diagnoses = [rc.diagnose(i, events) for i in incidents]
    return manifest, events, incidents, diagnoses


def test_every_cause_is_ranked_with_a_score_a_rule_and_its_evidence(world):
    _, _, incidents, diagnoses = world
    for incident, diagnosis in zip(incidents, diagnoses, strict=True):
        assert sorted(c["cause"] for c in diagnosis["candidates"]) == sorted(rc.CAUSES)
        assert len(diagnosis["candidates"]) == len(rc.CAUSES)
        scores = [c["score"] for c in diagnosis["candidates"]]
        assert scores == sorted(scores, reverse=True) and all(0 <= s <= 1 for s in scores)
        top = diagnosis["candidates"][0]
        assert top["evidence"] == [list(r) for r in incident["evidence"]] and top["rule"]
        assert all(c["evidence"] == [] for c in diagnosis["candidates"] if c["score"] == 0)


def test_the_diagnosis_names_the_component_of_the_earliest_failure(world):
    manifest, _, incidents, diagnoses = world
    truth = {r["scenario_id"]: r for r in manifest["incidents"]}
    for incident, diagnosis in zip(incidents, diagnoses, strict=True):
        owner = next(s for s, r in truth.items() if set(incident["runs"]) & set(r["runs"]))
        assert diagnosis["component"] == truth[owner]["component"]


def test_the_catalog_causes_are_identified_with_their_coverage_reported(world):
    manifest, _, incidents, diagnoses = world
    result = rc.evaluate(diagnoses, incidents, manifest)
    assert result["injected"] == 14 and result["with_record"] == 12 and result["diagnosed"] == 12
    assert result["abstained"] == [] and len(result["no_record"]) == 2
    assert result["top1_diagnosed"] == 1.0 and result["topk_diagnosed"] == 1.0
    assert result["mrr_diagnosed"] == 1.0 and result["component_diagnosed"] == 1.0
    assert result["unsupported_rate"] == 0.0
    assert result["top1_all_injected"] == pytest.approx(12 / 14)
    assert result["coverage_record"] == pytest.approx(12 / 14)
    assert result["coverage_diagnosed"] == pytest.approx(12 / 14) and result["k"] == 3


def test_the_slow_run_has_no_record_so_it_counts_against_every_all_injected_figure(world):
    manifest, _, incidents, diagnoses = world
    result = rc.evaluate(diagnoses, incidents, manifest)
    kinds = {r["scenario_id"]: r["kind"] for r in manifest["incidents"]}
    assert {kinds[s] for s in result["no_record"]} == {"delay"}
    assert result["top1_all_injected"] < result["top1_diagnosed"]


def inc(runs, basis=("retry",), recovered=False):
    return {
        "incident_id": "i0",
        "runs": runs,
        "basis": list(basis),
        "recovered": recovered,
        "evidence": [(r, 1, "run.failed") for r in runs],
    }


def failed(run, n, transient, cls="infrastructure", stage=None, **extra):
    out = []
    for _ in range(n):
        if stage:
            out.append(
                {
                    "timestamp": len(out) + 1,
                    "event": "stage.failed",
                    "dag_run_id": run,
                    "stage": stage,
                    "failure_class": cls,
                    **extra,
                }
            )
        out.append(
            {
                "timestamp": len(out) + 1,
                "event": "run.failed",
                "dag_run_id": run,
                "failure_class": cls,
                "transient": transient,
            }
        )
    return out


def top(diagnosis):
    return diagnosis["candidates"][0]["cause"]


def test_each_rule_fires_on_the_telemetry_signature_of_its_fault():
    storm = rc.diagnose(inc(["r"]), failed("r", 5, True, stage="load"))
    assert top(storm) == "retry_storm" and storm["status"] == "diagnosed"
    perm = rc.diagnose(inc(["r"]), failed("r", 1, False, "processing", "load"))
    assert top(perm) == "failure" and perm["component"] == "load"
    slow = failed("r", 1, True, stage="load", delay_s=30.0)
    assert top(rc.diagnose(inc(["r"], recovered=True), slow)) == "timeout"
    assert top(rc.diagnose(inc(["r"], recovered=False), slow)) == "resource_pressure"
    outage = failed("a", 1, True, stage="load") + failed("b", 1, True, stage="load")
    assert top(rc.diagnose(inc(["a", "b"], ("component", "retry")), outage)) == "unavailability"
    dep = failed("a", 1, False, stage="ingest") + failed("b", 1, False, "processing", "load")
    assert top(rc.diagnose(inc(["a", "b"], ("dependency", "retry")), dep)) == "dependency_failure"


def test_the_storm_threshold_is_four_failed_attempts_of_one_run():
    assert top(rc.diagnose(inc(["r"]), failed("r", 4, True, stage="x"))) == "retry_storm"
    three = rc.diagnose(inc(["r"]), failed("r", 3, True, stage="x"))
    assert three["candidates"][0]["cause"] != "retry_storm" or three["candidates"][0]["score"] == 0


def test_a_failure_that_matches_no_rule_is_insufficient_evidence_with_the_ranking_kept():
    vague = rc.diagnose(inc(["r"]), failed("r", 1, True, stage="load"))
    assert vague["status"] == "insufficient_evidence"
    assert [c["score"] for c in vague["candidates"]] == [0.0] * len(rc.CAUSES)
    assert vague["incident_id"] == "i0" and len(vague["candidates"]) == len(rc.CAUSES)


def test_two_candidates_closer_than_the_margin_abstain_even_when_the_best_is_strong():
    events = failed("r", 5, True, stage="load", delay_s=30.0)
    diagnosis = rc.diagnose(inc(["r"], recovered=True), events)
    scores = [c["score"] for c in diagnosis["candidates"]]
    assert scores[0] - scores[1] >= rc.MARGIN or diagnosis["status"] == "insufficient_evidence"
    close = rc.diagnose(inc(["a", "b"], ("component",)), failed("a", 5, False, "processing", "x"))
    assert (close["status"] == "diagnosed") == (
        close["candidates"][0]["score"] - close["candidates"][1]["score"] >= rc.MARGIN
    )


def test_evaluation_reports_abstention_wrong_cause_unsupported_and_ranks():
    manifest = {
        "incidents": [
            {"scenario_id": "s0", "kind": "timeout", "component": "load", "runs": ["a"]},
            {"scenario_id": "s1", "kind": "failure", "component": "load", "runs": ["b"]},
            {"scenario_id": "s2", "kind": "retry_storm", "component": "load", "runs": ["c"]},
            {"scenario_id": "s3", "kind": "delay", "component": "load", "runs": ["d"]},
        ]
    }
    incidents = [
        {"incident_id": "i0", "runs": ["a"], "evidence": [("a", 1, "x")]},
        {"incident_id": "i1", "runs": ["b"], "evidence": [("b", 1, "x")]},
        {"incident_id": "i2", "runs": ["c"], "evidence": [("c", 1, "x")]},
    ]

    def diag(iid, status, ranking, evidence, component="load"):
        return {
            "incident_id": iid,
            "status": status,
            "component": component,
            "candidates": [
                {"cause": c, "score": 1.0, "rule": "r", "evidence": evidence} for c in ranking
            ],
        }

    diagnoses = [
        diag("i0", "diagnosed", ["failure", "timeout"], [("a", 1, "x")]),  # truth at rank 2
        diag("i1", "diagnosed", ["failure"], [("zz", 9, "q")], component="ingest"),  # unsupported
        diag("i2", "insufficient_evidence", ["retry_storm"], []),  # abstained
    ]
    result = rc.evaluate(diagnoses, incidents, manifest, k=1)
    assert (
        result["diagnosed"] == 2 and result["abstained"] == ["s2"] and result["no_record"] == ["s3"]
    )
    assert result["top1_diagnosed"] == 0.5 and result["topk_diagnosed"] == 0.5
    assert result["mrr_diagnosed"] == pytest.approx((1 / 2 + 1) / 2)
    assert result["component_diagnosed"] == 0.5 and result["unsupported_rate"] == 0.5
    assert result["top1_all_injected"] == 0.25 and result["coverage_diagnosed"] == 0.5
    assert result["coverage_record"] == 0.75
    assert rc.evaluate(diagnoses, incidents, manifest, k=2)["topk_diagnosed"] == 1.0


def test_a_record_spanning_several_injected_incidents_is_no_case_and_none_is_reported():
    manifest = {
        "incidents": [
            {"scenario_id": "s0", "kind": "failure", "component": "c", "runs": ["a"]},
            {"scenario_id": "s1", "kind": "failure", "component": "c", "runs": ["b"]},
        ]
    }
    incidents = [{"incident_id": "i0", "runs": ["a", "b"], "evidence": []}]
    diagnoses = [
        {
            "incident_id": "i0",
            "status": "diagnosed",
            "component": "c",
            "candidates": [{"cause": "failure", "score": 1, "rule": "r", "evidence": []}],
        }
    ]
    result = rc.evaluate(diagnoses, incidents, manifest)
    assert result["with_record"] == 0 and result["top1_diagnosed"] is None
    assert result["mrr_diagnosed"] is None and result["unsupported_rate"] is None
    assert result["coverage_diagnosed"] == 0.0
