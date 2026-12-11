"""X1 statistics on small hand-computable cases, and the committed inputs it relies on."""

from __future__ import annotations

from pathlib import Path

import pytest
import x1_analysis as x1

ROOT = Path(__file__).resolve().parents[2]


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


def test_selector_beats_constants_when_the_descriptor_separates_the_families():
    keys = [f"c{i}" for i in range(40)]
    feature = {k: float(i) for i, k in enumerate(keys)}
    contrasts = {k: (0.4 if i >= 20 else -0.4) for i, k in enumerate(keys)}
    curator = {k: k for k in keys}
    res = x1.selector_regret(contrasts, feature, curator)
    assert res["evaluated"] and res["mean_regret_selector"] < 0.05
    assert res["mean_regret_always_rules"] == pytest.approx(0.2)
    assert res["mean_regret_always_ml"] == pytest.approx(0.2)


def test_selector_does_not_beat_constants_on_a_noise_descriptor():
    keys = [f"c{i}" for i in range(40)]
    feature = {k: float((i * 7) % 40) for i, k in enumerate(keys)}
    contrasts = {k: (0.4 if i % 2 else -0.4) for i, k in enumerate(keys)}
    res = x1.selector_regret(contrasts, feature, {k: k for k in keys})
    assert (
        res["mean_regret_selector"]
        >= min(res["mean_regret_always_rules"], res["mean_regret_always_ml"]) - 1e-9
    )


def test_a_small_arm_is_not_modelled():
    res = x1.selector_regret({"a": 0.1}, {"a": 1.0}, {"a": "a"})
    assert res["evaluated"] is False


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


def test_selector_regret_hand_checked_constants_and_pinned_selector():
    keys = [f"c{i}" for i in range(36)]
    feature = {k: float(i) for i, k in enumerate(keys)}
    contrasts = {k: (0.3 if i >= 18 else -0.2) for i, k in enumerate(keys)}
    for i in (3, 20, 30):
        contrasts[keys[i]] *= -1
    curator = {k: f"u{i // 4}" for i, k in enumerate(keys)}
    res = x1.selector_regret(contrasts, feature, curator)
    assert res["n"] == 36
    assert res["mean_regret_always_rules"] == pytest.approx(4.0 / 36)
    assert res["mean_regret_always_ml"] == pytest.approx(5.0 / 36)
    assert res["mean_regret_selector"] == pytest.approx(1.4 / 36)


def test_holm_and_effective_numbers_on_ties_and_three_labels():
    adjusted = x1.holm({"a": 0.5, "b": 0.001, "c": 0.2, "d": 0.2})
    assert adjusted == pytest.approx({"b": 0.004, "c": 0.6, "d": 0.6, "a": 0.6})
    assert x1.inverse_simpson(["a", "a", "b", "c"]) == pytest.approx(8 / 3)
    assert x1.kish_effective_n([3, 1]) == pytest.approx(1.6)
    assert x1.inverse_simpson([]) == 0.0 and x1.kish_effective_n([]) == 0.0


def synthetic_root(tmp_path: Path, n: int = 32) -> Path:
    """A minimal evidence tree: n clusters in one arm, units known for all, columns for some."""
    import csv
    import json

    ev = tmp_path / x1.EVIDENCE
    names = [f"g{i}" for i in range(n)]
    old = {k: 0.1 + 0.01 * i for i, k in enumerate(names[:20])}
    new = {k: 0.1 + 0.01 * i for i, k in enumerate(names[20:], start=20)}
    (ev / "exploratory-e3-new-clusters-2026-12-05/analysis").mkdir(parents=True)
    (
        ev / "exploratory-e3-new-clusters-2026-12-05/analysis/extension_report_e3_2026-12-05.json"
    ).write_text(
        json.dumps(
            {
                "arms": {
                    "P-TAB|registered|0.0|pooled": {
                        "old": {"differences": old},
                        "new": {"differences": new},
                    }
                }
            }
        )
    )
    (ev / "exploratory-e2-structural-2026-12-04/analysis").mkdir(parents=True)
    (ev / "exploratory-e2-structural-2026-12-04/analysis/report.json").write_text(
        json.dumps(
            {"arms": {"P-REL|registered|0.0|pooled": {"differences": {"r1": 0.5, "r2": 0.7}}}}
        )
    )
    (ev / "coverage").mkdir()
    with (ev / "coverage/dataset_inventory.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "rows", "features", "has_missing"])
        for i, k in enumerate(names):
            writer.writerow([k, 100 * (i + 1), 5 + i % 3, "True" if i % 2 else "False"])
    (ev / "dataset_registry_v2").mkdir()
    (ev / "dataset_registry_v2/readiness_facts.json").write_text(
        json.dumps({"facts": {"r1": {"units": 1000}, "g0": {"units": 5}, "r2": {}}})
    )
    (ev / "exploratory-e3-new-clusters-2026-12-05/group_cluster_mapping.json").write_text(
        json.dumps({"curators": {k: ("A" if i < 16 else "B") for i, k in enumerate(names)}})
    )
    return tmp_path


def test_descriptors_prefer_the_inventory_and_fall_back_to_registry_units(tmp_path):
    root = synthetic_root(tmp_path)
    desc = x1.descriptors(root, {"g0", "g1", "r1", "r2", "absent"})
    assert desc["g0"] == {"log10_units": 2.0, "columns": 5.0, "has_missing": 0.0}
    assert desc["g1"]["has_missing"] == 1.0 and desc["g1"]["columns"] == 6.0
    assert desc["r1"] == {"log10_units": 3.0}
    assert "r2" not in desc and "absent" not in desc


def test_curators_come_from_the_mapping_files(tmp_path):
    root = synthetic_root(tmp_path)
    mapping = x1.curators_of(root)
    assert mapping["g0"] == "A" and mapping["g20"] == "B" and len(mapping) == 32


def test_analyse_and_main_on_a_synthetic_tree(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    report = x1.analyse(root, x1.curators_of(root))
    assert report["seed"] == x1.SEED and report["min_clusters"] == 30
    assert report["plan"].endswith("exploratory_x1_descriptor_stability_plan_2026-12-11.md")
    big = report["arms"]["E1+E3|P-TAB|registered|0.0|pooled"]
    assert big["status"] == "modelled" and big["n_clusters"] == 32
    assert big["mean"] == pytest.approx(0.1 + 0.01 * 15.5)
    assert big["diversity"]["effective_curators"] == pytest.approx(1 / (0.25 + 0.25))
    assert big["descriptor_coverage"] == 32
    mod = big["moderators"]["log10_units"]
    assert mod["rho"] == pytest.approx(1.0)
    assert mod["p"] <= mod["holm_p"] <= 1.0
    assert set(big["moderators"]) == {"log10_units", "columns", "has_missing"}
    assert big["selector"]["log10_units"]["evaluated"] is True
    small = report["arms"]["E2|P-REL|registered|0.0|pooled"]
    assert small["status"] == "described only: 2 clusters, fewer than 30"
    assert small["n_clusters"] == 2 and small["mean"] == pytest.approx(0.6)
    out = Path("verification/studies/x1_test.json")
    (tmp_path / "verification/studies").mkdir(parents=True)
    assert x1.main(["--root", str(tmp_path), "--output", str(out)]) == 0
    written = json.loads((tmp_path / out).read_text())
    assert written["arms"].keys() == report["arms"].keys()


def test_overlapping_e1_and_e3_clusters_are_refused(tmp_path):
    import json

    root = synthetic_root(tmp_path)
    path = root / x1.E3_REPORT
    body = json.loads(path.read_text())
    arm = body["arms"]["P-TAB|registered|0.0|pooled"]
    arm["new"]["differences"]["g0"] = 0.0
    path.write_text(json.dumps(body))
    with pytest.raises(ValueError, match="overlap"):
        x1.load_arms(root)
