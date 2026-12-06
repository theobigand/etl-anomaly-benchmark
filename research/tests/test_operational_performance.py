"""Operational performance: runtime and memory distributions, censoring, cost versus detection."""

from __future__ import annotations

import json
import shutil

import operational_performance as op
import pytest


def _config(group, protocol, detector):
    return {
        "groups": [group],
        "protocol": protocol,
        "detector": detector,
        "operator": "shift",
        "severity": 2.0,
    }


def _write_run(root, digest, *, detector, protocol, seconds, rss, units, recall, group="g1"):
    directory = root / digest
    directory.mkdir(parents=True)
    (directory / "result.json").write_text(
        json.dumps(
            {
                "status": "completed",
                "protocol": protocol,
                "recall_at_k": recall,
                "units_scored": units,
                "runtime": {"seconds": seconds, "peak_rss_mb": rss},
                "config": _config(group, protocol, detector),
            }
        )
    )


def _attempt(digest, status, *, detector, protocol, group="g1", returncode=0):
    return {
        "digest": digest,
        "status": status,
        "returncode": returncode,
        "config": _config(group, protocol, detector),
    }


@pytest.fixture
def study(tmp_path):
    root = tmp_path / "study"
    root.mkdir()
    _write_run(
        root,
        "a1",
        detector="zscore",
        protocol="P-TAB",
        seconds=1.0,
        rss=100.0,
        units=1000,
        recall=0.2,
    )
    _write_run(
        root,
        "a2",
        detector="zscore",
        protocol="P-TAB",
        seconds=3.0,
        rss=120.0,
        units=2000,
        recall=0.4,
        group="g2",
    )
    _write_run(
        root,
        "a3",
        detector="knn",
        protocol="P-TAB",
        seconds=50.0,
        rss=900.0,
        units=1000,
        recall=0.5,
    )
    attempts = [
        _attempt("a1", "completed", detector="zscore", protocol="P-TAB"),
        _attempt("a2", "completed", detector="zscore", protocol="P-TAB", group="g2"),
        _attempt("a3", "completed", detector="knn", protocol="P-TAB"),
        _attempt("t1", "timeout", detector="knn", protocol="P-TAB", returncode=-9),
        _attempt("f1", "failed", detector="knn", protocol="P-TAB", returncode=1),
    ]
    (root / "attempts.jsonl").write_text("\n".join(json.dumps(a) for a in attempts) + "\n")
    return root


def test_last_attempt_per_digest_supersedes_an_earlier_crash(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    _write_run(
        root, "d1", detector="ecod", protocol="P-TAB", seconds=2.0, rss=50.0, units=10, recall=0.1
    )
    lines = [
        _attempt("d1", "failed", detector="ecod", protocol="P-TAB", returncode=-10),
        _attempt("d1", "completed", detector="ecod", protocol="P-TAB"),
    ]
    (root / "attempts.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\n")
    rows = op.load_study(root, "s")
    assert [r["status"] for r in rows] == ["completed"]
    assert rows[0]["seconds"] == 2.0


def test_non_completed_rows_carry_no_measurement(study):
    rows = {r["digest"]: r for r in op.load_study(study, "s")}
    assert rows["t1"]["seconds"] is None and rows["t1"]["peak_rss_mb"] is None
    assert rows["f1"]["seconds"] is None and rows["f1"]["status"] == "failed"
    assert rows["a3"]["peak_rss_mb"] == 900.0


def test_summary_reports_quantiles_over_completed_runs_only(study):
    rows = op.load_study(study, "s")
    cell = op.summarise(rows, ("detector",), timeout=900.0)["zscore"]
    assert cell["n_completed"] == 2 and cell["n_timeout"] == 0 and cell["n_failed"] == 0
    assert cell["seconds"]["median"] == 2.0
    assert cell["seconds"]["q25"] == 1.5 and cell["seconds"]["q75"] == 2.5
    assert cell["seconds"]["max"] == 3.0
    assert cell["peak_rss_mb"]["median"] == 110.0


def test_timeouts_are_counted_and_bound_the_distribution_from_below(study):
    rows = op.load_study(study, "s")
    cell = op.summarise(rows, ("detector",), timeout=900.0)["knn"]
    assert cell["n_completed"] == 1 and cell["n_timeout"] == 1 and cell["n_failed"] == 1
    assert cell["timeout_fraction"] == pytest.approx(1 / 3)
    # Completed 50 s plus one censored run entered at the 900 s limit: the median is a lower bound.
    assert cell["seconds_lower_bound"]["median"] == pytest.approx(475.0)
    assert cell["seconds_lower_bound"]["censored_n"] == 1


def test_scaling_uses_rank_correlation_with_units_scored():
    rows = [
        {"status": "completed", "units_scored": units, "seconds": seconds}
        for units, seconds in ((1000, 1.0), (2000, 3.0), (3000, 9.0))
    ]
    scaling = op.scaling(rows)
    assert scaling["n"] == 3 and scaling["spearman"] == pytest.approx(1.0)


def test_scaling_refuses_a_correlation_from_fewer_than_three_runs():
    rows = [{"status": "completed", "units_scored": u, "seconds": u / 100} for u in (10, 20)]
    assert op.scaling(rows) == {"n": 2, "spearman": None, "p": None}


def test_pareto_front_keeps_only_non_dominated_detectors():
    cells = {
        "cheap": {"median_seconds": 1.0, "median_recall": 0.3},
        "dominated": {"median_seconds": 5.0, "median_recall": 0.2},
        "best": {"median_seconds": 60.0, "median_recall": 0.6},
    }
    assert op.pareto_front(cells) == ["cheap", "best"]


def test_environment_label_is_recorded_so_cross_machine_claims_are_refused():
    report = op.report([], timeout=900.0, environment="MacBook Air M4, 16 GB, serial")
    assert report["environment"] == "MacBook Air M4, 16 GB, serial"
    assert "production" in report["limitations"][0].lower()


def test_failure_reasons_come_from_the_last_stderr_line_or_the_signal(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    crash = _attempt("c1", "failed", detector="ecod", protocol="P-TAB", returncode=-10)
    error = _attempt("e1", "failed", detector="knn", protocol="P-TS", returncode=1)
    error["stderr"] = "Traceback\n  File x\nTypeError: Invalid value for dtype int64\n"
    (root / "attempts.jsonl").write_text(json.dumps(crash) + "\n" + json.dumps(error) + "\n")
    reasons = {r["digest"]: r["reason"] for r in op.load_study(root, "s")}
    assert reasons["c1"] == "signal 10"
    assert reasons["e1"] == "TypeError: Invalid value for dtype int64"


def test_report_separates_studies_so_remediation_never_replaces_the_original_denominator(study):
    rows = op.load_study(study, "e1") + op.load_study(study, "e1b")
    out = op.report(rows, timeout=900.0, environment="x")
    assert out["by_study"]["e1"]["n_attempts"] == out["by_study"]["e1b"]["n_attempts"] == 5
    assert out["failure_reasons"]["e1"]["timeout"] == 1


def test_a_loaded_row_carries_every_field_of_its_run(study):
    row = {r["digest"]: r for r in op.load_study(study, "s")}["a1"]
    assert row == {
        "study": "s",
        "digest": "a1",
        "status": "completed",
        "returncode": 0,
        "reason": None,
        "protocol": "P-TAB",
        "detector": "zscore",
        "family": "rule",
        "group": "g1",
        "operator": "shift",
        "severity": 2.0,
        "units_scored": 1000,
        "recall_at_k": 0.2,
        "seconds": 1.0,
        "peak_rss_mb": 100.0,
        "units_estimated": None,
        "size_bucket": "<10000",
    }


def test_a_completed_attempt_without_its_artifact_is_not_counted_as_completed(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    line = _attempt("m1", "completed", detector="zscore", protocol="P-TAB")
    (root / "attempts.jsonl").write_text(json.dumps(line) + "\n\n")
    (row,) = op.load_study(root, "s")
    assert row["status"] == "missing_artifact" and row["seconds"] is None
    assert row["units_scored"] is None and row["size_bucket"] is None


def test_a_run_is_matched_to_its_artifact_by_the_whole_configuration(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    _write_run(
        root, "r1", detector="zscore", protocol="P-TAB", seconds=1.0, rss=10.0, units=5, recall=0.1
    )
    other = _attempt("x1", "completed", detector="zscore", protocol="P-TAB")
    other["config"]["severity"] = 8.0
    (root / "attempts.jsonl").write_text(json.dumps(other) + "\n")
    (row,) = op.load_study(root, "s")
    assert row["status"] == "missing_artifact"


@pytest.mark.parametrize(
    ("protocol", "detector", "family"),
    [
        ("P-SEQ", "rule_baseline", "rule"),
        ("P-SEQ", "iforest", "ml"),
        ("P-TAB", "zscore", "rule"),
        ("P-TAB", "rule_baseline", "ml"),
        ("P-UNKNOWN", "zscore", "ml"),
    ],
)
def test_family_follows_the_registered_rule_family_of_the_protocol(protocol, detector, family):
    assert op._family(protocol, detector) == family


@pytest.mark.parametrize(
    ("units", "bucket"),
    [
        (None, None),
        (0, "<1000"),
        (999, "<1000"),
        (1000, "<10000"),
        (9999, "<10000"),
        (10000, "<100000"),
        (99999, "<100000"),
        (100000, ">=100000"),
    ],
)
def test_size_buckets_split_at_powers_of_ten(units, bucket):
    assert op._size_bucket(units) == bucket


def test_reasons_distinguish_completion_timeout_error_text_signal_and_exit_code():
    assert op._reason({"status": "completed"}) is None
    assert op._reason({"status": "timeout"}) == "timeout"
    assert op._reason({"status": "failed", "stderr": "a\nb\n\n"}) == "b"
    assert op._reason({"status": "failed", "stderr": "  padded  \n"}) == "padded"
    assert op._reason({"status": "failed", "stderr": "x" * 300}) == "x" * 120
    assert op._reason({"status": "failed", "returncode": -9}) == "signal 9"
    assert op._reason({"status": "failed", "returncode": 1}) == "exit 1"
    assert op._reason({"status": "failed", "returncode": 0}) == "exit 0"
    assert op._reason({"status": "failed", "stderr": "", "returncode": 2}) == "exit 2"
    assert op._reason({"status": "failed", "stderr": None, "returncode": 3}) == "exit 3"


def test_config_key_is_independent_of_key_order():
    assert op._config_key({"b": 1, "a": [2]}) == '{"a": [2], "b": 1}'


def test_distribution_statistics_and_empty_input():
    assert op._distribution([]) is None
    assert op._distribution([4.0, 1.0, 3.0, 2.0]) == {
        "median": 2.5,
        "q25": 1.75,
        "q75": 3.25,
        "iqr": 1.5,
        "min": 1.0,
        "max": 4.0,
    }


def test_cell_fractions_recall_and_dimension_keys(study):
    rows = op.load_study(study, "s")
    cells = op.summarise(rows, ("protocol", "detector"), timeout=900.0)
    assert sorted(cells) == ["P-TAB|knn", "P-TAB|zscore"]
    knn, zscore = cells["P-TAB|knn"], cells["P-TAB|zscore"]
    assert knn["n_attempts"] == 3
    assert knn["success_fraction"] == pytest.approx(1 / 3)
    assert knn["median_recall"] == 0.5 and zscore["median_recall"] == pytest.approx(0.3)
    assert zscore["success_fraction"] == 1.0 and zscore["timeout_fraction"] == 0.0
    assert zscore["seconds_lower_bound"]["censored_n"] == 0
    assert zscore["seconds_lower_bound"]["median"] == 2.0
    assert knn["peak_rss_mb"]["max"] == 900.0 and knn["seconds"]["median"] == 50.0


def test_a_cell_without_completed_runs_reports_no_distribution_and_a_lower_bound(study):
    rows = [r for r in op.load_study(study, "s") if r["digest"] == "t1"]
    (cell,) = op.summarise(rows, ("detector",), timeout=900.0).values()
    assert cell["seconds"] is None and cell["peak_rss_mb"] is None
    assert cell["median_recall"] is None and cell["success_fraction"] == 0.0
    assert cell["seconds_lower_bound"]["median"] == 900.0


def test_scaling_ignores_unfinished_runs_and_constant_sizes():
    done = {"status": "completed", "units_scored": 5, "seconds": 1.0}
    rows = [done, {**done, "seconds": 2.0}, {**done, "seconds": 3.0}]
    assert op.scaling(rows) == {"n": 3, "spearman": None, "p": None}
    mixed = [
        {"status": "completed", "units_scored": u, "seconds": s}
        for u, s in ((1, 3.0), (2, 2.0), (3, 1.0))
    ] + [{"status": "timeout", "units_scored": None, "seconds": None}]
    result = op.scaling(mixed)
    assert result["n"] == 3 and result["spearman"] == pytest.approx(-1.0)
    assert result["p"] == pytest.approx(0.0, abs=1e-9)


def test_pareto_front_breaks_ties_in_favour_of_the_cheaper_equal_recall_detector():
    cells = {
        "b": {"median_seconds": 2.0, "median_recall": 0.5},
        "a": {"median_seconds": 1.0, "median_recall": 0.5},
        "c": {"median_seconds": 1.0, "median_recall": 0.4},
    }
    assert op.pareto_front(cells) == ["a"]
    assert op.pareto_front({}) == []


def test_report_structure_counts_and_front_on_the_fixture(study):
    rows = op.load_study(study, "s")
    out = op.report(rows, timeout=900.0, environment="env")
    assert out["environment"] == "env" and out["timeout_seconds"] == 900.0
    assert out["attempts"] == 5 and len(out["limitations"]) == 5
    assert [k for k in out["limitations"] if "lower bounds" in k]
    assert out["by_study"]["s"]["n_attempts"] == 5
    assert sorted(out["by_study_detector"]) == ["s|knn", "s|zscore"]
    assert out["by_family"]["rule"]["n_attempts"] == 2
    assert out["by_family"]["ml"]["n_timeout"] == 1 and out["by_family"]["ml"]["n_failed"] == 1
    assert out["by_protocol"]["P-TAB"]["n_attempts"] == 5
    assert list(out["by_operator"]) == ["P-TAB|shift"]
    assert list(out["by_severity"]) == ["P-TAB|shift|2.0"]
    assert list(out["by_size"]) == ["<10000"] and out["by_size"]["<10000"]["n_attempts"] == 5
    assert out["failure_reasons"] == {"s": {"timeout": 1, "exit 1": 1}}
    assert out["scaling_by_detector"]["zscore"]["n"] == 2
    assert out["scaling_by_detector"]["knn"]["n"] == 1
    assert out["pareto_front_by_protocol"] == {"P-TAB": ["zscore", "knn"]}
    assert sorted(out["by_protocol_detector"]) == ["P-TAB|knn", "P-TAB|zscore"]


def test_a_protocol_without_any_completed_run_has_an_empty_front():
    row = {
        "study": "s", "digest": "t", "status": "timeout", "returncode": -9, "reason": "timeout",
        "protocol": "P-NEST", "detector": "knn", "family": "ml", "group": "g", "operator": "o",
        "severity": 1.0, "units_scored": None, "recall_at_k": None, "seconds": None,
        "peak_rss_mb": None, "size_bucket": None,
    }  # fmt: skip
    out = op.report([row], timeout=900.0, environment="x")
    assert out["pareto_front_by_protocol"] == {"P-NEST": []}
    assert out["by_size"] == {}


def test_command_line_writes_the_report_for_every_study(study, tmp_path):
    target = tmp_path / "out.json"
    code = op.main(
        ["--study", f"a={study}", "--study", f"b={study}", "--output", str(target),
         "--environment", "env", "--timeout", "100"]
    )  # fmt: skip
    written = json.loads(target.read_text())
    assert code == 0 and written["attempts"] == 10 and written["environment"] == "env"
    assert written["timeout_seconds"] == 100.0
    assert written["by_detector"]["knn"]["seconds_lower_bound"]["median"] == 75.0
    assert sorted(written["by_study"]) == ["a", "b"]
    assert target.read_text().endswith("}\n")


def test_every_section_of_the_report_bounds_its_cells_with_the_registered_timeout(study):
    rows = op.load_study(study, "s")
    out = op.report(rows, timeout=900.0, environment="env")

    def bound(section, key):
        return out[section][key]["seconds_lower_bound"]

    # Detector knn: completed 50 s plus one run censored at the limit.
    assert bound("by_study_detector", "s|knn")["median"] == 475.0
    assert bound("by_protocol_detector", "P-TAB|knn")["median"] == 475.0
    assert bound("by_family", "ml")["median"] == 475.0
    # Whole protocol: completed 1, 3, 50 and one censored run.
    for section, key in (
        ("by_study", "s"),
        ("by_protocol", "P-TAB"),
        ("by_operator", "P-TAB|shift"),
        ("by_severity", "P-TAB|shift|2.0"),
    ):
        assert bound(section, key)["median"] == 26.5, section
        assert bound(section, key)["censored_n"] == 1, section


def test_rank_correlation_needs_three_runs_but_only_two_distinct_sizes():
    rows = [
        {"status": "completed", "units_scored": u, "seconds": s}
        for u, s in ((10, 1.0), (10, 2.0), (20, 3.0))
    ]
    result = op.scaling(rows)
    assert result["n"] == 3 and result["spearman"] == pytest.approx(0.866, abs=1e-3)


def test_the_same_failure_reason_is_counted_once_per_run():
    def row(digest, reason):
        return {"study": "s", "reason": reason, "digest": digest}

    counts = op._failure_reasons(
        [row("1", "boom"), row("2", "boom"), row("3", None), row("4", "x")]
    )
    assert counts == {"s": {"boom": 2, "x": 1}}


@pytest.mark.parametrize("missing", ["--study", "--output", "--environment"])
def test_command_line_requires_study_output_and_environment(study, tmp_path, missing):
    arguments = {
        "--study": f"a={study}",
        "--output": str(tmp_path / "o.json"),
        "--environment": "env",
    }
    del arguments[missing]
    argv = [item for pair in arguments.items() for item in pair]
    with pytest.raises(SystemExit) as raised:
        op.main(argv)
    assert raised.value.code == 2


def test_command_line_defaults_to_the_registered_fifteen_minute_timeout(study, tmp_path):
    target = tmp_path / "o.json"
    op.main(["--study", f"a={study}", "--output", str(target), "--environment", "env"])
    assert json.loads(target.read_text())["timeout_seconds"] == 900.0


def test_command_line_splits_the_study_name_at_the_first_equals_sign(study, tmp_path):
    target = tmp_path / "o.json"
    folder = tmp_path / "x=y"
    shutil.copytree(study, folder)
    op.main(["--study", f"name={folder}", "--output", str(target), "--environment", "e"])
    assert list(json.loads(target.read_text())["by_study"]) == ["name"]


def test_command_line_output_is_sorted_and_indented_by_one_space(study, tmp_path):
    target = tmp_path / "o.json"
    op.main(["--study", f"a={study}", "--output", str(target), "--environment", "env"])
    text = target.read_text()
    assert text.startswith('{\n "attempts": 5,\n "by_detector": {')
    assert '\n  "knn": {' in text


def test_command_line_help_documents_the_study_argument_and_purpose(capsys):
    with pytest.raises(SystemExit) as raised:
        op.main(["--help"])
    assert raised.value.code == 0
    text = capsys.readouterr().out
    assert "--study NAME=DIR" in text
    assert "Operational performance of campaign runs" in text


def test_a_cell_made_only_of_failed_runs_reports_counts_and_no_measurement(study):
    rows = [r for r in op.load_study(study, "s") if r["digest"] == "f1"]
    (cell,) = op.summarise(rows, ("detector",), timeout=900.0).values()
    assert (cell["n_attempts"], cell["n_completed"], cell["n_timeout"]) == (1, 0, 0)
    assert cell["n_failed"] == 1 and cell["n_missing_artifact"] == 0
    assert cell["seconds"] is None and cell["seconds_lower_bound"] is None
    assert cell["median_recall"] is None and cell["success_fraction"] == 0.0


def test_a_missing_artifact_is_its_own_outcome_and_keeps_the_ledger_balanced(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    lines = [
        _attempt("m1", "completed", detector="zscore", protocol="P-TAB"),
        _attempt("f1", "failed", detector="zscore", protocol="P-TAB", returncode=1),
    ]
    (root / "attempts.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\n")
    rows = op.load_study(root, "s")
    assert {r["digest"]: r["reason"] for r in rows}["m1"] == "missing_artifact"
    out = op.report(rows, timeout=900.0, environment="env")
    cell = out["by_study"]["s"]
    assert cell["n_missing_artifact"] == 1 and cell["n_failed"] == 1
    assert (
        cell["n_completed"] + cell["n_timeout"] + cell["n_failed"] + cell["n_missing_artifact"]
        == cell["n_attempts"]
    )
    assert out["failure_reasons"]["s"]["missing_artifact"] == 1
    assert sum(out["failure_reasons"]["s"].values()) == 2


def test_an_unfinished_run_is_sized_from_completed_siblings_of_its_own_configuration(study):
    rows = {r["digest"]: r for r in op.load_study(study, "s")}
    assert rows["t1"]["units_scored"] is None and rows["t1"]["units_estimated"] == 1000
    assert rows["t1"]["size_bucket"] == "<10000" and rows["f1"]["size_bucket"] == "<10000"
    assert rows["a1"]["units_estimated"] is None


def test_siblings_with_conflicting_sizes_leave_the_run_unsized(study):
    _write_run(
        study,
        "a9",
        detector="iqr",
        protocol="P-TAB",
        seconds=1.0,
        rss=1.0,
        units=5000,
        recall=0.1,
    )
    line = _attempt("a9", "completed", detector="iqr", protocol="P-TAB")
    with (study / "attempts.jsonl").open("a") as handle:
        handle.write(json.dumps(line) + "\n")
    rows = {r["digest"]: r for r in op.load_study(study, "s")}
    assert rows["t1"]["units_estimated"] is None and rows["t1"]["size_bucket"] is None


def test_size_cells_count_timeouts_and_bound_them_instead_of_dropping_them(study):
    out = op.report(op.load_study(study, "s"), timeout=900.0, environment="env")
    cell = out["by_size"]["<10000"]
    assert cell["n_timeout"] == 1 and cell["seconds_lower_bound"]["censored_n"] == 1
    assert out["size_coverage"] == {"sized": 5, "unsized": 0}


def test_scaling_lower_bound_includes_timeouts_at_the_limit_and_says_so():
    done = [
        {"status": "completed", "units_scored": u, "units_estimated": None, "seconds": s}
        for u, s in ((1, 1.0), (2, 2.0), (3, 3.0))
    ]
    late = {"status": "timeout", "units_scored": None, "units_estimated": 4, "seconds": None}
    result = op.scaling_lower_bound(done + [late], timeout=900.0)
    assert result["n"] == 4 and result["n_censored"] == 1
    assert result["spearman"] == pytest.approx(1.0)
    assert "lower bound" in result["population"]
    assert op.scaling_lower_bound(done, timeout=900.0)["n_censored"] == 0


def test_the_pareto_front_cannot_rank_a_detector_cheap_that_times_out():
    rows = []
    for index in range(2):
        rows.append(_row("fast", "completed", 1.0, 0.6, index))
        rows.append(_row("slow", "completed", 0.5, 0.5, index))
    rows += [_row("slow", "timeout", None, None, 9)] * 3
    front = op.report(rows, timeout=900.0, environment="env")["pareto_front_by_protocol"]
    assert front["P-TAB"] == ["fast"]


def _row(detector, status, seconds, recall, index):
    return {
        "study": "s",
        "digest": f"{detector}{index}",
        "status": status,
        "reason": None if status == "completed" else status,
        "protocol": "P-TAB",
        "detector": detector,
        "family": "ml",
        "group": "g",
        "operator": "shift",
        "severity": 1.0,
        "units_scored": 100 if status == "completed" else None,
        "units_estimated": None,
        "recall_at_k": recall,
        "seconds": seconds,
        "peak_rss_mb": 1.0 if status == "completed" else None,
        "size_bucket": "<1000",
    }


def _point(status, units, seconds=None, estimated=None):
    return {
        "status": status,
        "units_scored": units,
        "units_estimated": estimated,
        "seconds": seconds,
    }


def test_scaling_lower_bound_reports_no_correlation_without_enough_points_or_sizes():
    empty = op.scaling_lower_bound([], timeout=900.0)
    assert (empty["n"], empty["n_censored"]) == (0, 0)
    assert empty["spearman"] is None and empty["p"] is None
    two = [_point("completed", 1, 1.0), _point("completed", 2, 2.0)]
    assert op.scaling_lower_bound(two, timeout=900.0)["spearman"] is None
    constant = [_point("completed", 5, s) for s in (1.0, 2.0, 3.0)]
    assert op.scaling_lower_bound(constant, timeout=900.0)["spearman"] is None


def test_scaling_lower_bound_correlates_from_three_points_and_two_sizes():
    three = [_point("completed", u, s) for u, s in ((1, 1.0), (1, 2.0), (2, 3.0))]
    result = op.scaling_lower_bound(three, timeout=900.0)
    assert result["n"] == 3 and isinstance(result["spearman"], float)
    assert isinstance(result["p"], float) and 0.0 <= result["p"] <= 1.0
    assert "lower bound" in result["population"]


def test_scaling_lower_bound_ignores_a_timeout_without_a_size():
    rows = [_point("completed", u, float(u)) for u in (1, 2, 3)] + [_point("timeout", None)]
    result = op.scaling_lower_bound(rows, timeout=900.0)
    assert (result["n"], result["n_censored"]) == (3, 0)


def test_report_bounds_timeouts_in_size_cells_and_scaling_with_the_registered_limit(study):
    out = op.report(op.load_study(study, "s"), timeout=900.0, environment="env")
    assert out["by_size"]["<10000"]["seconds_lower_bound"]["median"] == 26.5
    knn = out["scaling_by_detector_lower_bound"]["knn"]
    assert (knn["n"], knn["n_censored"]) == (2, 1)
    zscore = out["scaling_by_detector_lower_bound"]["zscore"]
    assert (zscore["n"], zscore["n_censored"]) == (2, 0)


def test_report_correlates_timeouts_at_the_limit_per_detector():
    rows = [
        {**_row("d", "completed", float(u), 0.5, u), "units_scored": u, "units_estimated": None}
        for u in (1, 2, 3)
    ]
    late = {**_row("d", "timeout", None, None, 9), "units_estimated": 4}
    other = {**_row("o", "completed", 1.0, 0.5, 0), "units_scored": 1, "units_estimated": None}
    out = op.report([*rows, late, other], timeout=900.0, environment="env")
    cell = out["scaling_by_detector_lower_bound"]["d"]
    assert (cell["n"], cell["n_censored"]) == (4, 1) and cell["spearman"] == pytest.approx(1.0)
    assert out["scaling_by_detector_lower_bound"]["o"]["n"] == 1


def test_size_coverage_counts_each_unsized_attempt_once():
    sized = _row("d", "completed", 1.0, 0.5, 1)
    unsized = {**_row("d", "failed", None, None, 2), "size_bucket": None}
    out = op.report([sized, unsized], timeout=900.0, environment="env")
    assert out["size_coverage"] == {"sized": 1, "unsized": 1}
