"""Extension analysis: single-curator contrasts, recurrence against an earlier study, pooling."""

from __future__ import annotations

import json

import extension_analysis as xa
import pilot_analysis as pa
import pytest

ARM = ("P-TAB", "scale", 3.0, "pooled")


def _run(group, detector, recall, *, operator="scale", severity=3.0):
    return {
        "protocol": "P-TAB",
        "k": 2,
        "positives": 2,
        "units_scored": 100,
        "recall_at_k": recall,
        "config": {
            "groups": [group],
            "category": "C2a",
            "protocol": "P-TAB",
            "detector": detector,
            "seed": 1,
            "operator": operator,
            "severity": severity,
            "preprocessing": "pooled",
        },
        "alerts": [],
        "truth": ["a", "b"],
    }


def _cell(group, rule, ml, **kw):
    runs = [_run(group, d, rule, **kw) for d in pa.RULE_FAMILY["P-TAB"]]
    return runs + [_run(group, d, ml, **kw) for d in pa.ML_FAMILY]


def _runs(values):
    runs = []
    for group, (rule, ml) in values.items():
        runs += _cell(group, rule, ml)
    return runs


def test_a_single_curator_study_gets_cluster_inference_without_curator_checks():
    runs = _runs({"g1": (0.5, 0.2), "g2": (0.4, 0.1), "g3": (0.6, 0.4)})
    report = xa.single_curator_reports(runs, {g: f"c-{g}" for g in ("g1", "g2", "g3")}, seed=1)
    analysis = report[ARM]["analysis"]
    assert analysis["n"] == 3
    assert analysis["mean"] == pytest.approx((0.3 + 0.3 + 0.2) / 3)
    assert "curator_block_ci95" not in analysis
    assert "loco_range" not in analysis
    assert "curators" not in analysis
    assert report[ARM]["differences"] == pytest.approx({"c-g1": 0.3, "c-g2": 0.3, "c-g3": 0.2})


def test_recurrence_compares_the_two_cluster_sets_with_a_bootstrap_of_the_difference():
    new = {"a": 0.2, "b": 0.4, "c": 0.3, "d": 0.3}
    old = {"w": 0.1, "x": 0.0, "y": 0.2, "z": 0.1}
    out = xa.recurrence(new, old, seed=3)
    assert out["n_new"] == 4
    assert out["n_old"] == 4
    assert out["mean_new"] == pytest.approx(0.3)
    assert out["mean_old"] == pytest.approx(0.1)
    assert out["difference"] == pytest.approx(0.2)
    low, high = out["bootstrap_ci95"]
    assert low < 0.2 < high
    assert out["same_sign"] is True
    assert xa.recurrence(new, old, seed=3) == out
    assert xa.recurrence(new, old, seed=4)["bootstrap_ci95"] != out["bootstrap_ci95"]


def test_recurrence_reports_opposite_signs():
    out = xa.recurrence({"a": -0.2, "b": -0.1}, {"x": 0.3, "y": 0.2}, seed=1)
    assert out["same_sign"] is False
    assert out["difference"] == pytest.approx(-0.4)


def test_recurrence_needs_two_clusters_on_each_side():
    assert xa.recurrence({"a": 0.1}, {"x": 0.1, "y": 0.2}, seed=1) is None
    assert xa.recurrence({"a": 0.1, "b": 0.2}, {"x": 0.1}, seed=1) is None


def test_pooled_inference_needs_disjoint_clusters_and_uses_the_real_curators():
    first = {"a": 0.1, "b": 0.3, "c": 0.2}
    second = {"d": 0.4, "e": 0.0}
    curators = {"a": "u1", "b": "u1", "c": "u2", "d": "u2", "e": "u3"}
    out = xa.pooled(first, second, curators, seed=2)
    assert out["n"] == 5
    assert out["curators"] == 3
    assert out["mean"] == pytest.approx(0.2)
    with pytest.raises(ValueError, match="^clusters in both studies: \\['a'\\]$"):
        xa.pooled(first, {"a": 0.1, "q": 0.2, "r": 0.3}, curators, seed=2)


def _write(root, name, run):
    directory = root / name
    directory.mkdir(parents=True)
    record = {k: v for k, v in run.items() if k not in ("alerts", "truth")}
    (directory / "result.json").write_text(json.dumps({**record, "status": "completed"}))
    (directory / "ground_truth.json").write_text(
        json.dumps({"alerts": run["alerts"], "truth": run["truth"]})
    )


def test_main_writes_per_arm_reports_recurrence_and_pooled_inference(tmp_path):
    new_values = {"n1": (0.5, 0.2), "n2": (0.4, 0.1), "n3": (0.6, 0.4), "n4": (0.3, 0.3)}
    old_values = {"o1": (0.5, 0.4), "o2": (0.2, 0.2), "o3": (0.4, 0.1), "o4": (0.3, 0.2)}
    for study, values in (("new", new_values), ("old", old_values)):
        for i, run in enumerate(_runs(values)):
            _write(tmp_path / study, f"r{i}", run)
    clusters = {g: f"c-{g}" for g in list(new_values) + list(old_values)}
    (tmp_path / "new_mapping.json").write_text(
        json.dumps(
            {
                "clusters": {g: clusters[g] for g in new_values},
                "curators": {clusters[g]: "uci" for g in new_values},
            }
        )
    )
    (tmp_path / "old_mapping.json").write_text(
        json.dumps(
            {
                "clusters": {g: clusters[g] for g in old_values},
                "curators": {clusters[g]: f"cur-{g[-1]}" for g in old_values},
            }
        )
    )
    out = tmp_path / "report.json"
    code = xa.main(
        [
            "--new", str(tmp_path / "new"),
            "--old", str(tmp_path / "old"),
            "--new-mapping", str(tmp_path / "new_mapping.json"),
            "--old-mapping", str(tmp_path / "old_mapping.json"),
            "--output", str(out),
            "--seed", "5",
        ]
    )  # fmt: skip
    report = json.loads(out.read_text())
    assert code == 0
    assert set(report) == {"arms", "holm", "new_study_curators", "seed"}
    assert report["holm"]["unit"] == "provenance cluster"
    assert sorted(report["holm"]["pooled"]["arms"]) == ["P-TAB|scale|3.0|pooled"]
    assert sorted(report["holm"]["new_study"]["arms"]) == ["P-TAB|scale|3.0|pooled"]
    arm = report["arms"]["P-TAB|scale|3.0|pooled"]
    assert set(arm) == {"new", "old", "recurrence", "pooled"}
    assert arm["new"]["analysis"]["n"] == 4
    assert arm["old"]["analysis"]["n"] == 4
    assert arm["recurrence"]["difference"] == pytest.approx(
        arm["new"]["analysis"]["mean"] - arm["old"]["analysis"]["mean"]
    )
    assert arm["pooled"]["n"] == 8
    assert report["seed"] == 5
    assert out.read_text() == json.dumps(report, indent=1, sort_keys=True) + "\n"


def _inputs(tmp_path, old_severities=(3.0,)):
    new_values = {"n1": (0.5, 0.2), "n2": (0.4, 0.1), "n3": (0.6, 0.4), "n4": (0.3, 0.3)}
    old_values = {"o1": (0.5, 0.4), "o2": (0.2, 0.2), "o3": (0.4, 0.1), "o4": (0.3, 0.2)}
    for study, values, severities in (
        ("new", new_values, (3.0,)),
        ("old", old_values, old_severities),
    ):
        count = 0
        for severity in severities:
            for group, (rule, ml) in values.items():
                for run in _cell(group, rule, ml, severity=severity):
                    _write(tmp_path / study, f"r{count}", run)
                    count += 1
    for name, values, curator in (("new", new_values, lambda g: "uci"), ("old", old_values, None)):
        mapping = {
            "clusters": {g: f"c-{g}" for g in values},
            "curators": {f"c-{g}": curator(g) if curator else f"cur-{g[-1]}" for g in values},
        }
        (tmp_path / f"{name}_mapping.json").write_text(json.dumps(mapping))
    return [
        "--new", str(tmp_path / "new"),
        "--old", str(tmp_path / "old"),
        "--new-mapping", str(tmp_path / "new_mapping.json"),
        "--old-mapping", str(tmp_path / "old_mapping.json"),
    ]  # fmt: skip


def test_main_defaults_the_seed_and_forwards_it_to_every_resampling(tmp_path):
    base = _inputs(tmp_path)
    for flags, seed in (([], 207645263), (["--seed", "11"], 11)):
        out = tmp_path / f"report-{seed}.json"
        assert xa.main([*base, "--output", str(out), *flags]) == 0
        report = json.loads(out.read_text())
        arm = report["arms"]["P-TAB|scale|3.0|pooled"]
        assert report["seed"] == seed
        assert arm["new"]["analysis"]["seed"] == seed
        assert arm["old"]["analysis"]["seed"] == seed
        assert arm["recurrence"]["seed"] == seed
        assert arm["pooled"]["seed"] == seed


def test_main_reports_only_the_arms_both_studies_ran_and_creates_the_output_folder(tmp_path):
    base = _inputs(tmp_path, old_severities=(3.0, 30.0))
    out = tmp_path / "deep" / "er" / "report.json"
    assert xa.main([*base, "--output", str(out)]) == 0
    assert list(json.loads(out.read_text())["arms"]) == ["P-TAB|scale|3.0|pooled"]


@pytest.mark.parametrize("flag", ["--new", "--old", "--new-mapping", "--old-mapping", "--output"])
def test_every_input_and_the_output_are_required(tmp_path, flag):
    argv = [*_inputs(tmp_path), "--output", str(tmp_path / "r.json")]
    position = argv.index(flag)
    del argv[position : position + 2]
    with pytest.raises(SystemExit) as stop:
        xa.main(argv)
    assert stop.value.code == 2


def test_the_help_text_starts_with_the_module_summary(capsys):
    with pytest.raises(SystemExit):
        xa.main(["--help"])
    assert xa.__doc__.splitlines()[0] in capsys.readouterr().out.replace("\n", " ")


def test_numpy_scalars_in_a_report_are_written_as_text(tmp_path, monkeypatch):
    import numpy as np

    monkeypatch.setattr(xa, "recurrence", lambda new, old, seed: {"n_new": np.int64(4)})
    out = tmp_path / "report.json"
    assert xa.main([*_inputs(tmp_path), "--output", str(out)]) == 0
    assert json.loads(out.read_text())["arms"]["P-TAB|scale|3.0|pooled"]["recurrence"] == {
        "n_new": "4"
    }


def test_single_curator_reports_forward_the_seed_and_tolerate_missing_curator_keys(monkeypatch):
    seen = {}

    def fake(runs, clusters, curators, seed):
        seen["args"] = (clusters, curators, seed)
        return {"arm": {"analysis": {"mean": 1.0}}, "small": {"analysis": None}}

    monkeypatch.setattr(xa.ca, "arm_reports", fake)
    out = xa.single_curator_reports([], {"g": "c1", "h": "c1"}, seed=13)
    assert seen["args"] == ({"g": "c1", "h": "c1"}, {"c1": "c1"}, 13)
    assert out == {"arm": {"analysis": {"mean": 1.0}}, "small": {"analysis": None}}


def test_the_recurrence_interval_is_the_percentile_bootstrap_of_the_difference_of_means():
    import numpy as np

    new = {"a": 0.2, "b": 0.4, "c": 0.3}
    old = {"w": 0.1, "x": 0.0, "y": 0.2, "z": 0.1, "v": 0.3}
    rng = np.random.default_rng(3)
    a, b = np.array(list(new.values())), np.array(list(old.values()))
    first = a[rng.integers(0, 3, (pa.RESAMPLES, 3))].mean(axis=1)
    draws = first - b[rng.integers(0, 5, (pa.RESAMPLES, 5))].mean(axis=1)
    expected = [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]
    assert xa.recurrence(new, old, 3)["bootstrap_ci95"] == expected
    assert xa.recurrence(new, old, 3)["seed"] == 3


def test_a_zero_mean_on_either_side_is_not_the_same_sign():
    assert xa.recurrence({"a": 0.2, "b": 0.4}, {"x": 0.1, "y": -0.1}, 1)["same_sign"] is False
    assert xa.recurrence({"a": 0.2, "b": -0.2}, {"x": 0.1, "y": 0.3}, 1)["same_sign"] is False
    assert xa.recurrence({"a": -0.2, "b": -0.4}, {"x": -0.1, "y": -0.3}, 1)["same_sign"] is True


def test_pooling_needs_three_clusters_and_forwards_the_seed():
    curators = {"a": "u1", "b": "u2", "c": "u3"}
    assert xa.pooled({"a": 0.1}, {"b": 0.2}, curators, 1) is None
    out = xa.pooled({"a": 0.1, "b": 0.2}, {"c": 0.3}, curators, 7)
    assert out["n"] == 3 and out["seed"] == 7


def _arm_report(p_new, p_pooled, n_pooled=36):
    return {
        "new": {"analysis": None if p_new is None else {"permutation_p": p_new}},
        "pooled": None if p_pooled is None else {"permutation_p": p_pooled, "n": n_pooled},
    }


def test_holm_families_follow_the_registration_one_for_the_new_study_and_one_pooled():
    arms = {
        "P-TAB|a": _arm_report(0.001, 0.01),
        "P-TAB|b": _arm_report(0.04, 0.02),
        "P-TAB|c": _arm_report(0.30, 0.50),
        "P-TS|d": _arm_report(None, 0.04),
    }
    families = xa.holm_families(arms)
    new = families["new_study"]
    assert sorted(new["arms"]) == ["P-TAB|a", "P-TAB|b", "P-TAB|c"]
    assert new["arms"]["P-TAB|a"]["adjusted_p"] == pytest.approx(0.003)
    assert new["arms"]["P-TAB|b"]["adjusted_p"] == pytest.approx(0.08)
    assert new["arms"]["P-TAB|c"]["adjusted_p"] == pytest.approx(0.30)
    pooled = families["pooled"]
    assert sorted(pooled["arms"]) == ["P-TAB|a", "P-TAB|b", "P-TAB|c", "P-TS|d"]
    assert pooled["arms"]["P-TAB|a"]["adjusted_p"] == pytest.approx(0.04)
    assert pooled["arms"]["P-TS|d"]["adjusted_p"] == pytest.approx(0.08)
    assert pooled["arms"]["P-TAB|c"]["adjusted_p"] == pytest.approx(0.50)
    assert new["size"] == 3 and pooled["size"] == 4


def test_a_monte_carlo_permutation_p_of_zero_enters_holm_at_its_floor():
    families = xa.holm_families({"P-TAB|a": _arm_report(0.5, 0.0, n_pooled=36)})
    cell = families["pooled"]["arms"]["P-TAB|a"]
    assert cell["p"] == 0.0 and cell["p_used"] == pytest.approx(1 / pa.PERMUTATIONS)
    assert cell["bound"] == "p below the Monte Carlo resolution"
    exact = xa.holm_families({"P-TAB|a": _arm_report(0.0, 0.2, n_pooled=10)})
    assert exact["pooled"]["arms"]["P-TAB|a"]["p_used"] == 0.2


def test_the_exact_permutation_of_a_small_study_is_not_floored():
    families = xa.holm_families({"P-TAB|a": _arm_report(0.0002, 0.5)})
    cell = families["new_study"]["arms"]["P-TAB|a"]
    assert cell["p_used"] == 0.0002 and "bound" not in cell


def test_holm_families_of_no_arms_are_empty():
    assert xa.holm_families({}) == {
        "new_study": {"size": 0, "arms": {}},
        "pooled": {"size": 0, "arms": {}},
        "unit": "provenance cluster",
    }


def test_the_exact_permutation_limit_matches_the_one_used_by_the_analysis():
    values = {f"c{i}": 1.0 + i for i in range(16)}
    curators = {c: c for c in values}
    sixteen = pa.analyse(values, curators, 1)["permutation_p"]
    fifteen = pa.analyse(dict(list(values.items())[:15]), curators, 1)["permutation_p"]
    assert fifteen * 2**15 == pytest.approx(round(fifteen * 2**15))  # a multiple of 1 / 2^15
    assert xa.EXACT_PERMUTATION_MAX == 15
    assert sixteen * pa.PERMUTATIONS == pytest.approx(round(sixteen * pa.PERMUTATIONS))


def _sized(p_new, n_new, p_pooled, n_pooled):
    return {
        "new": {"analysis": {"permutation_p": p_new, "n": n_new}},
        "pooled": {"permutation_p": p_pooled, "n": n_pooled},
    }


def test_the_floor_applies_only_above_the_exact_enumeration_limit():
    arms = {
        "at_limit": _sized(0.0, 15, 0.0, 15),
        "above_limit": _sized(0.0, 16, 0.0, 16),
    }
    families = xa.holm_families(arms)
    for family in ("new_study", "pooled"):
        cells = families[family]["arms"]
        assert cells["at_limit"]["p_used"] == 0.0 and "bound" not in cells["at_limit"]
        assert cells["above_limit"]["p_used"] == pytest.approx(1 / pa.PERMUTATIONS)
        assert cells["above_limit"]["bound"] == "p below the Monte Carlo resolution"


def test_a_tiny_exact_p_is_not_raised_to_the_sampling_floor():
    cell = xa.holm_families({"a": _sized(1e-6, 10, 0.5, 10)})["new_study"]["arms"]["a"]
    assert cell["p_used"] == 1e-6 and cell["adjusted_p"] == pytest.approx(1e-6)
