"""Pilot analysis: family means, cluster differences, inference, registered sizing."""

from __future__ import annotations

import json

import numpy as np
import pilot_analysis as pa
import pytest


def _run(group, protocol, detector, recall, *, category="C2a", k=12, positives=20, seed=1):
    return {
        "status": "completed",
        "protocol": protocol,
        "k": k,
        "positives": positives,
        "recall_at_k": recall,
        "config": {
            "groups": [group],
            "category": category,
            "protocol": protocol,
            "detector": detector,
            "seed": seed,
        },
    }


def _runs_for(group, protocol, r_value, m_value, category="C2a"):
    runs = [_run(group, protocol, d, r_value, category=category) for d in pa.RULE_FAMILY[protocol]]
    runs += [_run(group, protocol, d, m_value, category=category) for d in pa.ML_FAMILY]
    return runs


def test_family_means_and_participation_difference():
    runs = [
        _run("g", "P-TAB", "zscore", 0.4),
        _run("g", "P-TAB", "iqr", 0.2),
        *[_run("g", "P-TAB", d, 0.1) for d in pa.ML_FAMILY],
    ]
    (part,) = pa.participations(runs)
    assert part["rule"] == pytest.approx(0.3) and part["ml"] == pytest.approx(0.1)
    assert part["difference"] == pytest.approx(0.2) and part["complete"] is True


def test_failed_member_is_dropped_but_a_family_without_members_is_incomplete():
    runs = _runs_for("g", "P-TAB", 0.5, 0.2)
    runs = [r for r in runs if r["config"]["detector"] != "knn"]
    (part,) = pa.participations(runs)
    assert part["complete"] is True and part["ml_members"] == len(pa.ML_FAMILY) - 1
    only_rule = [r for r in runs if r["config"]["detector"] in ("zscore", "iqr")]
    (part,) = pa.participations(only_rule)
    assert part["complete"] is False and part["difference"] is None


def test_cluster_differences_average_participations_and_filter_protocols():
    runs = _runs_for("a", "P-TAB", 0.6, 0.2) + _runs_for("b", "P-TS", 0.2, 0.2, category="C3")
    runs += _runs_for("c", "P-SEQ", 1.0, 0.0, category="C4")
    parts = pa.participations(runs)
    clusters = {"a": "X", "b": "X", "c": "Y"}
    diffs = pa.cluster_differences(parts, clusters, protocols=("P-TAB", "P-TS"))
    assert diffs == {"X": pytest.approx(0.2)}  # (0.4 + 0.0) / 2, P-SEQ cluster filtered out
    every = pa.cluster_differences(parts, clusters, protocols=None)
    assert every["Y"] == pytest.approx(1.0)


def test_analyse_reports_inference_and_sensitivities():
    rng = np.random.default_rng(0)
    diffs = {f"c{i}": float(0.08 + rng.normal(0, 0.1)) for i in range(16)}
    curators = {c: f"cur{i % 5}" for i, c in enumerate(diffs)}
    out = pa.analyse(diffs, curators, seed=207645263)
    values = np.array(list(diffs.values()))
    assert out["n"] == 16 and out["mean"] == pytest.approx(values.mean())
    assert out["sd"] == pytest.approx(values.std(ddof=1))
    lo, hi = out["t_ci95"]
    assert lo < out["mean"] < hi
    assert 0 < out["permutation_p"] <= 1 and 0 < out["t_p"] <= 1
    assert out["loco_range"][0] <= out["mean"] <= out["loco_range"][1]
    assert len(out["bootstrap_ci95"]) == 2 and len(out["curator_block_ci95"]) == 2
    again = pa.analyse(diffs, curators, seed=207645263)
    assert again == out  # determinism


def test_sizing_applies_registered_ratio_floor_and_design_effects():
    sizing = pa.sizing(sd=0.10, n=24)
    assert sizing["ratio"] >= 1.55 and sizing["n_eff"] == 18
    by_de = {row["design_effect"]: row["clusters"] for row in sizing["by_design_effect"]}
    assert set(by_de) == {1.0, 1.3, 1.6, 2.0}
    assert by_de[1.0] < by_de[1.3] < by_de[1.6] < by_de[2.0]
    # r = 1.55, sigma-hat 0.10, delta 0.05, DE 1.3 needs 102 clusters (registered planning figure)
    fixed = pa.sizing(sd=0.10, n=16)
    assert fixed["ratio"] == pytest.approx(1.55) or fixed["ratio"] > 1.55
    sens = {(row["ratio"], row["design_effect"]): row["clusters"] for row in fixed["sensitivity"]}
    assert sens[(1.55, 1.3)] == 102 and sens[(1.4, 1.3)] == 84


def test_cli_reads_runs_and_writes_a_report(tmp_path):
    runs_dir = tmp_path / "runs"
    for i, run in enumerate(_runs_for("a", "P-TAB", 0.5, 0.3) + _runs_for("b", "P-TAB", 0.4, 0.3)):
        d = runs_dir / f"r{i}"
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps(run))
    fail = runs_dir / "f"
    fail.mkdir()
    (fail / "failure.json").write_text(json.dumps({"status": "failed"}))
    mapping = tmp_path / "map.json"
    mapping.write_text(
        json.dumps({"clusters": {"a": "A", "b": "B"}, "curators": {"A": "u1", "B": "u2"}})
    )
    out = tmp_path / "report.json"
    argv = ["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)]
    assert pa.main(argv) == 0
    report = json.loads(out.read_text())
    assert report["primary"]["n"] == 2 and report["failed_runs"] == 1
    assert report["participations"]["total"] == 2


def test_mismatched_pairing_makes_the_participation_invalid():
    runs = _runs_for("g", "P-TAB", 0.5, 0.2)
    runs[3]["config"]["seed"] = 999  # one member ran on different injected data
    (part,) = pa.participations(runs)
    assert part["complete"] is False and part["pairing_valid"] is False
    runs = _runs_for("g", "P-TAB", 0.5, 0.2)
    runs[4]["positives"] = 21
    (part,) = pa.participations(runs)
    assert part["pairing_valid"] is False


def test_duplicate_detector_runs_are_refused_not_double_counted():
    runs = _runs_for("g", "P-TAB", 0.5, 0.2)
    runs.append(dict(runs[0]))
    (part,) = pa.participations(runs)
    assert part["pairing_valid"] is False


def _schedule(groups):
    return [
        {"group": g, "protocol": "P-TAB", "category": "C2a", "detector": d, "seed": 1}
        for g in groups
        for d in (*pa.RULE_FAMILY["P-TAB"], *pa.ML_FAMILY)
    ]


def test_attrition_counts_scheduled_runs_and_participations_with_no_result():
    runs = _runs_for("a", "P-TAB", 0.5, 0.2)
    runs = [r for r in runs if r["config"]["detector"] != "lof"]
    report = pa.attrition(runs, _schedule(["a", "b"]))
    assert report["scheduled_runs"] == 18 and report["completed_runs"] == 8
    assert report["by_detector"]["lof"] == {"scheduled": 2, "completed": 0}
    assert report["participations_scheduled"] == 2
    assert report["participations_without_result"] == [["b", "C2a", "P-TAB"]]


def test_bounds_replace_missing_participations_by_zero_and_extremes():
    runs = _runs_for("a", "P-TAB", 0.6, 0.2)  # d = 0.4
    parts = pa.participations(runs)
    scheduled = [("a", "C2a", "P-TAB"), ("b", "C2a", "P-TAB")]
    clusters = {"a": "A", "b": "B"}
    out = pa.bounds(parts, scheduled, clusters, protocols=("P-TAB", "P-TS"))
    assert out["observed_only"] == pytest.approx(0.4)
    assert out["missing_as_zero"] == pytest.approx(0.2)
    assert out["missing_as_plus_max"] == pytest.approx(0.7)
    assert out["missing_as_minus_max"] == pytest.approx(-0.3)


def test_fixed_membership_uses_only_ml_members_present_in_every_primary_participation():
    full = _runs_for("a", "P-TAB", 0.6, 0.2)
    thin = [
        r
        for r in _runs_for("b", "P-TAB", 0.6, 0.2)
        if r["config"]["detector"] not in ("lof", "knn")
    ]
    # lof and knn are only in participation a, and member scores differ so that membership matters
    for r in full:
        if r["config"]["detector"] in ("lof", "knn"):
            r["recall_at_k"] = 0.9
    parts = pa.participations(full + thin)
    clusters = {"a": "A", "b": "B"}
    fixed = pa.fixed_membership_differences(full + thin, parts, clusters)
    assert fixed["members"] == sorted(set(pa.ML_FAMILY) - {"lof", "knn"})
    assert fixed["differences"] == {"A": pytest.approx(0.4), "B": pytest.approx(0.4)}
    # the unrestricted means differ for cluster A because lof and knn pull the ML mean up
    free = pa.cluster_differences(parts, clusters)
    assert free["A"] < 0.4


def test_report_is_labelled_as_pilot_not_confirmatory(tmp_path):
    runs_dir = tmp_path / "runs"
    for i, run in enumerate(_runs_for("a", "P-TAB", 0.5, 0.3) + _runs_for("b", "P-TAB", 0.4, 0.3)):
        d = runs_dir / f"r{i}"
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps(run))
    mapping = tmp_path / "map.json"
    mapping.write_text(
        json.dumps({"clusters": {"a": "A", "b": "B"}, "curators": {"A": "u", "B": "v"}})
    )
    out = tmp_path / "r.json"
    (runs_dir / "attempts.jsonl").write_text(
        json.dumps({"status": "timeout"}) + "\n" + json.dumps({"status": "completed"}) + "\n"
    )
    pa.main(["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)])
    report = json.loads(out.read_text())
    assert report["evidence_class"] == "pilot_design_evidence_not_confirmatory"
    assert report["attempt_statuses"] == {"completed": 1, "timeout": 1}


def _artifact(tmp_path, name, *, group="g1", digest="d1", event_digest="d1", purpose="pilot"):
    run = tmp_path / name
    run.mkdir()
    config = {"groups": [group], "purpose": "pilot", "study": "s"}
    (run / "result.json").write_text(
        json.dumps({"status": "completed", "config": config, "config_sha256": digest})
    )
    event = {"config_sha256": event_digest, "groups": [group], "purpose": purpose}
    (run / "ledger_event.json").write_text(json.dumps(event))


def test_artifact_integrity_flags_divergence_from_governance_records(tmp_path):
    _artifact(tmp_path, "ok")
    _artifact(tmp_path, "digest", event_digest="other")
    _artifact(tmp_path, "unexposed", group="g9")
    _artifact(tmp_path, "purpose", purpose="confirmatory")
    (tmp_path / "noevent").mkdir()
    (tmp_path / "noevent" / "result.json").write_text(
        json.dumps({"config": {"groups": ["g1"], "purpose": "pilot"}, "config_sha256": "d"})
    )
    report = pa.artifact_integrity(tmp_path, exposed={"g1"}, purpose="pilot")
    assert report["runs"] == 5
    assert report["violations"] == {
        "digest": ["digest"],
        "unexposed_group": ["unexposed"],
        "purpose": ["purpose"],
        "missing_ledger_event": ["noevent"],
    }
