"""Campaign analysis: arm-wise cluster contrasts, severity curves and rule/ML complementarity."""

from __future__ import annotations

import json

import campaign_analysis as ca
import pilot_analysis as pa
import pytest


def _run(group, detector, recall, *, operator="scale", severity=3.0, alerts=(), truth=("a", "b")):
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
        "alerts": list(alerts),
        "truth": list(truth),
    }


def _cell(group, rule, ml, **kw):
    runs = [_run(group, d, rule, **kw) for d in pa.RULE_FAMILY["P-TAB"]]
    return runs + [_run(group, d, ml, **kw) for d in pa.ML_FAMILY]


def test_arms_are_separated_and_each_gets_a_cluster_level_contrast():
    runs = []
    for group, (r1, m1, r2, m2) in {
        "g1": (0.5, 0.2, 0.9, 0.9),
        "g2": (0.4, 0.1, 1.0, 0.8),
        "g3": (0.6, 0.3, 0.7, 0.7),
    }.items():
        runs += _cell(group, r1, m1, severity=3.0)
        runs += _cell(group, r2, m2, severity=30.0)
    clusters = {g: g for g in ("g1", "g2", "g3")}
    curators = {g: "u" + g for g in clusters}
    report = ca.arm_reports(runs, clusters, curators, seed=0)
    low = report[("P-TAB", "scale", 3.0, "pooled")]
    high = report[("P-TAB", "scale", 30.0, "pooled")]
    assert low["differences"] == pytest.approx({"g1": 0.3, "g2": 0.3, "g3": 0.3})
    assert low["analysis"]["mean"] == pytest.approx(0.3)
    assert high["differences"] == pytest.approx({"g1": 0.0, "g2": 0.2, "g3": 0.0})


def test_severity_curve_reports_mean_recall_per_detector_and_severity():
    runs = _cell("g1", 0.5, 0.2, severity=3.0) + _cell("g1", 0.9, 0.6, severity=30.0)
    curve = ca.severity_curve(runs)
    assert curve[("P-TAB", "scale", "pooled")]["zscore"] == {3.0: 0.5, 30.0: 0.9}
    assert curve[("P-TAB", "scale", "pooled")]["lof"] == {3.0: 0.2, 30.0: 0.6}


def test_complementarity_counts_positives_found_by_rules_only_ml_only_both_or_neither():
    runs = [
        _run("g1", "zscore", 0.5, alerts=["a", "x"]),
        _run("g1", "iqr", 0.5, alerts=["a", "x"]),
        *[_run("g1", d, 0.5, alerts=["b", "y"]) for d in pa.ML_FAMILY],
    ]
    shares = ca.complementarity(runs)[("g1", "P-TAB", "scale", 3.0, "pooled")]
    assert shares == {"rule_only": 0.5, "ml_only": 0.5, "both": 0.0, "neither": 0.0}


def test_complementarity_with_overlap_and_misses():
    runs = [
        _run("g1", "zscore", 0.5, alerts=["a"]),
        _run("g1", "iqr", 0.5, alerts=["a"]),
        *[_run("g1", d, 0.0, alerts=["a"]) for d in pa.ML_FAMILY],
    ]
    shares = ca.complementarity(runs)[("g1", "P-TAB", "scale", 3.0, "pooled")]
    assert shares == {"rule_only": 0.0, "ml_only": 0.0, "both": 0.5, "neither": 0.5}


def test_arm_of_defaults_to_the_registered_unscaled_arm_and_keeps_given_values():
    bare = {"config": {"protocol": "P-TS"}}
    assert ca.arm_of(bare) == ("P-TS", "registered", 0.0, "pooled")
    given = {
        "config": {
            "protocol": "P-TAB",
            "operator": "shift",
            "severity": 2,
            "preprocessing": "series_scaled",
        }
    }
    arm = ca.arm_of(given)
    assert arm == ("P-TAB", "shift", 2.0, "series_scaled") and isinstance(arm[2], float)


def _bare(run):
    config = {
        k: v for k, v in run["config"].items() if k not in ("operator", "severity", "preprocessing")
    }
    return {**run, "config": config}


def test_arm_reports_keep_only_their_own_protocol_and_report_every_field():
    runs = []
    for group, (r, m) in {"g1": (0.5, 0.2), "g2": (0.6, 0.2), "g3": (0.4, 0.2)}.items():
        runs += [_bare(x) for x in _cell(group, r, m)]
    other = [
        {
            **_bare(x),
            "protocol": "P-TS",
            "config": {
                **_bare(x)["config"],
                "protocol": "P-TS",
                "detector": x["config"]["detector"],
            },
        }
        for x in _cell("g1", 0.9, 0.1)
        if x["config"]["detector"] in ("zscore", "iqr", *pa.ML_FAMILY)
    ]
    clusters = {"g1": "A", "g2": "B", "g3": "C"}
    curators = {"A": "u", "B": "v", "C": "w"}
    report = ca.arm_reports(runs + other, clusters, curators, seed=3)
    arm = report[("P-TAB", "registered", 0.0, "pooled")]
    assert set(arm) == {
        "n_clusters",
        "differences",
        "analysis",
        "fixed_members",
        "fixed_differences",
    }
    assert arm["n_clusters"] == 3
    assert arm["differences"] == pytest.approx({"A": 0.3, "B": 0.4, "C": 0.2})
    assert arm["analysis"] == pa.analyse(arm["differences"], curators, 3)
    assert arm["fixed_members"] == sorted(pa.ML_FAMILY)
    assert arm["fixed_differences"] == pytest.approx(arm["differences"])
    ts = report[("P-TS", "registered", 0.0, "pooled")]
    assert ts["n_clusters"] == 1 and ts["analysis"] is None
    assert ts["differences"] == pytest.approx({"A": 0.8})


def test_arm_with_fewer_than_three_clusters_has_no_inference():
    runs = _cell("g1", 0.5, 0.2) + _cell("g2", 0.7, 0.2)
    report = ca.arm_reports(runs, {"g1": "A", "g2": "B"}, {"A": "u", "B": "v"}, seed=1)
    (arm,) = report.values()
    assert arm["n_clusters"] == 2 and arm["analysis"] is None
    three = runs + _cell("g3", 0.6, 0.2)
    (arm,) = ca.arm_reports(
        three, {"g1": "A", "g2": "B", "g3": "C"}, {"A": "u", "B": "v", "C": "w"}, seed=1
    ).values()
    assert arm["analysis"]["n"] == 3


def test_complementarity_skips_participations_it_cannot_score_and_keeps_going():
    both = _run("full", "zscore", 1.0, alerts=("a", "b"))
    cells = [both]
    cells += [_run("full", "iforest", 1.0, alerts=("a",))]
    cells += [_run("rules_only", "zscore", 1.0, alerts=("a",))]
    cells += [_run("ml_only", "iforest", 1.0, alerts=("a",))]
    cells += [_run("no_truth", "zscore", 1.0, truth=()), _run("no_truth", "iforest", 1.0, truth=())]
    cells += [_run("last", "zscore", 1.0, alerts=("a",)), _run("last", "hbos", 1.0, alerts=("b",))]
    out = ca.complementarity(cells)
    assert sorted(k[0] for k in out) == ["full", "last"]
    full = out[("full", "P-TAB", "scale", 3.0, "pooled")]
    assert full == {"rule_only": 0.5, "ml_only": 0.0, "both": 0.5, "neither": 0.0}
    last = out[("last", "P-TAB", "scale", 3.0, "pooled")]
    assert last == {"rule_only": 0.5, "ml_only": 0.5, "both": 0.0, "neither": 0.0}


def test_complementarity_needs_both_families_even_with_positives():
    rules = [_run("g", "zscore", 1.0, alerts=("a",)), _run("g", "iqr", 1.0, alerts=("b",))]
    assert ca.complementarity(rules) == {}
    ml = [_run("g", "iforest", 1.0, alerts=("a",))]
    assert ca.complementarity(ml) == {}


def _write_run(directory, name, run, *, status="completed", with_truth=True):
    d = directory / name
    d.mkdir(parents=True)
    record = {k: v for k, v in run.items() if k not in ("alerts", "truth")}
    (d / "result.json").write_text(json.dumps({**record, "status": status}))
    if with_truth:
        (d / "ground_truth.json").write_text(
            json.dumps({"alerts": run["alerts"], "truth": run["truth"]})
        )


def test_load_runs_reads_completed_runs_with_their_ground_truth_in_name_order(tmp_path):
    _write_run(tmp_path, "b", _run("gb", "zscore", 0.5, alerts=("a",)))
    _write_run(tmp_path, "a", _run("ga", "zscore", 0.5, alerts=("b",)))
    _write_run(tmp_path, "c", _run("gc", "zscore", 0.5), status="failed", with_truth=False)
    runs = ca.load_runs(tmp_path)
    assert [r["config"]["groups"] for r in runs] == [["ga"], ["gb"]]
    assert runs[0]["alerts"] == ["b"] and runs[0]["truth"] == ["a", "b"]


def test_main_writes_the_exact_exploratory_report(tmp_path, capsys):
    runs_dir = tmp_path / "runs"
    n = 0
    for group, (r, m) in {"g1": (0.5, 0.2), "g2": (0.6, 0.2), "g3": (0.4, 0.2)}.items():
        for run in _cell(group, r, m, alerts=("a",)):
            _write_run(runs_dir, f"r{n:03d}", run)
            n += 1
    mapping = tmp_path / "m.json"
    mapping.write_text(
        json.dumps(
            {
                "clusters": {"g1": "A", "g2": "B", "g3": "C"},
                "curators": {"A": "u", "B": "v", "C": "w"},
            }
        )
    )
    out = tmp_path / "report.json"
    argv = ["--runs", str(runs_dir), "--mapping", str(mapping), "--output", str(out)]
    assert ca.main(argv) == 0
    text = out.read_text()
    report = json.loads(text)
    assert text == json.dumps(report, indent=1, sort_keys=True) + "\n"
    assert set(report) == {
        "evidence_class", "completed_runs", "arms", "severity_curve", "complementarity_mean_by_arm"
    }  # fmt: skip
    assert report["evidence_class"] == "exploratory_not_confirmatory"
    assert report["completed_runs"] == 27
    (name,) = report["arms"]
    assert name == "P-TAB|scale|3.0|pooled"
    expected = ca.arm_reports(
        ca.load_runs(runs_dir),
        {"g1": "A", "g2": "B", "g3": "C"},
        {"A": "u", "B": "v", "C": "w"},
        207645263,
    )[("P-TAB", "scale", 3.0, "pooled")]
    assert report["arms"][name] == json.loads(json.dumps(expected))
    assert list(report["severity_curve"]) == ["P-TAB|scale|pooled"]
    assert report["severity_curve"]["P-TAB|scale|pooled"]["zscore"] == {"3.0": 0.5}
    mean = report["complementarity_mean_by_arm"][name]
    assert set(mean) == {"rule_only", "ml_only", "both", "neither"}
    assert sum(mean.values()) == pytest.approx(1.0)
    assert ca.main([*argv, "--seed", "5"]) == 0
    other = json.loads(out.read_text())["arms"][name]["analysis"]["seed"]
    assert other == 5


def test_main_requires_its_paths_and_documents_itself(capsys):
    full = ["--runs", "r", "--mapping", "m", "--output", "o"]
    for drop in range(0, 6, 2):
        with pytest.raises(SystemExit) as stopped:
            ca.main(full[:drop] + full[drop + 2 :])
        assert stopped.value.code == 2
    with pytest.raises(SystemExit):
        ca.main(["--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert ca.__doc__.splitlines()[0] in text and "XX" not in text
