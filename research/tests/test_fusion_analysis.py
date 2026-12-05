"""Common-budget rank fusion: tied ranks, RRF, budgets, complementarity, freeze guard."""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib

import fusion_analysis as fa
import numpy as np
import pandas as pd
import pytest


def _series(values):
    return pd.Series(values, index=[str(i) for i in range(len(values))], dtype=float)


def test_average_ranks_give_ties_the_mean_rank_with_one_for_the_highest():
    ranks = fa.average_ranks(_series([5.0, 9.0, 5.0, 1.0]))
    assert ranks.tolist() == [2.5, 1.0, 2.5, 4.0]


def test_a_constant_member_does_not_change_the_other_members_order():
    informative = _series([0.1, 0.9, 0.5, 0.7, 0.3, 0.2, 0.8, 0.4])
    constant = _series([0.0] * 8)
    fused = fa.rrf_scores([informative, constant], c=60)
    assert fa.order(fused).tolist() == fa.order(informative).tolist()


def test_a_tied_block_contributes_the_same_term_to_each_of_its_units():
    member = _series([3.0, 3.0, 3.0, 1.0])
    terms = fa.rrf_scores([member], c=60)
    assert terms.iloc[0] == terms.iloc[1] == terms.iloc[2]
    assert terms.iloc[3] == pytest.approx(1 / (60 + 4))


def test_reciprocal_rank_fusion_adds_one_over_c_plus_rank():
    a = _series([9.0, 1.0, 5.0])
    b = _series([1.0, 9.0, 5.0])
    fused = fa.rrf_scores([a, b], c=10)
    assert fused.iloc[2] == pytest.approx(2 / (10 + 2))
    assert fused.iloc[0] == pytest.approx(1 / 11 + 1 / 13)


def test_alerts_have_exactly_k_units_and_ties_follow_the_registered_sha256_order():
    scores = pd.Series([1.0] * 6, index=list("abcdef"))
    alerts = fa.alerts(scores, 3)
    expected = sorted(scores.index, key=lambda u: hashlib.sha256(u.encode()).hexdigest())[:3]
    assert alerts == expected
    assert len(alerts) == 3


def test_alerts_select_the_highest_scores_first():
    scores = pd.Series([0.2, 0.9, 0.5], index=["x", "y", "z"])
    assert set(fa.alerts(scores, 2)) == {"y", "z"}


def test_recall_counts_found_injected_units_over_all_injected_units():
    assert fa.recall(["a", "b", "c"], ["a", "c", "d", "e"]) == 0.5


def test_complementarity_partitions_the_injected_units():
    out = fa.complementarity(["a", "b"], ["b", "c"], ["a", "b", "c", "d"])
    assert out == {"both": 1, "rule_only": 1, "ml_only": 1, "neither": 1}


def test_participation_record_holds_singles_pairs_and_families_at_one_budget():
    rng = np.random.default_rng(0)
    n = 400
    units = [str(i) for i in range(n)]
    truth = units[:20]
    scores = {}
    for det in fa.RULES + fa.ML:
        values = rng.normal(size=n)
        values[:20] += 2.0
        scores[det] = pd.Series(values, index=units)
    record = fa.evaluate_participation(scores, truth, k=20)
    assert set(record["singles"]) == set(fa.RULES + fa.ML)
    assert len(record["pairs"]) == 14
    assert {"rule", "ml", "all"} == set(record["families"])
    pair = record["pairs"]["zscore+iforest"]
    assert {"fusion", "rule", "ml", "both", "rule_only", "ml_only", "neither"} <= set(pair)
    assert pair["both"] + pair["rule_only"] + pair["ml_only"] + pair["neither"] == 20
    assert record["k"] == 20
    assert record["max_recall"] == 1.0
    assert pair["union_size"] <= 40


def test_budget_sensitivity_records_half_and_double_budget_recall():
    rng = np.random.default_rng(1)
    units = [str(i) for i in range(300)]
    scores = {d: pd.Series(rng.normal(size=300), index=units) for d in fa.RULES + fa.ML}
    record = fa.evaluate_participation(scores, units[:20], k=30)
    assert set(record["budgets"]) == {"half", "k", "double"}
    assert record["budgets"]["half"]["k"] == 15
    assert record["budgets"]["double"]["k"] == 60


def test_cluster_values_average_pairs_then_participations_before_inference():
    def rec(fusion):
        return {
            "pairs": {
                "p1": {"fusion": fusion, "rule": 0.2, "ml": 0.4},
                "p2": {"fusion": fusion + 0.2, "rule": 0.2, "ml": 0.4},
            }
        }

    parts = [
        {"cluster": "c1", "arm": "a", "record": rec(0.3)},
        {"cluster": "c1", "arm": "a", "record": rec(0.5)},
        {"cluster": "c2", "arm": "a", "record": rec(0.4)},
    ]
    values = fa.cluster_contrasts(parts, "a", "rule")
    assert values["c1"] == pytest.approx(((0.4 - 0.2) + (0.6 - 0.2)) / 2)
    assert values["c2"] == pytest.approx(((0.4 - 0.2) + (0.6 - 0.2)) / 2)
    assert set(values) == {"c1", "c2"}


def test_leave_one_cluster_out_member_never_uses_the_evaluated_clusters_labels():
    means = {"c1": (0.9, 0.1), "c2": (0.1, 0.9), "c3": (0.1, 0.9)}
    chosen = fa.selected_member(means, "c1")
    assert chosen == "ml"
    assert fa.selected_member(means, "c2") is None
    assert fa.selected_member({"c1": (0.5, 0.5)}, "c1") is None


def test_run_refuses_a_registration_that_differs_from_the_frozen_hash(tmp_path):
    registration = tmp_path / "registration.md"
    registration.write_text("changed")
    with pytest.raises(SystemExit):
        fa.verify_registration(registration, expected="0" * 64)


def test_run_accepts_the_registration_with_the_frozen_hash(tmp_path):
    registration = tmp_path / "registration.md"
    registration.write_text("frozen")
    digest = hashlib.sha256(b"frozen").hexdigest()
    assert fa.verify_registration(registration, expected=digest) == digest


def _write_run(root, name, *, detector, group, units, truth, scores, alerts=()):
    directory = root / name
    directory.mkdir(parents=True)
    config = {
        "groups": [group],
        "protocol": "P-TAB",
        "detector": detector,
        "operator": "shift",
        "severity": 2.0,
        "preprocessing": "pooled",
        "seed": 1,
    }
    (directory / "result.json").write_text(
        json.dumps(
            {
                "status": "completed",
                "config": config,
                "k": 2,
                "positives": len(truth),
                "units_scored": len(units),
                "runtime": {"seconds": 1.5, "peak_rss_mb": 100.0},
            }
        )
    )
    (directory / "ground_truth.json").write_text(
        json.dumps({"alerts": list(alerts), "truth": truth})
    )
    with (directory / "scores.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["unit", "score"])
        for unit, score in zip(units, scores, strict=True):
            writer.writerow([unit, repr(float(score))])


def test_load_participations_groups_detectors_and_checks_stored_alerts(tmp_path):
    units = [str(i) for i in range(10)]
    truth = ["0", "1"]
    for i, det in enumerate(fa.RULES + fa.ML):
        scores = [float(10 - j) for j in range(10)]
        stored = fa.alerts(pd.Series(scores, index=units), 2)
        _write_run(
            tmp_path,
            f"r{i}",
            detector=det,
            group="g1",
            units=units,
            truth=truth,
            scores=scores,
            alerts=stored,
        )
    parts, incomplete, mismatches = fa.load_participations([tmp_path])
    assert len(parts) == 1
    assert parts[0]["group"] == "g1"
    assert set(parts[0]["runs"]) == set(fa.RULES + fa.ML)
    assert mismatches == 0


def test_load_participations_counts_a_stored_alert_set_that_the_rule_does_not_reproduce(tmp_path):
    units = [str(i) for i in range(10)]
    for i, det in enumerate(fa.RULES + fa.ML):
        scores = [float(10 - j) for j in range(10)]
        _write_run(
            tmp_path,
            f"r{i}",
            detector=det,
            group="g1",
            units=units,
            truth=["0"],
            scores=scores,
            alerts=["8", "9"],
        )
    _, _, mismatches = fa.load_participations([tmp_path])
    assert mismatches == 9


def test_a_participation_missing_a_detector_is_reported_not_used(tmp_path):
    units = [str(i) for i in range(10)]
    for i, det in enumerate(fa.RULES + fa.ML[:-1]):
        scores = [float(10 - j) for j in range(10)]
        stored = fa.alerts(pd.Series(scores, index=units), 2)
        _write_run(
            tmp_path,
            f"r{i}",
            detector=det,
            group="g1",
            units=units,
            truth=["0"],
            scores=scores,
            alerts=stored,
        )
    parts, incomplete, _ = fa.load_participations([tmp_path])
    assert parts == []
    assert incomplete == [
        {"group": "g1", "arm": ("P-TAB", "shift", 2.0, "pooled"), "missing": ["lof"]}
    ]


REGISTRATION = (
    pathlib.Path(__file__).resolve().parents[2]
    / "verification/studies/exploratory_fusion_f1_2026-12-05.md"
)


def _synthetic_study(root, budget, groups=("g1", "g2", "g3", "g4"), n=300):
    rng = np.random.default_rng(7)
    units = [str(i) for i in range(n)]
    truth = units[:20]
    for group in groups:
        for di, det in enumerate(fa.RULES + fa.ML):
            values = rng.normal(size=n)
            values[:20] += 1.5 + 0.1 * di
            stored = fa.alerts(pd.Series(values, index=units), 3)
            _write_run(
                root,
                f"{group}-{det}",
                detector=det,
                group=group,
                units=units,
                truth=truth,
                scores=list(values),
                alerts=stored,
            )
    for result in root.glob("*/result.json"):
        record = json.loads(result.read_text())
        record["k"] = budget
        result.write_text(json.dumps(record))
    return {
        "clusters": {g: f"c-{g}" for g in groups},
        "curators": {f"c-{g}": f"cur{i % 2}" for i, g in enumerate(groups)},
    }


def _run_main(tmp_path, mapping, out):
    (tmp_path / "mapping.json").write_text(json.dumps(mapping))
    return fa.main(
        [
            "--runs",
            str(tmp_path / "runs"),
            "--mapping",
            str(tmp_path / "mapping.json"),
            "--registration",
            str(REGISTRATION),
            "--output",
            str(out),
        ]
    )


def test_main_writes_a_report_with_cluster_level_inference_and_holm(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=3)
    out = tmp_path / "report.json"
    code = _run_main(tmp_path, mapping, out)
    report = json.loads(out.read_text())
    assert code == 0
    assert report["participation_arms"] == 4
    assert report["registration_sha256"] == fa.REGISTRATION_SHA256
    arm = next(iter(report["arms"].values()))
    assert arm["clusters"] == ["c-g1", "c-g2", "c-g3", "c-g4"]
    rule = arm["co_primary"]["fusion_minus_rule"]
    assert set(rule["by_cluster"]) == {"c-g1", "c-g2", "c-g3", "c-g4"}
    assert rule["analysis"]["n"] == 4
    assert "holm_p" in rule["analysis"]
    assert report["holm_family_size"] == 2
    assert set(arm["budget_sensitivity_mean_over_clusters"]) == {"half", "k", "double"}
    assert arm["cost_estimate"]["all_nine"]["median_seconds"] == pytest.approx(9 * 1.5)


def test_main_refuses_when_a_stored_alert_set_does_not_follow_the_registered_rule(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=5)  # stored alerts hold 3 units
    with pytest.raises(SystemExit):
        _run_main(tmp_path, mapping, tmp_path / "r.json")
    assert not (tmp_path / "r.json").exists()
