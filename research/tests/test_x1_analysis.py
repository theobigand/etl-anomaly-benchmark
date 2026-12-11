"""X1 statistics on small hand-computable cases, and the committed inputs it relies on."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
import x1_analysis as x1

ROOT = Path(__file__).resolve().parents[2]
GOLDEN_SELECTOR_CI = (-0.23, -0.09)  # curator scheme, characterization at the same seed
GOLDEN_SELECTOR_BLOCK_CI = (-0.3, -0.02)
GOLDEN_SPEARMAN_CI = (-0.01757956312587863, 0.8507619788873266)  # seed 20261211, characterization


def test_holm_matches_the_textbook_example_and_is_monotone():
    adjusted = x1.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})


def test_effective_numbers():
    assert x1.inverse_simpson(["a", "a", "b", "b"]) == pytest.approx(2.0)
    assert x1.inverse_simpson(["a", "a", "a", "b"]) == pytest.approx(1 / (0.5625 + 0.0625))
    assert x1.kish_effective_n([1, 1, 1, 1]) == pytest.approx(4.0)
    assert x1.kish_effective_n([2, 1, 1]) == pytest.approx(16 / 6)


def test_spearman_is_exact_on_monotone_data_and_refuses_constants():
    res = x1.spearman_bootstrap([1, 2, 3, 4, 5, 6], [10, 20, 30, 40, 50, 60])
    assert res["rho"] == pytest.approx(1.0) and res["n"] == 6
    assert x1.spearman_bootstrap([1, 1, 1], [1, 2, 3])["rho"] is None


def test_influence_flags_a_sign_that_depends_on_one_curator():
    contrasts = {"a": 0.5, "b": 0.5, "c": -0.4, "d": -0.4, "e": 0.3}
    curator = {"a": "X", "b": "X", "c": "Y", "d": "Y", "e": "Z"}
    res = x1.influence(contrasts, curator)
    assert res["mean"] == pytest.approx(0.1)
    assert res["largest_curator_share"] == pytest.approx(0.4)
    assert res["sign_survives_every_removal"] is False


def test_committed_inputs_load_and_overlap_is_refused():
    arms = x1.load_arms(ROOT)
    assert any(name.startswith("E1+E3|P-TAB") for name in arms)
    assert all(len(v) > 0 for v in arms.values())


def test_the_analysis_describes_small_arms_and_models_only_arms_with_enough_clusters():
    report = x1.analyse(ROOT, x1.curators_of(ROOT))
    assert report["evidence_class"] == "exploratory_post_hoc_not_confirmatory"
    for entry in report["arms"].values():
        assert (entry["status"] == "modelled") == (entry["n_clusters"] >= x1.MIN_CLUSTERS)
        if entry["status"] != "modelled":
            assert "moderators" not in entry


def test_influence_values_are_exact():
    contrasts = {"a": 0.5, "b": 0.5, "c": -0.4, "d": -0.4, "e": 0.3}
    curator = {"a": "X", "b": "X", "c": "Y", "d": "Y", "e": "Z"}
    res = x1.influence(contrasts, curator)
    assert res["leave_one_cluster_out_range"] == pytest.approx([0.0, 0.225], abs=1e-12)
    assert res["leave_one_curator_out_range"] == pytest.approx([-1 / 6, 13 / 30])
    assert x1.influence({"a": 0.2, "b": 0.4}, {"a": "X", "b": "Y"})["sign_survives_every_removal"]


def test_spearman_bootstrap_is_reproducible_and_pinned():
    res = x1.spearman_bootstrap([1, 2, 3, 4, 5, 6, 7, 8], [2, 1, 4, 3, 6, 5, 8, 7])
    assert res["rho"] == pytest.approx(0.9047619047619048)
    assert res["p"] == pytest.approx(0.00200827550542947)
    assert res["ci95"] == pytest.approx([0.5949367088607596, 1.0])


def test_holm_and_effective_numbers_on_ties_and_three_labels():
    adjusted = x1.holm({"a": 0.5, "b": 0.001, "c": 0.2, "d": 0.2})
    assert adjusted == pytest.approx({"b": 0.004, "c": 0.6, "d": 0.6, "a": 0.6})
    assert x1.inverse_simpson(["a", "a", "b", "c"]) == pytest.approx(8 / 3)
    assert x1.kish_effective_n([3, 1]) == pytest.approx(1.6)
    assert x1.inverse_simpson([]) == 0.0 and x1.kish_effective_n([]) == 0.0


def test_frame_descriptors_are_exact_on_a_small_table():
    import pandas as pd

    frame = pd.DataFrame(
        {
            "a": [1.0, 2.0, None, 4.0],
            "b": ["x", "x", "y", "y"],
            "c": ["p", "q", "r", "s"],
            "d": [True, False, True, False],
        }
    )
    frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    out = x1.frame_descriptors(frame)
    assert out["columns"] == 4.0
    assert out["share_numeric"] == pytest.approx(0.25)
    assert out["share_categorical"] == pytest.approx(0.5)
    assert out["share_text"] == pytest.approx(0.25)
    assert out["missing_share"] == pytest.approx(1 / 20)
    assert out["duplicate_share"] == pytest.approx(1 / 5)
    assert out["log10_card_max"] == pytest.approx(math.log10(5))
    assert out["log10_card_median"] == pytest.approx((math.log10(3) + math.log10(4)) / 2)
    assert out["has_time"] == 0.0 and out["rows_read"] == 5.0


def test_frame_descriptors_detect_a_time_column():
    import pandas as pd

    frame = pd.DataFrame({"timestamp": pd.date_range("2020-01-01", periods=5), "v": range(5)})
    assert x1.frame_descriptors(frame)["has_time"] == 1.0


def test_cluster_descriptors_take_the_median_over_groups_and_skip_failures():
    groups = {
        "g1": {"columns": 4.0},
        "g2": {"columns": 10.0},
        "g3": {"columns": 6.0},
        "bad": {"failure": "view missing"},
    }
    out = x1.cluster_descriptors(groups, {"g1": "c", "g2": "c", "g3": "d", "bad": "e"})
    assert out == {"c": {"columns": 7.0}, "d": {"columns": 6.0}}


def test_level_difference_reports_medians_of_levels_with_enough_clusters_only():
    contrasts = {f"a{i}": 0.1 * i for i in range(6)} | {f"b{i}": 1.0 + i for i in range(5)}
    contrasts["lone"] = 99.0
    level = {
        k: ("A" if k.startswith("a") else "B" if k.startswith("b") else "C") for k in contrasts
    }
    res = x1.level_difference(contrasts, level)
    assert res["levels"] == {
        "A": {"n": 6, "median": pytest.approx(0.25)},
        "B": {"n": 5, "median": 3.0},
    }
    assert res["difference"] == pytest.approx(2.75)
    assert 0.0 < res["p"] <= 0.05
    assert x1.level_difference({"a": 1.0}, {"a": "A"})["difference"] is None


def test_level_difference_is_not_significant_for_interleaved_levels():
    contrasts = {f"k{i}": float(i) for i in range(12)}
    level = {f"k{i}": ("A" if i % 2 else "B") for i in range(12)}
    res = x1.level_difference(contrasts, level)
    assert res["difference"] == pytest.approx(1.0) and res["p"] > 0.5


def _selector_inputs(n=40, informative=True):
    keys = [f"c{i}" for i in range(n)]
    features = {k: {"x": float(i), "noise": float((i * 7) % 11)} for i, k in enumerate(keys)}
    contrasts = {
        k: (0.4 if (i >= n // 2) == informative or (i % 2) else -0.4) for i, k in enumerate(keys)
    }
    if informative:
        contrasts = {k: (0.4 if i >= n // 2 else -0.4) for i, k in enumerate(keys)}
    return contrasts, features, {k: f"u{i // 4}" for i, k in enumerate(keys)}


def test_selector_cv_beats_both_constants_when_a_descriptor_separates_families():
    contrasts, features, curator = _selector_inputs()
    res = x1.selector_cv(contrasts, features, curator)
    loco = res["leave_one_cluster_out"]
    assert loco["n"] == 40
    assert loco["mean_regret"]["always_rules"] == pytest.approx(0.2)
    assert loco["mean_regret"]["always_ml"] == pytest.approx(0.2)
    assert loco["mean_regret"]["tree"] < 0.05
    assert loco["mean_regret"]["logistic"] < 0.1
    diff = loco["regret_difference_vs"]["always_rules"]["tree"]
    assert diff["mean"] < 0 and diff["ci95"][1] < 0


def test_selector_cv_leave_one_curator_out_holds_out_whole_curators():
    contrasts, features, curator = _selector_inputs()
    res = x1.selector_cv(contrasts, features, curator)
    assert res["leave_one_curator_out"]["n"] == 40
    assert res["descriptors"] == ["noise", "x"]
    assert res["seed"] == x1.SEED


def test_selector_cv_needs_enough_clusters_and_complete_descriptors():
    contrasts, features, curator = _selector_inputs(n=12)
    assert x1.selector_cv(contrasts, features, curator)["evaluated"] is False
    contrasts, features, curator = _selector_inputs()
    del features["c3"]["noise"]
    res = x1.selector_cv(contrasts, features, curator)
    assert res["evaluated"] is True and res["descriptors"] == ["x"] and res["n_clusters"] == 40


def test_kish_over_participations_differs_from_kish_over_clusters():
    weights = {"a": 4, "b": 1, "c": 1}
    assert x1.kish_effective_n(list(weights.values())) == pytest.approx(36 / 18)


def synthetic_root(tmp_path: Path, n: int = 32) -> Path:
    """A minimal evidence tree: n P-TAB clusters in the E1+E3 arm, descriptors for all of them."""
    import json

    ev = tmp_path / x1.EVIDENCE
    (tmp_path / x1.STUDIES).mkdir(parents=True)
    names = [f"g{i}" for i in range(n)]
    arm = "P-TAB|registered|0.0|pooled"
    diffs = {k: 0.1 + 0.01 * i for i, k in enumerate(names)}
    inputs = {
        "version": x1.INPUTS_VERSION,
        "groups": {
            k: {
                "category": "C1" if i % 2 else "C2a",
                "cluster": k,
                "curator": "A" if i < 16 else "B",
                "studies": ["E1" if i < 20 else "E3"],
            }
            for i, k in enumerate(names)
        },
        "studies": {
            "E1": {
                "arms": {
                    arm: {
                        "differences": {k: diffs[k] for k in names[:20]},
                        "participations": {k: 2 for k in names[:20]},
                    }
                },
                "attempts": {"attempted": 20},
                "attempted_clusters": {arm: names[:20]},
            },
            "E1b": {"arms": {}, "attempts": {}, "attempted_clusters": {}},
            "E3": {
                "arms": {
                    arm: {
                        "differences": {k: diffs[k] for k in names[20:]},
                        "participations": {k: 1 for k in names[20:]},
                    }
                },
                "attempts": {"attempted": 12},
                "attempted_clusters": {arm: names[20:]},
            },
            "E4": {
                "arms": {arm: {"differences": {"x": 1.0}, "participations": {"x": 1}}},
                "attempts": {},
                "attempted_clusters": {arm: ["x"]},
            },
        },
    }
    (ev / "coverage").mkdir(parents=True)
    (ev / "coverage/group_coverage_matrix_2026-12-06.json").write_text(
        json.dumps({"rows": [{"group": "z", "cluster": "z", "disposition": "reserved_holdout"}]})
    )
    (tmp_path / x1.INPUTS).write_text(json.dumps(inputs))
    groups = {}
    for i, k in enumerate(names):
        groups[k] = {
            name: float((i * (j + 3)) % 17) for j, name in enumerate(x1.NUMERIC_DESCRIPTORS)
        }
        groups[k]["log10_units"] = 2.0 + i / 10
        groups[k]["_view"] = k
    (tmp_path / x1.DESCRIPTORS).write_text(json.dumps({"version": "v", "groups": groups}))
    (ev / "dataset_registry_v2").mkdir(parents=True)
    (tmp_path / x1.SOURCE_ATTRIBUTES).write_text(
        json.dumps({k: {"domain": "d1" if i < 12 else "d2"} for i, k in enumerate(names)})
    )
    (ev / "exploratory-e2-structural-2026-12-04/analysis").mkdir(parents=True)
    (tmp_path / x1.E2_REPORT).write_text(
        json.dumps(
            {"arms": {"P-REL|registered|0.0|pooled": {"differences": {"r1": 0.5, "r2": 0.7}}}}
        )
    )
    return tmp_path


def test_curators_come_from_the_mapping_files(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    mapping_dir = root / x1.EVIDENCE / "exploratory-e3-new-clusters-2026-12-05"
    mapping_dir.mkdir(parents=True)
    (mapping_dir / "group_cluster_mapping.json").write_text(
        json.dumps({"clusters": {"g0": "c0"}, "curators": {"g0": "A", "g20": "B"}})
    )
    assert x1.curators_of(root) == {"g0": "A", "g20": "B"}
    assert x1.cluster_mapping(root) == {
        "clusters": {"g0": "c0"},
        "curators": {"g0": "A", "g20": "B"},
    }


def test_load_arms_combines_e1_and_e3_and_keeps_e4_and_e2_separate(tmp_path):
    root = synthetic_root(tmp_path)
    arms = x1.load_arms(root)
    assert len(arms["E1+E3|P-TAB|registered|0.0|pooled"]) == 32
    assert arms["E4|P-TAB|registered|0.0|pooled"] == {"x": 1.0}
    assert set(arms["E2|P-REL|registered|0.0|pooled"]) == {"r1", "r2"}
    weights = x1.arm_weights(root)
    assert weights["E1+E3|P-TAB|registered|0.0|pooled"]["g0"] == 2
    assert weights["E1+E3|P-TAB|registered|0.0|pooled"]["g25"] == 1


def test_overlapping_clusters_between_registered_studies_are_refused(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    body = json.loads((root / x1.INPUTS).read_text())
    arm = "P-TAB|registered|0.0|pooled"
    body["studies"]["E3"]["arms"][arm]["differences"]["g0"] = 0.0
    (root / x1.INPUTS).write_text(json.dumps(body))
    with pytest.raises(ValueError, match="overlap"):
        x1.load_arms(root)


def test_analyse_and_main_on_a_synthetic_tree(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    report = x1.analyse(root, {})
    assert report["seed"] == x1.SEED and report["min_clusters"] == 30
    big = report["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]
    assert big["status"] == "modelled" and big["n_clusters"] == 32
    assert big["mean"] == pytest.approx(0.1 + 0.01 * 15.5)
    assert big["diversity"]["effective_curators"] == pytest.approx(2.0)
    assert big["diversity"]["effective_domains"] == pytest.approx(
        1 / ((12 / 32) ** 2 + (20 / 32) ** 2)
    )
    assert big["diversity"]["kish_clusters"] == pytest.approx(32.0)
    assert big["diversity"]["kish_participations"] == pytest.approx(52**2 / (20 * 4 + 12))
    assert big["descriptor_coverage"] == 32
    assert set(big["moderators"]) == set(x1.NUMERIC_DESCRIPTORS)
    assert big["moderators"]["log10_units"]["rho"] == pytest.approx(1.0)
    assert big["moderators"]["log10_units"]["holm_p"] >= big["moderators"]["log10_units"]["p"]
    assert set(big["levels"]) == set(x1.CATEGORICAL_DESCRIPTORS)
    assert big["levels"]["domain"]["levels"]["d1"]["n"] == 12
    assert big["selector"]["evaluated"] is True
    assert (
        big["missingness"]["absent"] == [] and "not estimable" in big["missingness"]["association"]
    )
    assert big["influence_domain"]["largest_curator_share"] == pytest.approx(20 / 32)
    assert report["arms"]["E2|P-REL|registered|0.0|pooled"]["status"].startswith(
        "described only: 2"
    )
    assert report["arms"]["E4|P-TAB|registered|0.0|pooled"]["n_clusters"] == 1
    assert "missingness" not in report["arms"]["E4|P-TAB|registered|0.0|pooled"]
    out = Path(x1.STUDIES) / "x1_test.json"
    assert x1.main(["--root", str(root), "analyse", "--output", str(out)]) == 0
    assert json.loads((root / out).read_text())["arms"].keys() == report["arms"].keys()


def test_missingness_estimates_an_association_only_with_enough_absent_clusters():
    features = {f"k{i}": {"columns": float(i)} for i in range(20)}
    few = x1.missingness({f"k{i}" for i in range(18)}, set(features), features)
    assert few["absent"] == ["k18", "k19"] and "not estimable" in few["association"]
    many = x1.missingness({f"k{i}" for i in range(12)}, set(features), features)
    assert many["in_arm"] == 12 and many["association"]["columns"]["rho"] > 0.5


def test_committed_inputs_cover_every_registered_study_and_agree_with_the_reports():
    import json

    inputs = json.loads((ROOT / x1.INPUTS).read_text())
    assert set(inputs["studies"]) == {"E1", "E1b", "E3", "E4"}
    x1.check_exports(ROOT, inputs)
    arms = x1.load_arms(ROOT)
    assert len(arms["E4|P-TAB|registered|0.0|pooled"]) == 45
    descriptors = json.loads((ROOT / x1.DESCRIPTORS).read_text())["groups"]
    assert set(descriptors) == set(inputs["groups"])
    assert not [g for g, d in descriptors.items() if "failure" in d]


def test_check_exports_refuses_a_contrast_that_differs_from_the_committed_report():
    import copy
    import json

    inputs = json.loads((ROOT / x1.INPUTS).read_text())
    bad = copy.deepcopy(inputs)
    arm = bad["studies"]["E3"]["arms"]["P-TAB|registered|0.0|pooled"]["differences"]
    arm[sorted(arm)[0]] += 0.01
    with pytest.raises(ValueError, match="differ"):
        x1.check_exports(ROOT, bad)
    bad = copy.deepcopy(inputs)
    arm = bad["studies"]["E4"]["arms"]["P-TAB|registered|0.0|pooled"]["differences"]
    arm[sorted(arm)[0]] += 0.01
    with pytest.raises(ValueError, match="E4 mean"):
        x1.check_exports(ROOT, bad)


# ---- review gaps: reserve guard, REML intercept, attempt-based missingness, block intervals ----


def test_random_intercept_matches_the_anova_estimator_on_balanced_groups():
    # three curators, four clusters each: group means 0, 1, 2 around which the spread is +-0.5
    contrasts, curator = {}, {}
    for j, centre in enumerate((0.0, 1.0, 2.0)):
        for i, d in enumerate((-0.5, -0.5, 0.5, 0.5)):
            contrasts[f"c{j}{i}"] = centre + d
            curator[f"c{j}{i}"] = f"u{j}"
    res = x1.random_intercept(contrasts, curator)
    msw = 3 * 1.0 / 9  # within sum of squares 4 * 0.25 per group, 9 degrees of freedom
    msb = 4 * 1.0  # n times the sample variance of the group means (0, 1, 2)
    assert res["sigma2"] == pytest.approx(msw)
    assert res["tau2"] == pytest.approx((msb - msw) / 4, rel=1e-4)
    assert res["mean"] == pytest.approx(1.0)
    assert res["se"] == pytest.approx(math.sqrt((res["tau2"] + res["sigma2"] / 4) / 3), rel=1e-4)
    assert res["icc"] == pytest.approx(res["tau2"] / (res["tau2"] + res["sigma2"]))
    assert res["boundary"] is False and res["n_groups"] == 3
    assert res["ci95"][0] < 1.0 < res["ci95"][1]


def test_random_intercept_reports_a_boundary_when_curators_do_not_differ():
    contrasts = {f"c{i}": (0.2 if i % 2 else -0.2) for i in range(12)}
    curator = {f"c{i}": f"u{i % 3}" for i in range(12)}
    res = x1.random_intercept(contrasts, curator)
    assert res["tau2"] == 0.0 and res["boundary"] is True and res["icc"] == 0.0
    assert res["mean"] == pytest.approx(0.0, abs=1e-12)
    assert res["sigma2"] == pytest.approx(12 * 0.04 / 11)


def test_random_intercept_needs_two_groups_and_two_more_observations_than_groups():
    assert x1.random_intercept({"a": 1.0, "b": 2.0}, {"a": "u", "b": "u"})["status"].startswith(
        "not estimated"
    )
    assert x1.random_intercept({"a": 1.0, "b": 2.0}, {"a": "u", "b": "v"})["status"].startswith(
        "not estimated"
    )


def test_unbalanced_random_intercept_gives_the_ml_style_shrinkage():
    contrasts = {"a1": 1.0, "a2": 1.2, "a3": 0.8, "a4": 1.0, "b1": 3.0, "c1": 0.0, "c2": 0.2}
    curator = {k: k[0] for k in contrasts}
    res = x1.random_intercept(contrasts, curator)
    assert res["status"] == "estimated" and res["tau2"] > 0
    pooled = sum(contrasts.values()) / 7
    assert min(contrasts.values()) < res["mean"] < max(contrasts.values())
    assert res["mean"] != pytest.approx(pooled, abs=1e-6)


def _store(tmp_path):
    import json

    ev = tmp_path / x1.EVIDENCE / "coverage"
    ev.mkdir(parents=True)
    rows = [
        {"group": "g1", "cluster": "c1", "disposition": "exploratory_evaluation_e1"},
        {"group": "g2", "cluster": "c2", "disposition": "reserved_holdout"},
        {"group": "g3", "cluster": "c3", "disposition": "reserved_outcome_exposed"},
        {"group": "g4", "cluster": "c2", "disposition": "exploratory_evaluation_e3"},
    ]
    (ev / "group_coverage_matrix_2026-12-06.json").write_text(json.dumps({"rows": rows}))
    return tmp_path


def test_reserved_clusters_include_every_cluster_that_holds_a_reserved_group(tmp_path):
    root = _store(tmp_path)
    assert x1.reserved_clusters(root) == {"c2", "c3"}


def test_the_reserve_guard_refuses_a_reserved_cluster_and_passes_a_clean_input(tmp_path):
    root = _store(tmp_path)
    x1.refuse_reserved(root, {"c1": 0.1})
    with pytest.raises(ValueError, match="reserved.*c2"):
        x1.refuse_reserved(root, {"c1": 0.1, "c2": 0.2})


def test_committed_inputs_contain_no_reserved_cluster():
    import json

    inputs = json.loads((ROOT / x1.INPUTS).read_text())
    reserved = x1.reserved_clusters(ROOT)
    assert len(reserved) == 31
    clusters = {e["cluster"] for e in inputs["groups"].values()}
    for study in inputs["studies"].values():
        for arm in study["arms"].values():
            clusters |= set(arm["differences"])
    assert not clusters & reserved


def test_attempted_clusters_are_recorded_per_arm_from_the_attempt_logs():
    import json

    inputs = json.loads((ROOT / x1.INPUTS).read_text())
    for label in ("E1", "E3", "E4"):
        attempted = inputs["studies"][label]["attempted_clusters"]
        arm = "P-TAB|registered|0.0|pooled"
        done = set(inputs["studies"][label]["arms"][arm]["differences"])
        assert done <= set(attempted[arm])
    assert inputs["store"]["manifest_sha256"] and inputs["store"]["runs"]["E4"] > 3000


def test_missingness_uses_attempted_clusters_as_the_population():
    features = {f"k{i}": {"columns": float(i)} for i in range(20)}
    out = x1.missingness({f"k{i}" for i in range(18)}, {f"k{i}" for i in range(20)}, features)
    assert out["population"] == 20 and out["in_arm"] == 18 and out["absent"] == ["k18", "k19"]


def test_unit_block_interval_resamples_curators_not_clusters():
    contrasts, features, curator = _selector_inputs()
    res = x1.selector_cv(contrasts, features, curator)
    loco = res["leave_one_cluster_out"]["regret_difference_vs"]["always_rules"]["tree"]
    loc = res["leave_one_curator_out"]["regret_difference_vs"]["always_rules"]["tree"]
    assert loco["ci95_unit_block"] == pytest.approx(loco["ci95"])
    assert loc["ci95_unit_block"][0] <= loc["mean"] <= loc["ci95_unit_block"][1]


def test_plan_literal_holm_covers_numeric_and_categorical_descriptors_together(tmp_path):
    root = synthetic_root(tmp_path)
    big = x1.analyse(root, {})["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]
    literal = {
        f: v["holm_p"] for f, v in {**big["moderators"], **big["levels"]}.items() if "holm_p" in v
    }
    assert len(literal) >= 10
    for entry in (*big["moderators"].values(), *big["levels"].values()):
        if "holm_p" in entry:
            assert entry["holm_p"] >= entry["holm_p_within_kind"] - 1e-12


# ---- export from a durable store and descriptor extraction (synthetic store) -------------------


def _write_run(directory, digest, group, detector, recall, *, protocol="P-TAB", operator="scale"):
    import json

    run = directory / digest
    run.mkdir(parents=True)
    config = {
        "protocol": protocol,
        "detector": detector,
        "groups": [group],
        "category": "C1",
        "seed": 1,
        "operator": operator,
        "severity": 3.0,
        "preprocessing": "pooled",
        "mode": "real",
    }
    (run / "config.json").write_text(json.dumps(config))
    (run / "result.json").write_text(
        json.dumps(
            {
                "status": "completed",
                "config": config,
                "recall_at_k": recall,
                "k": 5,
                "positives": 5,
                "units_scored": 100,
            }
        )
    )
    (run / "ground_truth.json").write_text(json.dumps({"alerts": [1], "truth": [1]}))
    return config


def _synthetic_store(tmp_path):
    import json

    store = tmp_path / "store"
    mapping = {
        "clusters": {"ga": "ca", "gb": "cb", "gc": "cc"},
        "curators": {"ca": "uci", "cb": "uci", "cc": "zenodo"},
    }
    root = tmp_path / "repo"
    for label, (store_dir, evidence_dir) in x1.STUDY_DIRS.items():
        (store / store_dir).mkdir(parents=True)
        (store / store_dir / "attempts.jsonl").write_text("")
        folder = root / x1.EVIDENCE / evidence_dir
        folder.mkdir(parents=True, exist_ok=True)
        if label != "E1b":
            (folder / "group_cluster_mapping.json").write_text(json.dumps(mapping))
    (store / "MANIFEST.sha256").write_text("abc  file\n")
    n = 0
    e1 = store / x1.STUDY_DIRS["E1"][0]
    for group, rule, ml in (("ga", 0.9, 0.5), ("gb", 0.4, 0.5)):
        for detector, recall in (("zscore", rule), ("iforest", ml)):
            n += 1
            _write_run(e1, f"{n:016x}", group, detector, recall)
    e4 = store / x1.STUDY_DIRS["E4"][0]
    for detector, recall in (("zscore", 0.8), ("iforest", 0.6)):
        n += 1
        _write_run(e4, f"{n:016x}", "gc", detector, recall)
    attempt = {
        "digest": "dead",
        "status": "failed",
        "stderr": "refused: below_floor",
        "config": {
            "protocol": "P-TAB",
            "groups": ["gb"],
            "operator": "shift",
            "severity": 2.0,
            "preprocessing": "pooled",
        },
    }
    (e1 / "attempts.jsonl").write_text(json.dumps(attempt) + "\n")
    cov = root / x1.EVIDENCE / "coverage"
    cov.mkdir(parents=True)
    (cov / "group_coverage_matrix_2026-12-06.json").write_text(
        json.dumps({"rows": [{"group": "gz", "cluster": "cz", "disposition": "reserved_holdout"}]})
    )
    return root, store


def test_export_inputs_computes_contrasts_weights_attempts_and_provenance(tmp_path, monkeypatch):
    import hashlib
    import json

    root, store = _synthetic_store(tmp_path)
    monkeypatch.setattr(x1, "check_exports", lambda *_: None)
    body = x1.export_inputs(root, store)
    assert body["version"] == x1.INPUTS_VERSION
    assert body["store"]["manifest_sha256"] == hashlib.sha256(b"abc  file\n").hexdigest()
    assert body["store"]["runs"] == {"E1": 4, "E1b": 0, "E3": 0, "E4": 2}
    assert set(body["store"]["result_sha256"]) == {"E1", "E1b", "E3", "E4"}
    arm = "P-TAB|scale|3.0|pooled"
    e1 = body["studies"]["E1"]["arms"][arm]
    assert e1["differences"] == pytest.approx({"ca": 0.4, "cb": -0.1})
    assert e1["participations"] == {"ca": 1, "cb": 1}
    assert body["studies"]["E4"]["arms"][arm]["differences"] == pytest.approx({"cc": 0.2})
    assert body["groups"]["ga"] == {
        "category": "C1",
        "cluster": "ca",
        "curator": "uci",
        "studies": ["E1"],
    }
    assert body["groups"]["gc"]["studies"] == ["E4"] and body["groups"]["gc"]["curator"] == "zenodo"
    shift = "P-TAB|shift|2.0|pooled"
    assert body["studies"]["E1"]["attempted_clusters"] == {shift: ["cb"]}
    assert body["studies"]["E1"]["attempts"]["by_protocol"] == {"P-TAB": {"refused_below_floor": 1}}
    assert json.dumps(body)


def test_export_inputs_refuses_a_reserved_cluster(tmp_path, monkeypatch):
    import json

    root, store = _synthetic_store(tmp_path)
    monkeypatch.setattr(x1, "check_exports", lambda *_: None)
    cov = root / x1.EVIDENCE / "coverage/group_coverage_matrix_2026-12-06.json"
    cov.write_text(
        json.dumps({"rows": [{"group": "gb", "cluster": "cb", "disposition": "reserved_holdout"}]})
    )
    with pytest.raises(ValueError, match="reserved clusters in an X1 input: cb"):
        x1.export_inputs(root, store)


def test_main_export_writes_the_inputs_file(tmp_path, monkeypatch, capsys):
    import json

    root, store = _synthetic_store(tmp_path)
    monkeypatch.setattr(x1, "check_exports", lambda *_: None)
    (root / x1.STUDIES).mkdir(parents=True)
    assert x1.main(["--root", str(root), "export", "--store", str(store)]) == 0
    assert capsys.readouterr().out.strip() == f"3 P-TAB groups -> {x1.INPUTS}"
    written = json.loads((root / x1.INPUTS).read_text())
    assert set(written["groups"]) == {"ga", "gb", "gc"}
    assert (root / x1.INPUTS).read_text().endswith("}\n")


def _descriptor_root(tmp_path):
    import json

    root, _ = _synthetic_store(tmp_path)
    registry = root / x1.EVIDENCE / "dataset_registry_v2"
    registry.mkdir(parents=True)
    (registry / "readiness_facts.json").write_text(
        json.dumps({"facts": {"fa": {"units": 1000}, "fb": {"units": 0}}})
    )
    (registry / "experimental_views.json").write_text(
        json.dumps({"va": {"files": {"a.csv": {"sha256": "ff"}}}})
    )
    return root


def test_extract_descriptors_uses_registry_units_records_digests_and_failures(
    tmp_path, monkeypatch
):
    import pandas as pd
    import unit_executor as ue

    root = _descriptor_root(tmp_path)
    frame = pd.DataFrame({"v": [1.0, 2.0, 3.0, 4.0], "w": ["a", "a", "b", "b"]})

    def fake(protocol, group, category, evidence, views):
        assert protocol == "P-TAB" and category == "C1" and views == Path("views")
        assert evidence == root / x1.EVIDENCE / "dataset_registry_v2"
        if group == "gb":
            raise RuntimeError("view is not built locally " + "x" * 300)
        return frame, {"fact": "fa" if group == "ga" else "fb", "view": "va", "files": ["a.csv"]}

    monkeypatch.setattr(ue, "load_real", fake)
    groups = {
        g: {"category": "C1", "cluster": c} for g, c in (("ga", "ca"), ("gb", "cb"), ("gc", "cc"))
    }
    body = x1.extract_descriptors(root, Path("views"), groups)
    assert body["version"] == x1.DESCRIPTORS_VERSION
    assert set(body["environment"]) == {"pandas", "numpy"}
    ga = body["groups"]["ga"]
    assert ga["log10_units"] == pytest.approx(3.0) and ga["columns"] == 2.0
    assert ga["_view"] == "va" and ga["_sha256"] == {"a.csv": "ff"}
    assert body["groups"]["gb"]["failure"].startswith("RuntimeError: view is not built")
    assert len(body["groups"]["gb"]["failure"]) == 200
    assert body["groups"]["gc"] == {"failure": "registry units missing"}


def test_extract_descriptors_refuses_a_reserved_cluster(tmp_path):
    root = _descriptor_root(tmp_path)
    with pytest.raises(ValueError, match="reserved clusters"):
        x1.extract_descriptors(root, Path("views"), {"gz": {"category": "C1", "cluster": "cz"}})


def test_main_descriptors_writes_the_file_and_reports_failures(tmp_path, monkeypatch, capsys):
    import json

    import pandas as pd
    import unit_executor as ue

    root = _descriptor_root(tmp_path)
    (root / x1.STUDIES).mkdir(parents=True)
    (root / x1.INPUTS).write_text(
        json.dumps({"groups": {"ga": {"category": "C1", "cluster": "ca"}}})
    )
    frame = pd.DataFrame({"v": [1.0, 2.0]})
    monkeypatch.setattr(
        ue,
        "load_real",
        lambda *a: (frame, {"fact": "fa", "view": "va", "files": ["a.csv"]}),
    )
    assert x1.main(["--root", str(root), "descriptors", "--views", "v"]) == 0
    assert capsys.readouterr().out.strip() == f"1 groups, 0 failed -> {x1.DESCRIPTORS}"
    assert "ga" in json.loads((root / x1.DESCRIPTORS).read_text())["groups"]


# --- survivors of the focused mutation run, reviewed one function at a time ---


def test_holm_caps_the_adjusted_values_at_one_and_keeps_them_monotone():
    assert x1.holm({"a": 0.6, "b": 0.7, "c": 0.9}) == {"a": 1.0, "b": 1.0, "c": 1.0}
    out = x1.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert out == {"a": pytest.approx(0.03), "c": pytest.approx(0.06), "b": pytest.approx(0.06)}


def test_frame_descriptors_count_every_column_of_each_kind():
    import pandas as pd

    frame = pd.DataFrame(
        {
            "n1": [1, 2, 3, 4],
            "n2": [1.0, 2.0, 3.0, 4.0],
            "c1": ["a", "a", "b", "b"],
            "c2": ["a", "a", None, "b"],
            "flag": [True, False, True, True],
            "t": ["w", "x", "y", "z"],
        }
    )
    out = x1.frame_descriptors(frame)
    assert out["share_numeric"] == pytest.approx(2 / 6)
    assert out["share_categorical"] == pytest.approx(3 / 6)
    assert out["share_text"] == pytest.approx(1 / 6)
    assert out["columns"] == 6.0 and out["rows_read"] == 4.0
    assert out["missing_share"] == pytest.approx(1 / 24)


def test_cluster_descriptors_skip_a_failed_group_wherever_it_comes():
    groups = {"bad": {"failure": "x"}, "g1": {"columns": 4.0}, "g2": {"columns": 8.0}}
    out = x1.cluster_descriptors(groups, {"bad": "c", "g1": "c", "g2": "c"})
    assert out == {"c": {"columns": 6.0}}


def test_level_difference_keeps_its_shape_when_no_level_is_large_enough():
    res = x1.level_difference({"a": 1.0, "b": 2.0}, {"a": "A", "b": "B"})
    assert res == {"levels": {}, "difference": None, "p": None}


def test_level_difference_range_of_three_levels_and_the_permutation_p_value():
    contrasts = {
        f"{name}{i}": value
        for name, value in (("a", 1.0), ("b", 2.0), ("c", 10.0))
        for i in range(5)
    }
    level = {k: k[0].upper() for k in contrasts}
    assert x1.level_difference(contrasts, level)["difference"] == pytest.approx(9.0)
    flat = {f"k{i}": 0.5 for i in range(12)}
    res = x1.level_difference(flat, {k: ("A" if i % 2 else "B") for i, k in enumerate(flat)})
    assert res["difference"] == 0.0 and res["p"] == 1.0


def test_spearman_bootstrap_needs_three_points_and_is_reproducible():
    assert x1.spearman_bootstrap([1.0, 2.0], [1.0, 2.0]) == {
        "n": 2,
        "rho": None,
        "p": None,
        "ci95": None,
    }
    three = x1.spearman_bootstrap([1.0, 2.0, 3.0], [1.0, 3.0, 2.0])
    assert three["n"] == 3 and three["rho"] == pytest.approx(0.5)
    assert set(three) == {"n", "rho", "p", "ci95"}
    x = [float(i % 5) for i in range(14)]
    y = [float((i * 3) % 7) for i in range(14)]
    first = x1.spearman_bootstrap(x, y)
    assert first == x1.spearman_bootstrap(x, y)
    assert first["ci95"] == [pytest.approx(v, abs=1e-9) for v in GOLDEN_SPEARMAN_CI]
    assert x1.spearman_bootstrap([1.0] * 5, [1.0, 2.0, 3.0, 4.0, 5.0])["rho"] is None


def test_influence_gives_a_cluster_without_a_curator_its_own_curator():
    out = x1.influence({"a": 1.0, "b": 2.0, "c": 3.0}, {"a": "X"})
    assert out["leave_one_curator_out_range"] == [1.5, 2.5]
    assert out["largest_curator_share"] == pytest.approx(1 / 3)
    assert out["sign_survives_every_removal"] is True


def test_influence_reports_that_no_sign_survives_a_zero_mean():
    out = x1.influence({"a": 1.0, "b": -1.0}, {"a": "X", "b": "Y"})
    assert out["mean"] == 0.0 and out["sign_survives_every_removal"] is False


def test_influence_with_a_single_curator_has_no_curator_removal_range():
    out = x1.influence({"a": 1.0, "b": 2.0, "c": 3.0}, {k: "X" for k in "abc"})
    assert out["leave_one_curator_out_range"] is None
    assert out["largest_curator_share"] == 1.0
    assert out["leave_one_cluster_out_range"] == [1.5, 2.5]


def test_random_intercept_without_between_variance_is_the_plain_mean_and_its_error():
    values = {f"k{i}": float(i % 3 + 1) for i in range(6)}
    out = x1.random_intercept(values, {k: ("A" if int(k[1:]) < 3 else "B") for k in values})
    assert out["status"] == "estimated" and out["n_groups"] == 2 and out["boundary"] is True
    assert out["mean"] == pytest.approx(2.0) and out["sigma2"] == pytest.approx(0.8)
    assert out["se"] == pytest.approx((0.8 / 6) ** 0.5)
    assert out["ci95"] == [
        pytest.approx(2.0 - 1.959964 * out["se"]),
        pytest.approx(2.0 + 1.959964 * out["se"]),
    ]
    assert out["tau2"] == 0.0 and out["icc"] == 0.0


def test_random_intercept_finds_the_between_curator_variance():
    values, group = {}, {}
    for j, centre in enumerate((-1.0, 0.0, 1.0, 2.0)):
        for i, offset in enumerate((-0.1, 0.0, 0.1)):
            values[f"g{j}{i}"] = centre + offset
            group[f"g{j}{i}"] = f"G{j}"
    out = x1.random_intercept(values, group)
    assert out["boundary"] is False
    # balanced one-way layout: sigma2 = MSW, tau2 = (MSB - MSW) / n, var(mean) = MSB / N
    msw, msb = 0.08 / 8, 3 * 5 / 3
    assert out["sigma2"] == pytest.approx(msw, rel=1e-4)
    assert out["tau2"] == pytest.approx((msb - msw) / 3, rel=1e-3)
    assert out["icc"] == pytest.approx(out["tau2"] / (out["tau2"] + out["sigma2"]))
    assert out["mean"] == pytest.approx(0.5) and out["se"] == pytest.approx(
        (msb / 12) ** 0.5, rel=1e-3
    )
    assert x1.random_intercept({"a": 1.0}, {"a": "X"})["status"].startswith("not estimated")


def test_random_intercept_in_a_default_group_per_cluster_needs_repeated_clusters():
    out = x1.random_intercept({"a": 1.0, "b": 2.0, "c": 3.0}, {})
    assert out["status"].startswith("not estimated: 3 clusters in 3")


def test_main_requires_a_step_and_the_inputs_of_that_step(tmp_path):
    for argv in ([], ["export"], ["descriptors"], ["bogus"]):
        with pytest.raises(SystemExit) as stop:
            x1.main(["--root", str(tmp_path), *argv])
        assert stop.value.code == 2


def test_missingness_needs_five_absent_and_five_present_clusters_exactly():
    features = {f"k{i}": {"columns": float(i)} for i in range(15)}
    population = set(features)
    five = x1.missingness({f"k{i}" for i in range(10)}, population, features)
    assert set(five["association"]) == {"columns"}
    assert five["association"]["columns"]["n"] == 15
    few_present = x1.missingness({f"k{i}" for i in range(4)}, population, features)
    assert few_present["association"].startswith("not estimable: 11 absent and 4 present")
    assert x1.missingness({f"k{i}" for i in range(11)}, population, features)[
        "association"
    ].startswith("not estimable: 4 absent and 11 present")


def _split_selector_inputs(n=40, rules=30):
    keys = [f"c{i}" for i in range(n)]
    features = {k: {"x": float(i)} for i, k in enumerate(keys)}
    contrasts = {k: (0.4 if i < rules else -0.1) for i, k in enumerate(keys)}
    return contrasts, features, {k: f"u{i // 4}" for i, k in enumerate(keys)}


def test_selector_cv_constant_policies_regret_and_majority_use_the_right_signs():
    contrasts, features, curator = _split_selector_inputs()
    loco = x1.selector_cv(contrasts, features, curator)["leave_one_cluster_out"]
    # rules lose 0.1 on 10 clusters, ML loses 0.4 on 30
    assert loco["mean_regret"]["always_rules"] == pytest.approx(10 * 0.1 / 40)
    assert loco["mean_regret"]["always_ml"] == pytest.approx(30 * 0.4 / 40)
    assert loco["mean_regret"]["train_majority"] == pytest.approx(10 * 0.1 / 40)
    assert loco["regret_difference_vs"]["always_ml"]["tree"]["mean"] < 0


def test_selector_cv_counts_a_zero_contrast_as_a_win_for_the_rules():
    contrasts, features, curator = _split_selector_inputs(rules=0)
    contrasts = {
        k: (0.0 if i < 30 else -0.2)
        for i, k in enumerate(sorted(contrasts, key=lambda s: int(s[1:])))
    }
    loco = x1.selector_cv(contrasts, features, curator)["leave_one_cluster_out"]
    assert loco["mean_regret"]["train_majority"] == pytest.approx(0.0, abs=0.06)
    assert loco["mean_regret"]["always_rules"] == pytest.approx(10 * 0.2 / 40)


def test_selector_cv_never_trains_on_the_held_out_unit(monkeypatch):
    from sklearn.tree import DecisionTreeClassifier

    sizes = []
    original = DecisionTreeClassifier.fit

    def spy(self, x, y, *args, **kwargs):
        sizes.append(len(x))
        return original(self, x, y, *args, **kwargs)

    monkeypatch.setattr(DecisionTreeClassifier, "fit", spy)
    contrasts, features, curator = _selector_inputs()
    x1.selector_cv(contrasts, features, curator)
    assert sizes.count(39) == 40 and sizes.count(36) == 10 and len(sizes) == 50


def test_selector_cv_without_a_curator_map_holds_out_single_clusters():
    contrasts, features, _ = _selector_inputs()
    res = x1.selector_cv(contrasts, features, {})
    assert (
        res["leave_one_curator_out"]["mean_regret"] == res["leave_one_cluster_out"]["mean_regret"]
    )


def test_selector_cv_intervals_are_reproducible_and_bracket_the_mean_difference():
    contrasts, features, curator = _selector_inputs()
    first = x1.selector_cv(contrasts, features, curator)
    assert first == x1.selector_cv(contrasts, features, curator)
    diff = first["leave_one_curator_out"]["regret_difference_vs"]["always_rules"]["tree"]
    assert diff["ci95"] == [pytest.approx(v, abs=1e-9) for v in GOLDEN_SELECTOR_CI]
    assert diff["ci95_unit_block"] == [pytest.approx(v, abs=1e-9) for v in GOLDEN_SELECTOR_BLOCK_CI]
    assert diff["ci95"][0] <= diff["mean"] <= diff["ci95"][1]


def _edit_json(path, change):
    import json

    body = json.loads(path.read_text())
    change(body)
    path.write_text(json.dumps(body))


def test_analyse_report_carries_provenance_sections_and_attempt_tables(tmp_path):
    root = synthetic_root(tmp_path)
    _edit_json(root / x1.DESCRIPTORS, lambda b: b["groups"].__setitem__("g3", {"failure": "x"}))
    report = x1.analyse(root, {})
    assert report["plan"] == (
        "verification/studies/exploratory_x1_descriptor_stability_plan_2026-12-11.md"
    )
    assert report["descriptor_version"] == x1.DESCRIPTORS_VERSION
    assert report["descriptor_failures"] == ["g3"]
    assert report["evidence_class"] == "exploratory_post_hoc_not_confirmatory"
    assert report["attempts"]["E1"] == {"attempted": 20}
    assert report["attempts"]["E3"] == {"attempted": 12}
    assert set(report["attempts"]) == {"E1", "E1b", "E3", "E4"}
    big = report["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]
    assert big["descriptor_coverage"] == 31
    assert big["influence"]["mean"] == pytest.approx(big["mean"])
    assert big["curator_random_intercept"]["status"] == "estimated"
    assert big["levels"]["category"]["levels"]["C1"]["n"] == 16
    assert report["arms"]["E4|P-TAB|registered|0.0|pooled"]["status"] == (
        "described only: 1 clusters, fewer than 30"
    )


def test_analyse_uses_the_gate_inclusively_for_arms_and_for_each_moderator(tmp_path):
    root = synthetic_root(tmp_path, n=30)
    arm = x1.analyse(root, {})["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]
    assert arm["status"] == "modelled" and arm["n_clusters"] == 30
    root = synthetic_root(tmp_path / "b", n=32)

    def drop(count):
        def change(body):
            for g in [f"g{i}" for i in range(count)]:
                del body["groups"][g]["columns"]

        return change

    _edit_json(root / x1.DESCRIPTORS, drop(3))
    moderators = x1.analyse(root, {})["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]["moderators"]
    assert moderators["columns"] == {
        "status": "not estimated: descriptor known for 29 of 32 clusters"
    }
    assert "rho" in moderators["log10_units"]
    root = synthetic_root(tmp_path / "c", n=32)
    _edit_json(root / x1.DESCRIPTORS, drop(2))
    moderators = x1.analyse(root, {})["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]["moderators"]
    assert "rho" in moderators["columns"]


def test_analyse_names_a_source_without_attributes_unknown(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    (root / x1.SOURCE_ATTRIBUTES).write_text(
        json.dumps({f"g{i}": {"domain": "d1"} for i in range(12)})
    )
    arm = x1.analyse(root, {})["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]
    assert {k: v["n"] for k, v in arm["levels"]["domain"]["levels"].items()} == {
        "d1": 12,
        "unknown": 20,
    }
    assert arm["diversity"]["effective_domains"] == pytest.approx(
        1 / ((12 / 32) ** 2 + (20 / 32) ** 2)
    )


def test_analyse_takes_the_attempted_population_over_every_registered_study(tmp_path):
    root = synthetic_root(tmp_path)
    key = "P-TAB|registered|0.0|pooled"

    def change(body):
        body["studies"]["E1"]["attempted_clusters"][key] += ["ghost1", "ghost2", "ghost3"]
        body["studies"]["E3"]["attempted_clusters"][key] += ["ghost4", "ghost5", "ghost6"]
        body["studies"]["E4"]["arms"][key]["differences"] = {"g1": 0.5, "g0": 0.4}

    _edit_json(root / x1.INPUTS, change)
    report = x1.analyse(root, {})
    miss = report["arms"]["E1+E3|" + key]["missingness"]
    assert miss["population"] == 38 and miss["in_arm"] == 32
    assert miss["absent"] == [f"ghost{i}" for i in range(1, 7)]
    assert report["cross_study_overlap"] == {"E4|" + key: ["g0", "g1"]}


def test_write_is_sorted_two_space_json_with_a_final_newline(tmp_path):
    import json

    target = tmp_path / "out.json"
    x1._write(target, {"b": 1, "a": {"d": 1, "c": 2}})
    assert target.read_text() == json.dumps({"a": {"c": 2, "d": 1}, "b": 1}, indent=2) + "\n"


def test_main_analyse_prints_the_arm_counts_and_the_output_path(tmp_path, capsys):
    root = synthetic_root(tmp_path)
    out = Path(x1.STUDIES) / "x1_count.json"
    assert x1.main(["--root", str(root), "analyse", "--output", str(out)]) == 0
    printed = capsys.readouterr().out.strip()
    assert printed == f"3 arms, 1 modelled -> {out}"


def test_selector_cv_pins_the_registered_learner_settings_on_a_noisy_corpus():
    import numpy as np

    rng = np.random.default_rng(7)
    keys = [f"c{i}" for i in range(60)]
    feats = {k: {n: float(rng.normal()) for n in ("a", "b", "c")} for k in keys}
    contrasts = {
        k: float((0.3 if feats[k]["a"] * feats[k]["b"] > 0 else -0.2) + rng.normal(0, 0.25))
        for k in keys
    }
    curators = {k: f"u{i % 9}" for i, k in enumerate(keys)}
    res = x1.selector_cv(contrasts, feats, curators)
    golden = {
        "leave_one_cluster_out": dict(
            tree=0.122561, logistic=0.278703, always_rules=0.147572,
            always_ml=0.131637, train_majority=0.279209,
        ),
        "leave_one_curator_out": dict(
            tree=0.079389, logistic=0.170944, always_rules=0.147572,
            always_ml=0.131637, train_majority=0.173988,
        ),
    }  # fmt: skip
    for scheme, expected in golden.items():
        for policy, value in expected.items():
            assert res[scheme]["mean_regret"][policy] == pytest.approx(value, abs=2e-6)


def test_main_hands_typed_paths_and_the_repository_root_to_each_step(tmp_path, monkeypatch, capsys):
    import json

    seen = {}
    (tmp_path / x1.STUDIES).mkdir(parents=True)
    (tmp_path / x1.INPUTS).write_text(json.dumps({"groups": {}}))
    monkeypatch.setattr(
        x1,
        "extract_descriptors",
        lambda root, views, groups: (
            seen.update(views=views)
            or {"groups": {"a": {"failure": "x"}, "b": {}, "c": {"failure": "y"}}}
        ),
    )
    assert x1.main(["--root", str(tmp_path), "descriptors", "--views", "v"]) == 0
    assert seen["views"] == Path("v") and isinstance(seen["views"], Path)
    assert capsys.readouterr().out.startswith("3 groups, 2 failed")

    def fake_analyse(root, curators):
        seen["root"] = root
        return {"arms": {"x": {"status": "modelled"}, "y": {"status": "described only"}}}

    monkeypatch.setattr(x1, "analyse", fake_analyse)
    monkeypatch.setattr(x1, "curators_of", lambda root: {})
    monkeypatch.setattr(x1, "_write", lambda path, body: seen.update(path=path))
    assert x1.main(["analyse"]) == 0
    assert seen["root"] == ROOT
    assert seen["path"] == ROOT / x1.STUDIES / "exploratory_x1_report_a1_2026-12-11.json"
    assert capsys.readouterr().out.startswith("2 arms, 1 modelled")
    x1.main(["--root", str(tmp_path), "analyse", "--output", "o.json"])
    assert seen["path"] == tmp_path / "o.json" and isinstance(seen["path"], Path)


def test_selector_cv_reports_why_it_did_not_run_and_runs_at_exactly_the_gate():
    contrasts, features, curators = _selector_inputs(n=29)
    res = x1.selector_cv(contrasts, features, curators)
    assert res == {
        "evaluated": False,
        "reason": "fewer than 30 clusters with a complete descriptor set",
    }
    assert x1.selector_cv({"a": 1.0}, {"b": {"x": 1.0}}, {})["evaluated"] is False
    contrasts, features, curators = _selector_inputs(n=30)
    assert x1.selector_cv(contrasts, features, curators)["evaluated"] is True


def test_selector_cv_counts_a_zero_contrast_as_rules_and_breaks_a_tie_towards_rules():
    keys = [f"c{i}" for i in range(40)]
    features = {k: {"x": float(i)} for i, k in enumerate(keys)}
    zero_or_ml = {k: (0.0 if i < 20 else -0.2) for i, k in enumerate(keys)}
    res = x1.selector_cv(zero_or_ml, features, {})
    assert res["leave_one_cluster_out"]["mean_regret"]["train_majority"] == pytest.approx(0.1)
    keys = [f"c{i}" for i in range(41)]
    features = {k: {"x": float(i)} for i, k in enumerate(keys)}
    split = {k: (0.4 if i < 20 else -0.4) for i, k in enumerate(keys)}
    res = x1.selector_cv(split, features, {})
    assert res["leave_one_cluster_out"]["mean_regret"]["train_majority"] == pytest.approx(
        (21 * 0.4 + 20 * 0.4) / 41
    )


def test_analyse_refuses_a_reserved_cluster_in_any_arm(tmp_path):
    root = synthetic_root(tmp_path)

    def change(body):
        body["studies"]["E4"]["arms"]["P-TAB|registered|0.0|pooled"]["differences"] = {"z": 1.0}

    _edit_json(root / x1.INPUTS, change)
    with pytest.raises(ValueError, match="reserved clusters in an X1 input: z"):
        x1.analyse(root, {})


def test_analyse_keeps_every_moderator_after_one_that_cannot_be_estimated(tmp_path):
    root = synthetic_root(tmp_path)

    def change(body):
        for g in ("g0", "g1", "g2"):
            del body["groups"][g]["columns"]

    _edit_json(root / x1.DESCRIPTORS, change)
    moderators = x1.analyse(root, {})["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]["moderators"]
    assert set(moderators) == set(x1.NUMERIC_DESCRIPTORS)
    assert "status" in moderators["columns"] and "rho" in moderators["has_time"]


def test_analyse_takes_the_population_of_a_later_study_from_that_study_only(tmp_path):
    root = synthetic_root(tmp_path)
    key = "P-TAB|registered|0.0|pooled"

    def change(body):
        body["studies"]["E4"]["arms"][key] = {
            "differences": {f"g{i}": 0.1 * i for i in range(30)},
            "participations": {f"g{i}": 1 for i in range(30)},
        }
        body["studies"]["E4"]["attempted_clusters"][key] = [f"g{i}" for i in range(30)] + ["gx1"]

    _edit_json(root / x1.INPUTS, change)
    arm = x1.analyse(root, {})["arms"]["E4|" + key]
    assert arm["status"] == "modelled" and arm["missingness"]["absent"] == ["gx1"]


def test_check_exports_names_the_study_and_the_arm_of_each_refusal():
    import copy
    import json

    inputs = json.loads((ROOT / x1.INPUTS).read_text())
    arm = "P-TAB|registered|0.0|pooled"
    bad = copy.deepcopy(inputs)
    diffs = bad["studies"]["E3"]["arms"][arm]["differences"]
    diffs[sorted(diffs)[0]] += 0.01
    with pytest.raises(
        ValueError, match=f"^E3 contrasts differ from the committed report in {arm}$"
    ):
        x1.check_exports(ROOT, bad)
    bad = copy.deepcopy(inputs)
    diffs = bad["studies"]["E4"]["arms"][arm]["differences"]
    del diffs[sorted(diffs)[0]]
    with pytest.raises(
        ValueError, match=f"^E4 cluster count differs from the committed report in {arm}$"
    ):
        x1.check_exports(ROOT, bad)


def test_export_inputs_hashes_results_filters_by_protocol_and_checks_the_export(
    tmp_path, monkeypatch
):
    import hashlib

    root, store = _synthetic_store(tmp_path)
    e1 = store / x1.STUDY_DIRS["E1"][0]
    for digest, detector, recall in (
        ("0000000000000a01", "zscore", 0.7),
        ("0000000000000a02", "iforest", 0.1),
    ):
        _write_run(e1, digest, "ga", detector, recall, protocol="P-REL", operator="registered")
    seen = []
    monkeypatch.setattr(x1, "check_exports", lambda r, out: seen.append((r, out)))
    body = x1.export_inputs(root, store)
    assert seen == [(root, body)]
    digest = hashlib.sha256(
        b"".join(p.read_bytes() for p in sorted(e1.glob("*/result.json")))
    ).hexdigest()
    assert body["store"]["result_sha256"]["E1"] == digest
    assert body["store"]["result_sha256"]["E3"] == hashlib.sha256(b"").hexdigest()
    arm = "P-TAB|scale|3.0|pooled"
    assert body["studies"]["E1"]["arms"][arm]["participations"] == {"ca": 1, "cb": 1}
    assert "P-REL|registered|3.0|pooled" in body["studies"]["E1"]["arms"]
    assert set(body["groups"]) == {"ga", "gb", "gc"}


def test_extract_descriptors_rounds_to_twelve_places_and_goes_on_after_a_missing_unit(
    tmp_path, monkeypatch
):
    import pandas as pd
    import unit_executor as ue

    root = _descriptor_root(tmp_path)
    frame = pd.DataFrame({"a": [1.0, 2.0], "b": ["x", "y"], "c": ["u", "u"]})

    def fake(protocol, group, category, evidence, views):
        return frame, {"fact": "fb" if group == "g0" else "fa", "view": "va", "files": ["a.csv"]}

    monkeypatch.setattr(ue, "load_real", fake)
    groups = {g: {"category": "C1", "cluster": f"c{g}"} for g in ("g0", "g1")}
    body = x1.extract_descriptors(root, Path("views"), groups)
    assert body["groups"]["g0"] == {"failure": "registry units missing"}
    assert body["groups"]["g1"]["share_numeric"] == round(1 / 3, 12)
    assert body["groups"]["g1"]["share_numeric"] != round(1 / 3, 13)


def test_curators_and_clusters_tolerate_a_mapping_without_a_section(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    folder = root / x1.EVIDENCE / "exploratory-e1-2026-12-04"
    folder.mkdir(parents=True)
    (folder / "group_cluster_mapping.json").write_text(json.dumps({"clusters": {"g0": "c0"}}))
    assert x1.curators_of(root) == {}
    assert x1.cluster_mapping(root)["curators"] == {}
    assert x1.cluster_mapping(root)["clusters"] == {"g0": "c0"}


def test_missingness_is_estimable_with_exactly_five_present_clusters():
    features = {f"k{i}": {"columns": float(i)} for i in range(15)}
    res = x1.missingness({f"k{i}" for i in range(5)}, set(features), features)
    assert set(res["association"]) == {"columns"}


def test_the_reserve_refusal_lists_every_reserved_cluster_with_commas(tmp_path):
    root = _store(tmp_path)
    with pytest.raises(ValueError, match="in an X1 input: c2, c3$"):
        x1.refuse_reserved(root, {"c2", "c3"})
