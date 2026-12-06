"""E4 analysis helpers: failure classification, attempt table, size dependence, sign agreement."""

from __future__ import annotations

import json

import e4_analysis as e4
import pilot_analysis as pa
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


def test_failure_reason_matches_each_marker_exactly_and_in_lower_case():
    assert e4.failure_reason({"status": "failed", "stderr": "cannot select 3 rows"}) == (
        "injection_not_possible"
    )
    assert e4.failure_reason({"status": "failed", "stderr": "CANNOT SELECT"}) == "other_failure"
    assert e4.failure_reason({"status": "failed", "stderr": "REFUSED: BELOW_FLOOR"}) == (
        "other_failure"
    )


def test_spearman_returns_its_statistic_p_value_and_size():
    values = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 4.0, "e": 5.0}
    size = {"a": 10.0, "b": 30.0, "c": 20.0, "d": 40.0, "e": 50.0, "z": 1.0}
    out = e4.spearman(values, size)
    assert set(out) == {"rho", "p", "n"}
    assert out["n"] == 5
    assert out["rho"] == pytest.approx(0.9)
    assert 0.0 < out["p"] < 0.1


def test_sign_agreement_keeps_scanning_after_a_skipped_arm_and_reports_exact_cells():
    arms = {
        "no-analysis": {"analysis": None},
        "no-reference": {"analysis": {"mean": 0.3}},
        "no-pooled": {"analysis": {"mean": 0.3}},
        "neg": {"analysis": {"mean": -0.2}},
        "zero": {"analysis": {"mean": 0.0}},
        "pos": {"analysis": {"mean": 0.1}},
    }
    reference = {
        "no-analysis": {"pooled": {"mean": 0.1}},
        "no-pooled": {"pooled": None},
        "neg": {"pooled": {"mean": 0.5}},
        "zero": {"pooled": {"mean": 0.5}},
        "pos": {"pooled": {"mean": 0.4}},
    }
    assert e4.sign_agreement(arms, reference) == {
        "neg": {"mean": -0.2, "reference_mean": 0.5, "same_sign": False},
        "zero": {"mean": 0.0, "reference_mean": 0.5, "same_sign": False},
        "pos": {"mean": 0.1, "reference_mean": 0.4, "same_sign": True},
    }


def test_attempt_table_counts_each_group_once_and_lists_groups_without_a_completed_run(tmp_path):
    def row(digest, status, group, protocol="P-TAB"):
        return {
            "digest": digest,
            "status": status,
            "config": {"groups": [group], "protocol": protocol},
        }

    rows = [
        row("1", "completed", "g1"),
        row("2", "completed", "g1"),
        row("3", "failed", "g1"),
        row("4", "failed", "g2"),
    ]
    (tmp_path / "attempts.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    table = e4.attempt_table(tmp_path)
    assert table == {
        "attempted": 4,
        "by_protocol": {"P-TAB": {"completed": 2, "other_failure": 2}},
        "groups_without_completed_run": ["g2"],
    }


def _run(group, detector, recall, test_units, *, operator="scale", severity=3.0):
    return {
        "protocol": "P-TAB",
        "k": 2,
        "positives": 2,
        "units_scored": 100,
        "recall_at_k": recall,
        "partitions": {"test_units": test_units},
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
    }


def _cell(group, rule, ml, test_units):
    runs = [_run(group, d, rule, test_units) for d in pa.RULE_FAMILY["P-TAB"]]
    return runs + [_run(group, d, ml, test_units) for d in pa.ML_FAMILY]


GROUPS = {
    "g1": (0.9, 0.5, 100),
    "g2": (0.8, 0.5, 200),
    "g3": (0.7, 0.6, 300),
    "g4": (0.6, 0.6, 400),
}
ARM = "P-TAB|scale|3.0|pooled"


def _runs():
    runs = []
    for group, (rule, ml, units) in GROUPS.items():
        runs += _cell(group, rule, ml, units)
    return runs


def test_test_units_by_cluster_averages_over_the_runs_of_each_cluster():
    runs = [
        _run("a", "zscore", 0.1, 100),
        _run("b", "zscore", 0.1, 300),
        _run("c", "zscore", 0.1, 50),
    ]
    assert e4.test_units_by_cluster(runs, {"a": "x", "b": "x", "c": "y"}) == {"x": 200.0, "y": 50.0}


def test_analyse_reports_cluster_contrasts_holm_size_dependence_and_sign_agreement():
    clusters = {g: g for g in GROUPS}
    curators = {g: "u" + g for g in GROUPS}
    reference = {ARM: {"pooled": {"mean": 0.1}}}
    report = e4.analyse(_runs(), clusters, curators, reference, seed=3)
    assert report["evidence_class"] == "exploratory_not_confirmatory"
    assert report["profile"] == "small_source"
    assert report["completed_runs"] == 4 * (len(pa.RULE_FAMILY["P-TAB"]) + len(pa.ML_FAMILY))
    assert report["clusters_with_a_completed_run"] == 4
    arm = report["by_protocol"]["P-TAB"]["arms"][ARM]
    assert arm["n_clusters"] == 4
    assert arm["analysis"]["mean"] == pytest.approx((0.4 + 0.3 + 0.1 + 0.0) / 4)
    assert arm["size_dependence"]["rho"] == pytest.approx(-1.0)
    assert arm["size_dependence"]["n"] == 4
    holm = report["by_protocol"]["P-TAB"]["holm"]
    assert holm["size"] == 1
    assert holm["arms"][ARM]["p"] == pytest.approx(arm["analysis"]["permutation_p"])
    assert report["sign_agreement_with_e1_e3"] == {
        ARM: {"mean": pytest.approx(0.2), "reference_mean": 0.1, "same_sign": True}
    }


def test_analyse_leaves_holm_empty_when_no_arm_has_three_clusters():
    runs = _cell("g1", 0.9, 0.5, 100) + _cell("g2", 0.8, 0.5, 200)
    clusters = {"g1": "g1", "g2": "g2"}
    report = e4.analyse(runs, clusters, {"g1": "u1", "g2": "u2"}, {}, seed=3)
    body = report["by_protocol"]["P-TAB"]
    assert body["holm"] is None
    assert body["arms"][ARM]["analysis"] is None
    assert body["arms"][ARM]["n_clusters"] == 2


def _write_run(root, name, run):
    folder = root / name
    folder.mkdir()
    record = {k: v for k, v in run.items()}
    record["status"] = "completed"
    (folder / "result.json").write_text(json.dumps(record))
    (folder / "ground_truth.json").write_text(json.dumps({"alerts": [], "truth": []}))


def test_main_writes_the_report_from_run_directories_and_the_attempt_logs(tmp_path):
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    for i, run in enumerate(_runs()):
        _write_run(runs_dir, f"r{i:03d}", run)
    entry = {"digest": "d", "status": "failed", "config": {"groups": ["g1"], "protocol": "P-TAB"}}
    (runs_dir / "attempts.jsonl").write_text(json.dumps(entry))
    mapping = tmp_path / "mapping.json"
    mapping.write_text(
        json.dumps(
            {
                "clusters": {g: g for g in GROUPS},
                "curators": {g: "u" + g for g in GROUPS},
            }
        )
    )
    reference = tmp_path / "reference.json"
    reference.write_text(json.dumps({"arms": {ARM: {"pooled": {"mean": 0.1}}}}))
    out = tmp_path / "report.json"
    code = e4.main(
        [
            "--runs", str(runs_dir),
            "--mapping", str(mapping),
            "--reference", str(reference),
            "--output", str(out),
        ]
    )  # fmt: skip
    assert code == 0
    report = json.loads(out.read_text())
    assert report["attempts"]["attempted"] == 1
    assert report["clusters_with_a_completed_run"] == 4
    assert report["sign_agreement_with_e1_e3"][ARM]["same_sign"] is True
    default = report["by_protocol"]["P-TAB"]["arms"][ARM]["analysis"]["bootstrap_ci95"]
    expected = e4.analyse(
        _runs(),
        {g: g for g in GROUPS},
        {g: "u" + g for g in GROUPS},
        {ARM: {"pooled": {"mean": 0.1}}},
        seed=207645263,
    )["by_protocol"]["P-TAB"]["arms"][ARM]["analysis"]["bootstrap_ci95"]
    assert default == pytest.approx(expected)
    assert out.read_text().endswith("}\n")


MANY = {
    f"c{i:02d}": (0.5 + 0.03 * ((i * 7) % 11), 0.4 + 0.02 * ((i * 5) % 7), 100 + i)
    for i in range(12)
}


def _many_runs():
    runs = []
    for group, (rule, ml, units) in MANY.items():
        runs += _cell(group, rule, ml, units)
    return runs


def test_the_seed_makes_the_resampling_reproducible():
    clusters = {g: g for g in MANY}
    curators = {g: "u" + g[-1] for g in MANY}
    first = e4.analyse(_many_runs(), clusters, curators, {}, seed=5)
    again = e4.analyse(_many_runs(), clusters, curators, {}, seed=5)
    other = e4.analyse(_many_runs(), clusters, curators, {}, seed=6)
    assert first == again
    assert first != other


def test_a_zero_reference_mean_is_not_the_same_sign():
    arms = {"a": {"analysis": {"mean": 0.2}}}
    out = e4.sign_agreement(arms, {"a": {"pooled": {"mean": 0.0}}})
    assert out["a"]["same_sign"] is False


def _main_files(tmp_path):
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    for i, run in enumerate(_many_runs()):
        _write_run(runs_dir, f"r{i:03d}", run)
    mapping = tmp_path / "mapping.json"
    mapping.write_text(
        json.dumps({"clusters": {g: g for g in MANY}, "curators": {g: "u" + g[-1] for g in MANY}})
    )
    reference = tmp_path / "reference.json"
    reference.write_text(json.dumps({"arms": {}}))
    return runs_dir, mapping, reference


def test_main_seed_option_and_default_and_output_format(tmp_path):
    runs_dir, mapping, reference = _main_files(tmp_path)
    base = ["--runs", str(runs_dir), "--mapping", str(mapping), "--reference", str(reference)]
    default_out, seeded_out = tmp_path / "d.json", tmp_path / "s.json"
    assert e4.main([*base, "--output", str(default_out)]) == 0
    assert e4.main([*base, "--output", str(seeded_out), "--seed", "5"]) == 0
    clusters = {g: g for g in MANY}
    curators = {g: "u" + g[-1] for g in MANY}
    for out, seed in ((default_out, 207645263), (seeded_out, 5)):
        expected = e4.analyse(_many_runs(), clusters, curators, {}, seed=seed)
        expected["attempts"] = e4.attempt_table(runs_dir)
        assert out.read_text() == json.dumps(expected, indent=1, sort_keys=True) + "\n"


@pytest.mark.parametrize("missing", ["--runs", "--mapping", "--reference", "--output"])
def test_main_requires_every_path_option(tmp_path, missing):
    runs_dir, mapping, reference = _main_files(tmp_path)
    given = {
        "--runs": str(runs_dir),
        "--mapping": str(mapping),
        "--reference": str(reference),
        "--output": str(tmp_path / "o.json"),
    }
    argv = [x for k, v in given.items() if k != missing for x in (k, v)]
    with pytest.raises(SystemExit) as exit_info:
        e4.main(argv)
    assert exit_info.value.code == 2
