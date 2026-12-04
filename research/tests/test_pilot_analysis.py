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


def _write_campaign(tmp_path, clusters=("a", "b", "c", "d"), with_rel=True):
    runs_dir = tmp_path / "runs"
    values = {"a": (0.5, 0.2), "b": (0.4, 0.3), "c": (0.7, 0.2), "d": (0.3, 0.3)}
    runs = []
    for group in clusters:
        runs += _runs_for(group, "P-TAB", *values[group])
    if with_rel:
        runs += _runs_for("rel", "P-REL", 1.0, 0.1, category="C5")
    for n, run in enumerate(runs):
        d = runs_dir / f"r{n}"
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps(run))
    failed = runs_dir / "f0"
    failed.mkdir()
    (failed / "failure.json").write_text("{}")
    (runs_dir / "attempts.jsonl").write_text(
        "\n".join(json.dumps({"status": s}) for s in ("completed", "failed", "completed")) + "\n"
    )
    mapping = tmp_path / "map.json"
    names = [*clusters, "rel"]
    mapping.write_text(
        json.dumps(
            {
                "clusters": {g: g.upper() for g in names},
                "curators": {g.upper(): f"u{i % 2}" for i, g in enumerate(names)},
            }
        )
    )
    return runs_dir, mapping, runs


def test_main_report_has_exactly_the_registered_sections_and_values(tmp_path):
    runs_dir, mapping, runs = _write_campaign(tmp_path)
    ledger = tmp_path / "ledger.json"
    ledger.write_text(
        json.dumps({"exposed_groups": ["a", "b", "c", "d", "rel"], "purpose": "pilot"})
    )
    schedule = tmp_path / "schedule.json"
    schedule.write_text(
        json.dumps(
            [
                {"group": g, "category": "C2a", "protocol": "P-TAB", "detector": d}
                for g in ("a", "b", "c", "d")
                for d in (*pa.RULE_FAMILY["P-TAB"], *pa.ML_FAMILY)
            ]
        )
    )
    out = tmp_path / "report.json"
    argv = ["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)]
    assert pa.main([*argv, "--exposure-ledger", str(ledger), "--schedule", str(schedule)]) == 0
    text = out.read_text()
    report = json.loads(text)
    assert text == json.dumps(report, indent=1, sort_keys=True) + "\n"
    assert set(report) == {
        "failed_runs", "completed_runs", "participations", "cluster_differences_primary",
        "primary", "pooled_secondary", "artifact_integrity", "attempt_statuses",
        "evidence_class", "fixed_membership", "attrition", "bounds", "sizing",
    }  # fmt: skip
    parts = pa.participations(runs)
    clusters = json.loads(mapping.read_text())
    curators = clusters["curators"]
    primary = pa.cluster_differences(parts, clusters["clusters"])
    pooled = pa.cluster_differences(parts, clusters["clusters"], protocols=None)
    assert report["failed_runs"] == 1 and report["completed_runs"] == len(runs)
    assert report["participations"] == json.loads(
        json.dumps({"total": 5, "incomplete": 0, "items": parts})
    )
    assert report["cluster_differences_primary"] == pytest.approx(primary)
    assert set(primary) == {"A", "B", "C", "D"} and len(pooled) == 5
    expected = json.loads(json.dumps(pa.analyse(primary, curators, 207645263)))
    assert report["primary"] == expected
    expected_pooled = json.loads(json.dumps(pa.analyse(pooled, curators, 207645263)))
    assert report["pooled_secondary"] == expected_pooled
    assert report["attempt_statuses"] == {"completed": 2, "failed": 1}
    assert report["evidence_class"] == "pilot_design_evidence_not_confirmatory"
    assert report["artifact_integrity"] == {
        "runs": len(runs),
        "violations": {"missing_ledger_event": sorted(f"r{i}" for i in range(len(runs)))},
    }
    fixed = pa.fixed_membership_differences(runs, parts, clusters["clusters"])
    assert report["fixed_membership"] == json.loads(
        json.dumps(
            {
                "members": fixed["members"],
                "n": 4,
                "analysis": pa.analyse(fixed["differences"], curators, 207645263),
            }
        )
    )
    assert report["attrition"] == json.loads(
        json.dumps(pa.attrition(runs, json.loads(schedule.read_text())))
    )
    keys = sorted(
        {(r["group"], r["category"], r["protocol"]) for r in json.loads(schedule.read_text())}
    )
    assert report["bounds"] == json.loads(json.dumps(pa.bounds(parts, keys, clusters["clusters"])))
    assert report["sizing"] == json.loads(json.dumps(pa.sizing(report["primary"]["sd"], 4)))


def test_main_seed_option_changes_the_resampling_and_default_matches_the_owner_seed(tmp_path):
    runs_dir, mapping, _ = _write_campaign(tmp_path)
    base = ["--runs", str(runs_dir), "--mapping", str(mapping)]
    reports = {}
    for name, extra in (
        ("default", []),
        ("explicit", ["--seed", "207645263"]),
        ("other", ["--seed", "1"]),
    ):
        out = tmp_path / f"{name}.json"
        pa.main([*base, "--output", str(out), *extra])
        reports[name] = json.loads(out.read_text())["primary"]
    assert reports["default"] == reports["explicit"]
    assert reports["default"]["seed"] == 207645263 and reports["other"]["seed"] == 1


def test_main_with_fewer_than_three_clusters_reports_a_note_and_no_sizing(tmp_path):
    runs_dir, mapping, _ = _write_campaign(tmp_path, clusters=("a", "b"), with_rel=False)
    out = tmp_path / "r.json"
    pa.main(["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)])
    report = json.loads(out.read_text())
    assert report["primary"] == {"n": 2, "note": "fewer than three clusters"}
    assert report["pooled_secondary"] is None
    assert report["fixed_membership"]["analysis"] is None and report["fixed_membership"]["n"] == 2
    assert "sizing" not in report and "attrition" not in report and "bounds" not in report
    assert "artifact_integrity" not in report


def test_main_requires_runs_mapping_and_output_and_documents_itself(capsys):
    full = ["--runs", "r", "--mapping", "m", "--output", "o"]
    for drop in range(0, 6, 2):
        with pytest.raises(SystemExit) as stopped:
            pa.main(full[:drop] + full[drop + 2 :])
        assert stopped.value.code == 2
    with pytest.raises(SystemExit):
        pa.main(["--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert pa.__doc__.splitlines()[0] in text
    assert "clusters: group->cluster, curators" in text
    assert "JSON list of scheduled run rows" in text


SIX = {"a": 0.30, "b": -0.05, "c": 0.12, "d": 0.45, "e": 0.08, "f": 2.0}
SIX_CURATORS = {"a": "u1", "b": "u1", "c": "u2", "d": "u2", "e": "u3", "f": "u3"}


def test_analyse_small_sample_pins_every_statistic():
    from scipy import stats

    out = pa.analyse(SIX, SIX_CURATORS, 11)
    x = np.array(sorted(SIX.values()))
    mean, sd, n = x.mean(), x.std(ddof=1), 6
    se = sd / np.sqrt(n)
    t = stats.t.ppf(0.975, n - 1)
    assert out["n"] == 6 and out["curators"] == 3 and out["seed"] == 11
    assert out["mean"] == pytest.approx(0.48333333333333334)
    assert out["sd"] == pytest.approx(sd)
    assert out["t_ci95"] == pytest.approx([mean - t * se, mean + t * se])
    assert out["t_p"] == pytest.approx(2 * stats.t.sf(abs(mean / se), n - 1))
    assert out["median"] == pytest.approx(0.21)
    assert out["outliers"] == ["f"]
    assert out["loco_range"] == pytest.approx([0.205, 0.6625])
    assert out["permutation_p"] == 0.0625  # 4 of the 2**6 sign patterns, exhaustive
    assert out["bootstrap_ci95"] == pytest.approx([0.0783333333, 1.12])
    assert out["curator_block_ci95"] == pytest.approx([0.125, 1.04])
    assert set(out) == {
        "n", "curators", "mean", "sd", "t_ci95", "t_p", "bootstrap_ci95", "curator_block_ci95",
        "loco_range", "permutation_p", "median", "outliers", "seed",
    }  # fmt: skip


def test_analyse_beyond_fifteen_clusters_uses_seeded_sign_flips():
    diffs = {f"c{i}": (i % 5) * 0.1 - 0.15 + (0.9 if i == 15 else 0) for i in range(16)}
    curators = {f"c{i}": f"u{i % 4}" for i in range(16)}
    out = pa.analyse(diffs, curators, 5)
    assert out["permutation_p"] == 0.1192 and out["outliers"] == ["c15"]
    assert out["bootstrap_ci95"] == pytest.approx([0.0, 0.2125], abs=1e-9)
    assert out["curator_block_ci95"] == pytest.approx([0.0375, 0.18125])
    assert out["loco_range"] == pytest.approx([0.05, 0.116666667])
    assert out["t_p"] == pytest.approx(0.11631913583559787)
    assert out == pa.analyse(diffs, curators, 5)
    exact = dict(list(diffs.items())[:15])
    assert pa.analyse(exact, curators, 5)["permutation_p"] in {k / 2**15 for k in range(2**15 + 1)}


def test_analyse_needs_exactly_three_clusters_and_names_the_rule():
    with pytest.raises(ValueError, match="^at least three clusters are needed$"):
        pa.analyse({"a": 1.0, "b": 2.0}, {"a": "u", "b": "v"}, 1)
    three = {"a": 0.1, "b": 0.2, "c": 0.4}
    assert pa.analyse(three, {"a": "u", "b": "v", "c": "w"}, 1)["n"] == 3


def test_analyse_with_zero_variance_reports_unit_p_value_and_no_outliers():
    flat = {"a": 0.0, "b": 0.0, "c": 0.0}
    out = pa.analyse(flat, {"a": "u", "b": "v", "c": "w"}, 1)
    assert out["t_p"] == 1.0 and out["outliers"] == [] and out["sd"] == 0.0
    assert out["t_ci95"] == [0.0, 0.0]


def test_analyse_outlier_fence_is_one_and_a_half_iqr_on_both_sides():
    diffs = {f"c{i}": v for i, v in enumerate([-3.0, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 3.0])}
    curators = {c: f"u{i % 2}" for i, c in enumerate(diffs)}
    out = pa.analyse(diffs, curators, 1)
    assert out["outliers"] == ["c0", "c7"]


def test_percentile_ci_uses_the_two_and_a_half_and_ninety_seven_and_a_half_points():
    assert pa._percentile_ci(np.arange(1001.0)) == [25.0, 975.0]


def test_sizing_pins_the_registered_planning_table():
    out = pa.sizing(0.2, 10)
    assert out["sd"] == 0.2 and out["n"] == 10 and out["n_eff"] == 7 and out["delta"] == 0.05
    assert out["upper_ratio"] == pytest.approx(2.2020661128215577)
    assert out["ratio"] == pytest.approx(2.2020661128215577)
    assert out["by_design_effect"] == [
        {"design_effect": 1.0, "clusters": 611},
        {"design_effect": 1.3, "clusters": 795},
        {"design_effect": 1.6, "clusters": 978},
        {"design_effect": 2.0, "clusters": 1222},
    ]
    grid = {(s["ratio"], s["design_effect"]): s["clusters"] for s in out["sensitivity"]}
    assert len(grid) == 12 and grid[(1.55, 1.3)] == 396 and grid[(1.4, 1.0)] == 249
    assert grid[(1.7, 2.0)] == 730
    assert set(out) == {
        "sd", "n", "n_eff", "upper_ratio", "ratio", "delta", "by_design_effect", "sensitivity",
    }  # fmt: skip


def test_sizing_floors_the_ratio_and_the_effective_sample():
    big = pa.sizing(0.2, 400)
    assert big["ratio"] == pa.RATIO_FLOOR and big["upper_ratio"] < pa.RATIO_FLOOR
    assert pa.sizing(0.2, 2)["n_eff"] == 2 and pa.sizing(0.2, 3)["n_eff"] == 2
    assert pa.sizing(0.2, 3)["n"] == 3


def _event(tmp_path, name, *, result=None, event="default", config=None):
    run = tmp_path / name
    run.mkdir()
    cfg = {"groups": ["g"], "purpose": "pilot", **(config or {})}
    (run / "result.json").write_text(
        json.dumps({"config": cfg, "config_sha256": "d1", **(result or {})})
    )
    if event == "default":
        event = {"config_sha256": "d1", "purpose": "pilot", "groups": ["g"]}
    if event is not None:
        (run / "ledger_event.json").write_text(json.dumps(event))
    return run


def test_artifact_integrity_flags_each_violation_class_separately(tmp_path):
    _event(tmp_path, "ok")
    _event(tmp_path, "nolog", event=None)
    _event(tmp_path, "digest", event={"config_sha256": "zz", "purpose": "pilot", "groups": ["g"]})
    _event(tmp_path, "purpose_cfg", config={"purpose": "exploratory"})
    _event(
        tmp_path, "purpose_evt", event={"config_sha256": "d1", "purpose": "other", "groups": ["g"]}
    )
    _event(tmp_path, "group_cfg", config={"groups": ["x"]})
    _event(
        tmp_path, "group_evt", event={"config_sha256": "d1", "purpose": "pilot", "groups": ["x"]}
    )
    _event(tmp_path, "no_groups", event={"config_sha256": "d1", "purpose": "pilot"})
    out = pa.artifact_integrity(tmp_path, {"g"}, "pilot")
    assert out == {
        "runs": 8,
        "violations": {
            "missing_ledger_event": ["nolog"],
            "digest": ["digest"],
            "purpose": ["purpose_cfg", "purpose_evt"],
            "unexposed_group": ["group_cfg", "group_evt"],
        },
    }


def test_artifact_integrity_of_clean_runs_and_ignores_directories_without_results(tmp_path):
    _event(tmp_path, "ok")
    (tmp_path / "empty").mkdir()
    assert pa.artifact_integrity(tmp_path, {"g", "h"}, "pilot") == {"runs": 1, "violations": {}}


def test_main_thresholds_are_inclusive_at_three_clusters(tmp_path):
    runs_dir, mapping, _ = _write_campaign(tmp_path, clusters=("a", "b", "c"), with_rel=False)
    out = tmp_path / "r.json"
    pa.main(["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)])
    report = json.loads(out.read_text())
    assert report["primary"]["n"] == 3 and "note" not in report["primary"]
    assert report["pooled_secondary"]["n"] == 3
    assert report["fixed_membership"]["analysis"]["n"] == 3 and "sizing" in report


def test_main_records_the_exposure_ledger_it_was_given(tmp_path):
    runs_dir, mapping, _ = _write_campaign(tmp_path)
    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"exposed_groups": [], "purpose": "other"}))
    out = tmp_path / "r.json"
    argv = ["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)]
    pa.main([*argv, "--exposure-ledger", str(ledger)])
    assert json.loads(out.read_text())["artifact_integrity"]["violations"] == {
        "missing_ledger_event": sorted(f"r{i}" for i in range(44))
    }
    for i in range(44):
        _event(runs_dir, f"e{i}", config={"groups": ["a"]})
    pa.main([*argv, "--exposure-ledger", str(ledger)])
    violations = json.loads(out.read_text())["artifact_integrity"]["violations"]
    assert violations["purpose"] and violations["unexposed_group"]


def test_participations_without_category_group_by_empty_category_and_report_members():
    runs = [
        {k: v for k, v in r.items() if k != "config"} | {"config": {**r["config"]}}
        for r in _runs_for("g", "P-TAB", 0.5, 0.2)
    ]
    for r in runs:
        del r["config"]["category"]
    (part,) = pa.participations(runs)
    assert part["category"] == "" and part["rule_members"] == 2
    assert part["ml_members"] == len(pa.ML_FAMILY)
    (empty,) = pa.participations([r for r in runs if r["config"]["detector"] in ("zscore", "iqr")])
    assert empty["ml"] is None and empty["rule"] == pytest.approx(0.5)
    (neither,) = pa.participations([runs[0]])
    assert neither["ml"] is None and neither["difference"] is None


def test_participations_split_by_seed_k_positives_and_units_scored():
    base = _runs_for("g", "P-TAB", 0.5, 0.2)
    for field in ("seed", "k", "positives", "units_scored"):
        varied = [dict(r, config=dict(r["config"])) for r in base]
        varied[0] = dict(varied[0])
        if field == "seed":
            varied[0]["config"]["seed"] = 99
        else:
            varied[0][field] = 77
        parts = pa.participations(varied)
        assert len(parts) == 1 and parts[0]["rule_members"] + parts[0]["ml_members"] == 9, field


def _no_category(runs):
    out = []
    for r in runs:
        config = {k: v for k, v in r["config"].items() if k != "category"}
        out.append({**r, "config": config})
    return out


def test_outlier_fence_uses_the_interquartile_range_of_the_cluster_differences():
    names = {f"c{i}": f"u{i % 2}" for i in range(9)}

    def outliers(top):
        diffs = {f"c{i}": float(i) for i in range(8)} | {"c8": top}
        return pa.analyse(diffs, names, 1)["outliers"]

    assert outliers(13.0) == ["c8"]  # beyond q3 + 1.5 * iqr = 12
    assert outliers(11.95) == []  # just inside it: pins the 25th percentile
    assert outliers(12.05) == ["c8"]  # just outside: pins the 75th percentile
    assert outliers(-0.0) == []


def test_participations_without_rule_members_have_no_rule_mean():
    runs = [r for r in _runs_for("g", "P-TAB", 0.5, 0.2) if r["config"]["detector"] in pa.ML_FAMILY]
    (part,) = pa.participations(runs)
    assert part["rule"] is None and part["ml"] == pytest.approx(0.2)
    assert part["complete"] is False and part["difference"] is None


def test_pairing_is_invalid_when_any_scoring_identity_field_differs():
    for field in ("k", "positives", "units_scored"):
        runs = _runs_for("g", "P-TAB", 0.5, 0.2)
        runs[0] = {**runs[0], field: 77}
        (part,) = pa.participations(runs)
        assert part["pairing_valid"] is False and part["complete"] is False, field
    runs = _runs_for("g", "P-TAB", 0.5, 0.2)
    runs[0] = {**runs[0], "config": {**runs[0]["config"], "seed": 99}}
    (part,) = pa.participations(runs)
    assert part["pairing_valid"] is False
    same = [{**r, "units_scored": 5} for r in _runs_for("g", "P-TAB", 0.5, 0.2)]
    assert pa.participations(same)[0]["pairing_valid"] is True


def test_runs_without_a_category_form_their_own_empty_category_everywhere():
    runs = _no_category(_runs_for("g", "P-TAB", 0.6, 0.2))
    parts = pa.participations(runs)
    assert [p["category"] for p in parts] == [""]
    scheduled = [
        {"group": "g", "category": "", "protocol": "P-TAB", "detector": d}
        for d in (*pa.RULE_FAMILY["P-TAB"], *pa.ML_FAMILY)
    ]
    out = pa.attrition(runs, scheduled)
    assert out["completed_runs"] == 9 and out["participations_without_result"] == []
    fixed = pa.fixed_membership_differences(runs, parts, {"g": "G"})
    assert fixed["differences"] == pytest.approx({"G": 0.4})
    assert fixed["members"] == sorted(pa.ML_FAMILY)


def test_attrition_reports_missing_participations_and_counts_each_detector():
    runs = _runs_for("a", "P-TAB", 0.5, 0.2)
    scheduled = [
        {"group": g, "category": "C2a", "protocol": "P-TAB", "detector": d}
        for g in ("a", "b")
        for d in ("zscore", "iqr", "knn")
    ]
    out = pa.attrition(runs, scheduled)
    assert out["scheduled_runs"] == 6 and out["completed_runs"] == 3
    assert out["participations_scheduled"] == 2
    assert out["participations_without_result"] == [["b", "C2a", "P-TAB"]]
    assert out["by_detector"] == {
        "iqr": {"scheduled": 2, "completed": 1},
        "knn": {"scheduled": 2, "completed": 1},
        "zscore": {"scheduled": 2, "completed": 1},
    }


def test_bounds_skip_non_primary_protocols_without_stopping_and_nan_when_nothing_remains():
    runs = _runs_for("a", "P-TAB", 0.6, 0.2)
    parts = pa.participations(runs)
    keys = [("s", "C4", "P-SEQ"), ("a", "C2a", "P-TAB"), ("b", "C2a", "P-TAB")]
    out = pa.bounds(parts, keys, {"a": "A", "b": "B", "s": "S"})
    assert out["observed_only"] == pytest.approx(0.4)
    assert out["missing_as_zero"] == pytest.approx(0.2)
    assert out["missing_as_plus_max"] == pytest.approx(0.7)
    assert out["missing_as_minus_max"] == pytest.approx(-0.3)
    empty = pa.bounds(parts, [("s", "C4", "P-SEQ")], {"s": "S"})
    assert set(empty) == {"observed_only", "missing_as_zero", "missing_as_plus_max",
                          "missing_as_minus_max"}  # fmt: skip
    assert all(np.isnan(v) for v in empty.values())
    only_missing = pa.bounds(parts, [("b", "C2a", "P-TAB")], {"b": "B"})
    assert np.isnan(only_missing["observed_only"]) and only_missing["missing_as_zero"] == 0.0


def test_cluster_differences_skip_incomplete_and_other_protocol_participations_in_any_order():
    runs = _runs_for("a", "P-TAB", 0.6, 0.2)
    runs += [r for r in _runs_for("b", "P-TAB", 0.6, 0.2) if r["config"]["detector"] != "knn"][:2]
    runs += _runs_for("c", "P-SEQ", 0.9, 0.1, category="C4")
    runs += _runs_for("d", "P-TAB", 0.5, 0.3)
    parts = pa.participations(runs)
    clusters = {"a": "A", "b": "B", "c": "C", "d": "D"}
    assert pa.cluster_differences(parts, clusters) == pytest.approx({"A": 0.4, "D": 0.2})
    assert pa.cluster_differences(parts, clusters, protocols=None) == pytest.approx(
        {"A": 0.4, "C": 0.8, "D": 0.2}
    )


def test_fixed_membership_intersects_the_ml_members_present_in_every_cell():
    runs = []
    for group, drop in (("a", "knn"), ("b", "lof"), ("c", None)):
        runs += [r for r in _runs_for(group, "P-TAB", 0.6, 0.2) if r["config"]["detector"] != drop]
    parts = pa.participations(runs)
    clusters = {"a": "A", "b": "B", "c": "C"}
    out = pa.fixed_membership_differences(runs, parts, clusters)
    assert out["members"] == sorted(set(pa.ML_FAMILY) - {"knn", "lof"})
    assert out["differences"] == pytest.approx({"A": 0.4, "B": 0.4, "C": 0.4})


def test_fixed_membership_is_empty_when_cells_share_no_ml_detector():
    runs = []
    for group, keep in (("a", "knn"), ("b", "lof")):
        runs += [
            r
            for r in _runs_for(group, "P-TAB", 0.6, 0.2)
            if r["config"]["detector"] in ("zscore", "iqr", keep)
        ]
    parts = pa.participations(runs)
    assert all(p["complete"] for p in parts)
    out = pa.fixed_membership_differences(runs, parts, {"a": "A", "b": "B"})
    assert out == {"members": [], "differences": {}}


def test_main_help_texts_and_matching_ledger_purpose_report_clean_integrity(tmp_path, capsys):
    runs_dir, mapping, _ = _write_campaign(tmp_path)
    for child in list(runs_dir.glob("r*")):
        for name in ("result.json",):
            record = json.loads((child / name).read_text())
            record["config"]["purpose"] = "pilot"
            record["config_sha256"] = "d1"
            (child / name).write_text(json.dumps(record))
        event = {"config_sha256": "d1", "purpose": "pilot", "groups": record["config"]["groups"]}
        (child / "ledger_event.json").write_text(json.dumps(event))
    ledger = tmp_path / "l.json"
    ledger.write_text(
        json.dumps({"exposed_groups": ["a", "b", "c", "d", "rel"], "purpose": "pilot"})
    )
    out = tmp_path / "r.json"
    pa.main(
        ["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)]
        + ["--exposure-ledger", str(ledger)]
    )
    integrity = json.loads(out.read_text())["artifact_integrity"]
    assert not {"purpose", "digest", "unexposed_group"} & set(integrity["violations"])
    with pytest.raises(SystemExit):
        pa.main(["--help"])
    text = capsys.readouterr().out
    assert "XX" not in text and "clusters: group->cluster, curators" in " ".join(text.split())
