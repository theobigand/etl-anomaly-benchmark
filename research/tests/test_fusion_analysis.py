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
    assert rule["analysis"]["holm_p"] >= rule["analysis"]["permutation_p"]
    assert 0 < rule["analysis"]["holm_p"] <= 1
    assert report["holm_family_size"] == 2
    assert set(arm["budget_sensitivity_mean_over_clusters"]) == {"half", "k", "double"}
    assert arm["cost_estimate"]["all_nine"]["median_seconds"] == pytest.approx(9 * 1.5)


def test_main_refuses_when_a_stored_alert_set_does_not_follow_the_registered_rule(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=5)  # stored alerts hold 3 units
    with pytest.raises(SystemExit):
        _run_main(tmp_path, mapping, tmp_path / "r.json")
    assert not (tmp_path / "r.json").exists()


UNITS = [str(i) for i in range(10)]
RULE_SCORES = [10.0 - i for i in range(10)]  # unit 0 is the most anomalous, then 1, 2, ...
ML_SCORES = [0.5, 1.0, 10.0, 9.0, 0.1, 0.2, 0.3, 0.4, 0.05, 0.06]  # units 2, 3, 1, 0, 7, ...
ARM = ("P-TAB", "shift", 2.0, "pooled")


def _scenario(truth, k=2):
    """Rule members rank 0,1 first and ML members rank 2,3 first; their fusion at k=2 is {2, 0}."""
    scores = {d: pd.Series(RULE_SCORES, index=UNITS) for d in fa.RULES}
    scores.update({d: pd.Series(ML_SCORES, index=UNITS) for d in fa.ML})
    return fa.evaluate_participation(scores, truth, k=k)


def test_fusion_recovers_the_unit_each_member_finds_alone_at_the_same_budget():
    record = _scenario(["0", "2"])
    pair = record["pairs"]["zscore+iforest"]
    assert (pair["rule"], pair["ml"], pair["fusion"]) == (0.5, 0.5, 1.0)
    assert {key: pair[key] for key in ("both", "rule_only", "ml_only", "neither")} == {
        "both": 0,
        "rule_only": 1,
        "ml_only": 1,
        "neither": 0,
    }
    assert (pair["union"], pair["union_size"]) == (1.0, 4)
    assert set(record["singles"].values()) == {0.5}
    assert record["positives"] == 2
    assert record["units"] == 10


def test_every_pair_is_named_rule_plus_ml_and_the_constant_sensitivity_uses_them():
    record = _scenario(["0", "2"])
    names = {f"{r}+{m}" for r in fa.RULES for m in fa.ML}
    assert set(record["pairs"]) == names
    assert set(record["c_sensitivity"]) == {"10", "100"}
    for table in record["c_sensitivity"].values():
        assert table == dict.fromkeys(names, 1.0)


def test_budgets_are_half_k_and_double_with_their_own_recall():
    record = _scenario(["0", "2"])
    half, same, double = (record["budgets"][b] for b in ("half", "k", "double"))
    assert (half["k"], same["k"], double["k"]) == (1, 2, 4)
    one = half["pairs"]["zscore+iforest"]
    assert (one["rule"], one["ml"], one["fusion"], one["union_size"]) == (0.5, 0.5, 0.5, 2)
    four = double["pairs"]["zscore+iforest"]
    assert (four["rule"], four["ml"], four["fusion"], four["union_size"]) == (1.0, 1.0, 1.0, 4)
    assert record["pairs"] == same["pairs"]


def test_family_fusions_report_their_members_mean():
    record = _scenario(["0", "2"])
    assert record["families"]["rule"] == {"fusion": 0.5, "members_mean": 0.5}
    assert record["families"]["ml"] == {"fusion": 0.5, "members_mean": 0.5}
    assert record["families"]["all"] == {"fusion": 0.5, "members_mean": 0.5}


def test_the_highest_scores_are_the_alerts_so_a_low_scored_positive_is_missed():
    record = _scenario(["8", "9"])
    assert set(record["singles"].values()) == {0.0}
    assert record["pairs"]["iqr+lof"]["fusion"] == 0.0


@pytest.mark.parametrize(("truth", "expected"), [(["0"], 1.0), (["0", "1", "2", "3"], 0.5)])
def test_the_attainable_recall_is_k_over_the_injected_count_capped_at_one(truth, expected):
    assert _scenario(truth)["max_recall"] == expected


def test_a_zero_budget_selects_no_alert():
    scores = pd.Series([3.0, 2.0, 1.0], index=["a", "b", "c"])
    assert fa.alerts(scores, 0) == []


def test_a_missing_score_is_an_error_not_a_low_score():
    scores = pd.Series([1.0, float("nan")], index=["a", "b"])
    with pytest.raises(ValueError, match="^a missing score is not a score$"):
        fa.alerts(scores, 1)
    members = {d: pd.Series(RULE_SCORES, index=UNITS) for d in fa.RULES + fa.ML}
    members["knn"] = pd.Series([float("nan")] + RULE_SCORES[1:], index=UNITS)
    with pytest.raises(ValueError, match="^a missing score is not a score$"):
        fa.evaluate_participation(members, ["0"], k=2)


def test_recall_needs_a_positive_unit():
    with pytest.raises(ValueError, match="^recall needs at least one positive unit$"):
        fa.recall(["a"], [])


def test_the_arm_defaults_are_the_registered_operator_without_severity_and_pooled_features():
    assert fa.arm_of({"protocol": "P-TAB"}) == ("P-TAB", "registered", 0.0, "pooled")
    full = {
        "protocol": "P-TS",
        "operator": "spike",
        "severity": 4,
        "preprocessing": "series_scaled",
    }
    assert fa.arm_of(full) == ("P-TS", "spike", 4.0, "series_scaled")


def test_the_member_chosen_without_the_evaluated_clusters_labels_is_the_stronger_elsewhere():
    means = {"c1": (0.9, 0.1), "c2": (0.8, 0.2), "c3": (0.1, 0.9)}
    assert fa.selected_member(means, "c3") == "rule"
    assert fa.selected_member(means, "c1") == "ml"
    assert fa.selected_member({"c1": (0.5, 0.5), "c2": (0.5, 0.5)}, "c1") is None


def test_inference_needs_three_clusters_and_carries_the_seed():
    curators = {"a": "x", "b": "y", "c": "x"}
    assert fa.infer({"a": 0.1, "b": 0.2}, curators, seed=5) is None
    result = fa.infer({"a": 0.1, "b": 0.2, "c": 0.4}, curators, seed=5)
    assert result["n"] == 3
    assert result["seed"] == 5


def _selection_parts():
    def record(fusion, rule, ml):
        pairs = {
            f"{r}+{m}": {"fusion": fusion, "rule": rule, "ml": ml} for r in fa.RULES for m in fa.ML
        }
        return {"pairs": pairs}

    return [
        {"cluster": "c1", "arm": ARM, "record": record(0.5, 0.9, 0.1)},
        {"cluster": "c2", "arm": ARM, "record": record(0.5, 0.7, 0.3)},
        {"cluster": "c3", "arm": ARM, "record": record(0.5, 0.2, 0.8)},
        {
            "cluster": "c9",
            "arm": ("P-TS", "spike", 4.0, "series_scaled"),
            "record": record(0, 0, 0),
        },
    ]


def test_selected_member_contrasts_use_only_the_other_clusters_of_the_same_arm():
    values = fa.selected_contrasts(_selection_parts(), ARM)
    assert values == pytest.approx({"c1": 0.4, "c2": -0.2, "c3": 0.3})


def _loaded_part(scale):
    seconds = {d: float(i + 1) * scale for i, d in enumerate(fa.RULES + fa.ML)}
    return {
        "runtime": {
            d: {"seconds": s, "peak_rss_mb": 100.0 * (i + 1)}
            for i, (d, s) in enumerate(seconds.items())
        }
    }


def test_the_cost_estimate_sums_member_seconds_and_takes_the_largest_member_memory():
    cost = fa._cost([_loaded_part(1), _loaded_part(2), _loaded_part(3)])
    # seconds: zscore 1, iqr 2, then iforest..lof 3..9; the scale-2 part is the median
    assert cost["all_nine"] == {"median_seconds": 90.0, "median_peak_rss_mb": 900.0}
    assert cost["rule_family"]["median_seconds"] == 6.0
    assert cost["ml_family"]["median_seconds"] == 2 * (3 + 4 + 5 + 6 + 7 + 8 + 9)
    assert cost["rule_family"]["median_peak_rss_mb"] == 200.0
    assert cost["ml_family"]["median_peak_rss_mb"] == 900.0
    assert cost["pair_mean"]["median_seconds"] == pytest.approx(2 * (1.5 + 6.0))
    assert cost["pair_mean"]["median_peak_rss_mb"] == pytest.approx(
        np.mean([max(r, m) for r in (100, 200) for m in (300, 400, 500, 600, 700, 800, 900)])
    )
    assert cost["single_median_seconds"]["knn"] == 2 * 8.0


def _scenario_parts():
    parts = []
    for cluster in ("c1", "c2", "c3"):
        record = _scenario(["0", "2"])
        record["evaluation_seconds"] = 0.0
        parts.append(
            {
                "cluster": cluster,
                "arm": ARM,
                "runtime": _loaded_part(1)["runtime"],
                "record": record,
            }
        )
    return parts


def test_report_aggregates_exact_gains_complementarity_and_sensitivities_by_cluster():
    curators = {"c1": "x", "c2": "y", "c3": "x"}
    out = fa.report(_scenario_parts(), curators, seed=3)
    assert set(out) == {"arms", "holm_family_size"}
    arm = out["arms"]["P-TAB|shift|2.0|pooled"]
    assert set(arm) == {
        "participations",
        "clusters",
        "units_and_k_by_cluster",
        "co_primary",
        "secondary",
        "family_fusions_minus_members_mean",
        "complementarity_share_of_injected",
        "budget_sensitivity_mean_over_clusters",
        "budget_double_reference",
        "c_sensitivity_fusion_recall_mean_over_clusters",
        "cost_estimate",
        "fusion_step_median_seconds",
    }
    assert arm["participations"] == 3
    assert arm["units_and_k_by_cluster"]["c1"] == {"units": 10, "k": 2, "max_recall": 1.0}
    gains = {name: block["by_cluster"] for name, block in arm["co_primary"].items()}
    assert gains == {
        "fusion_minus_rule": dict.fromkeys(("c1", "c2", "c3"), 0.5),
        "fusion_minus_ml": dict.fromkeys(("c1", "c2", "c3"), 0.5),
    }
    assert set(arm["secondary"]) == {
        "fusion_minus_member_average",
        "fusion_minus_best_member_in_hindsight_oracle",
        "fusion_minus_leave_one_cluster_out_member",
    }
    assert arm["secondary"]["fusion_minus_member_average"]["by_cluster"]["c1"] == 0.5
    assert (
        arm["secondary"]["fusion_minus_best_member_in_hindsight_oracle"]["by_cluster"]["c2"] == 0.5
    )
    assert set(arm["family_fusions_minus_members_mean"]) == {"rule", "ml", "all"}
    assert arm["family_fusions_minus_members_mean"]["all"]["by_cluster"]["c3"] == 0.0
    assert arm["complementarity_share_of_injected"] == {
        "both": 0.0,
        "rule_only": 0.5,
        "ml_only": 0.5,
        "neither": 0.0,
    }
    assert arm["budget_sensitivity_mean_over_clusters"] == {
        "half": {"fusion_minus_rule": 0.0, "fusion_minus_ml": 0.0},
        "k": {"fusion_minus_rule": 0.5, "fusion_minus_ml": 0.5},
        "double": {"fusion_minus_rule": 0.0, "fusion_minus_ml": 0.0},
    }
    assert arm["budget_double_reference"] == {"union_recall": 1.0, "fusion_recall": 1.0}
    assert arm["c_sensitivity_fusion_recall_mean_over_clusters"] == {"10": 1.0, "100": 1.0}
    assert out["holm_family_size"] == 2
    assert arm["co_primary"]["fusion_minus_rule"]["analysis"]["seed"] == 3


def test_main_reports_the_manifest_digest_the_incomplete_arms_and_the_seed(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=3)
    manifest = tmp_path / "MANIFEST.sha256"
    manifest.write_text("abc  file\n")
    (tmp_path / "mapping.json").write_text(json.dumps(mapping))
    out = tmp_path / "report.json"
    fa.main(
        [
            "--runs", str(tmp_path / "runs"),
            "--mapping", str(tmp_path / "mapping.json"),
            "--registration", str(REGISTRATION),
            "--manifest", str(manifest),
            "--seed", "11",
            "--output", str(out),
        ]
    )  # fmt: skip
    report = json.loads(out.read_text())
    assert set(report) == {
        "study",
        "registration_sha256",
        "manifest_sha256",
        "stored_alert_mismatches",
        "participation_arms",
        "incomplete",
        "arms",
        "holm_family_size",
    }
    assert report["study"] == "exploratory-fusion-f1-2026-12-05"
    assert report["manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert report["stored_alert_mismatches"] == 0
    assert report["incomplete"] == []
    arm = report["arms"]["P-TAB|shift|2.0|pooled"]
    assert arm["co_primary"]["fusion_minus_ml"]["analysis"]["seed"] == 11


def test_a_failed_run_is_skipped_without_hiding_the_runs_after_it(tmp_path):
    units = [str(i) for i in range(10)]
    scores = [float(10 - j) for j in range(10)]
    stored = fa.alerts(pd.Series(scores, index=units), 2)
    for i, det in enumerate(fa.RULES + fa.ML):
        _write_run(
            tmp_path, f"b{i}", detector=det, group="g1", units=units, truth=["0"],
            scores=scores, alerts=stored,
        )  # fmt: skip
    _write_run(
        tmp_path, "a-failed", detector="zscore", group="g1", units=units, truth=["0"],
        scores=scores, alerts=stored,
    )  # fmt: skip
    failed = tmp_path / "a-failed" / "result.json"
    failed.write_text(json.dumps({**json.loads(failed.read_text()), "status": "failed"}))
    parts, incomplete, mismatches = fa.load_participations([tmp_path])
    assert len(parts) == 1
    assert (incomplete, mismatches) == ([], 0)
    assert parts[0]["seed"] == 1
    assert parts[0]["k"] == 2
    assert parts[0]["truth"] == ["0"]
    assert parts[0]["runtime"]["zscore"] == {"seconds": 1.5, "peak_rss_mb": 100.0}


def test_two_completed_runs_of_one_detector_in_a_participation_are_an_error(tmp_path):
    units = [str(i) for i in range(10)]
    scores = [float(10 - j) for j in range(10)]
    stored = fa.alerts(pd.Series(scores, index=units), 2)
    for name in ("one", "two"):
        _write_run(
            tmp_path, name, detector="knn", group="g1", units=units, truth=["0"],
            scores=scores, alerts=stored,
        )  # fmt: skip
    with pytest.raises(ValueError, match="duplicate completed run for .* knn"):
        fa.load_participations([tmp_path])


def test_an_unfrozen_registration_names_both_digests(tmp_path):
    registration = tmp_path / "registration.md"
    registration.write_text("changed")
    actual = hashlib.sha256(b"changed").hexdigest()
    with pytest.raises(SystemExit, match=f"has sha256 {actual}, expected {'0' * 64}"):
        fa.verify_registration(registration, expected="0" * 64)


def test_no_budget_means_no_alert_and_no_recall_for_any_method():
    record = _scenario(["0"], k=0)
    assert set(record["singles"].values()) == {0.0}
    assert record["pairs"]["zscore+iforest"]["fusion"] == 0.0
    assert record["pairs"]["zscore+iforest"]["union_size"] == 0


def test_every_analysis_in_the_report_carries_the_given_seed_and_selection_uses_other_clusters():
    parts = _scenario_parts()
    for part, (rule, ml) in zip(parts, ((0.9, 0.1), (0.7, 0.3), (0.2, 0.8)), strict=True):
        for pair in part["record"]["pairs"].values():
            pair.update(fusion=0.5, rule=rule, ml=ml)
    arms = fa.report(parts, {"c1": "x", "c2": "y", "c3": "x"}, seed=3)["arms"]
    arm = arms["P-TAB|shift|2.0|pooled"]
    selected = arm["secondary"]["fusion_minus_leave_one_cluster_out_member"]
    assert selected["by_cluster"] == pytest.approx({"c1": 0.4, "c2": -0.2, "c3": 0.3})
    analyses = [b["analysis"] for b in arm["secondary"].values()]
    analyses += [b["analysis"] for b in arm["co_primary"].values()]
    analyses += [b["analysis"] for b in arm["family_fusions_minus_members_mean"].values()]
    assert [a["seed"] for a in analyses] == [3] * len(analyses)


def test_an_arm_with_fewer_than_three_clusters_has_no_inference_and_an_empty_holm_family():
    out = fa.report(_scenario_parts()[:2], {"c1": "x", "c2": "y"}, seed=3)
    arm = out["arms"]["P-TAB|shift|2.0|pooled"]
    assert arm["co_primary"]["fusion_minus_rule"]["analysis"] is None
    assert out["holm_family_size"] == 0


def test_the_report_is_written_sorted_and_indented_into_new_directories(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=3)
    out = tmp_path / "nested" / "deeper" / "report.json"
    _run_main(tmp_path, mapping, out)
    text = out.read_text()
    assert text == json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"


def test_the_default_seed_is_the_study_seed_and_the_fusion_step_is_timed(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=3)
    out = tmp_path / "report.json"
    _run_main(tmp_path, mapping, out)
    arm = json.loads(out.read_text())["arms"]["P-TAB|shift|2.0|pooled"]
    assert arm["co_primary"]["fusion_minus_rule"]["analysis"]["seed"] == 207645263
    assert arm["fusion_step_median_seconds"] > 0


@pytest.mark.parametrize("missing", ["--runs", "--mapping", "--registration", "--output"])
def test_each_required_argument_is_required(tmp_path, missing):
    arguments = {
        "--runs": str(tmp_path),
        "--mapping": str(tmp_path / "m.json"),
        "--registration": str(REGISTRATION),
        "--output": str(tmp_path / "o.json"),
    }
    argv = [x for k, v in arguments.items() if k != missing for x in (k, v)]
    with pytest.raises(SystemExit) as error:
        fa.main(argv)
    assert error.value.code == 2


def test_the_command_line_help_describes_the_study(capsys):
    with pytest.raises(SystemExit):
        fa.main(["--help"])
    assert "Exploratory common-budget rank fusion over stored" in capsys.readouterr().out


def test_stored_alert_mismatches_are_counted_in_the_refusal(tmp_path):
    mapping = _synthetic_study(tmp_path / "runs", budget=5)
    with pytest.raises(SystemExit, match="^36 stored alert sets differ from the registered rule$"):
        _run_main(tmp_path, mapping, tmp_path / "r.json")
