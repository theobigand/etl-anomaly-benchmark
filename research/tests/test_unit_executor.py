"""Tests for the unit execution lifecycle (synthetic end to end, authorization, artifacts)."""

from __future__ import annotations

import contextlib
import json
import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures as of  # noqa: E402
import protocol_engine as pe  # noqa: E402
import unit_executor as ex  # noqa: E402

ARTIFACTS = {"result.json", "scores.csv", "ground_truth.json", "config.json", "ledger_event.json"}


@pytest.fixture(autouse=True)
def _plumbing_floors(monkeypatch):
    """Plumbing tests use tiny fixtures; floors are tested in test_registered_fault_rule."""
    monkeypatch.setattr(pe, "MIN_TEST_UNITS", 1)
    monkeypatch.setattr(pe, "MIN_ALERTS", 1)
    monkeypatch.setattr(pe, "MIN_POSITIVES", 1)
    monkeypatch.setattr(pe, "SCOPE_PATH", pe.SCOPE_PATH.with_name("absent_scope.json"))
    monkeypatch.setattr(ex, "REAL_BUDGET", 0.15)


def cfg(protocol: str, detector: str = "rule_baseline", **kw) -> ex.ExecutionConfig:
    if kw.get("mode") == "real":
        kw.setdefault("faults", 0)
        kw.setdefault("budget", ex.REAL_BUDGET)
    return ex.ExecutionConfig(protocol=protocol, detector=detector, **kw)


@pytest.mark.parametrize(
    ("protocol", "detector"),
    [
        ("P-TAB", "rule_baseline"),
        ("P-TAB", "zscore"),
        ("P-TS", "zscore"),
        ("P-SEQ", "rule_baseline"),
        ("P-REL", "rule_baseline"),
        ("P-NEST", "rule_baseline"),
        ("P-NEST", "iforest"),
    ],
)
def test_synthetic_run_completes_and_persists_every_artifact(tmp_path, protocol, detector):
    result = ex.execute(cfg(protocol, detector), output=tmp_path)
    run_dir = tmp_path / ex.ExecutionConfig(protocol=protocol, detector=detector).digest()[:16]
    assert {p.name for p in run_dir.iterdir()} == ARTIFACTS
    assert result["status"] == "completed" and result["scientific"] is False
    assert result["evidence_class"] == "synthetic_software_validation"
    assert result["positives"] == 2 and 0 <= result["recall_at_k"] <= 1
    assert result["runtime"]["seconds"] >= 0 and result["runtime"]["peak_rss_mb"] > 0
    truth = json.loads((run_dir / "ground_truth.json").read_text())["truth"]
    assert len(truth) == 2
    assert json.loads((run_dir / "ledger_event.json").read_text())["scientific"] is False


def test_completed_run_is_resumed_not_recomputed(tmp_path):
    first = ex.execute(cfg("P-TAB"), output=tmp_path)
    again = ex.execute(cfg("P-TAB"), output=tmp_path)
    assert "resumed" not in first and again["resumed"] is True
    assert again["recall_at_k"] == first["recall_at_k"]


def test_different_configuration_gets_a_different_run_directory(tmp_path):
    ex.execute(cfg("P-TAB", seed=1), output=tmp_path)
    ex.execute(cfg("P-TAB", seed=2), output=tmp_path)
    assert len(list(tmp_path.iterdir())) == 2


@pytest.mark.parametrize(
    ("config", "error"),
    [
        (cfg("P-TS", "rule_baseline"), of.InapplicableFailure),
        (cfg("P-TAB", "no-such-detector"), of.InapplicableFailure),
        (cfg("P-NOPE"), of.InapplicableFailure),
        (cfg("P-TAB", faults=0), of.DataQualityFailure),
        (cfg("P-TAB", budget=0.0), ValueError),
        (cfg("P-TAB", purpose="bogus"), ValueError),
        (cfg("P-TAB", mode="real"), ValueError),
    ],
)
def test_invalid_requests_are_rejected_before_any_artifact(tmp_path, config, error):
    with pytest.raises(error):
        ex.execute(config, output=tmp_path)
    assert not list(tmp_path.iterdir())


def test_real_run_is_refused_by_the_freeze_before_any_view_is_opened(tmp_path):
    config = cfg("P-TAB", mode="real", groups=("g1",), category="C1")
    with pytest.raises(PermissionError, match="scientific freeze"):
        ex.execute(config, output=tmp_path, evidence=tmp_path / "missing", views=tmp_path)
    assert not list(tmp_path.iterdir())


def _auth(tmp_path: Path, config: ex.ExecutionConfig, **override) -> Path:
    record = {
        "protocol": config.protocol,
        "unit": pe.PROTOCOL_UNITS[config.protocol],
        "groups": list(config.groups),
        "study": config.study,
        "purpose": config.purpose,
        "detectors": [config.detector],
        "config_sha256": config.digest(),
        **override,
    }
    path = tmp_path / "auth.json"
    path.write_text(json.dumps(record))
    return path


@pytest.mark.parametrize(
    ("override", "match"),
    [
        ({"study": "other"}, "study"),
        ({"purpose": "pilot"}, "purpose"),
        ({"config_sha256": "0" * 64}, "config_sha256"),
        ({"detectors": ["iforest"]}, "detector"),
        ({"groups": []}, "groups not covered"),
        ({"protocol": "P-TS"}, "authorization covers"),
    ],
)
def test_authorization_is_bound_to_every_run_attribute(tmp_path, override, match):
    config = cfg(
        "P-TAB", mode="real", groups=("g1",), category="C1", study="s", purpose="exploratory"
    )
    path = _auth(tmp_path, config, **override)
    with pytest.raises(PermissionError, match=match):
        _check(path, config)


def _check(path: Path, config: ex.ExecutionConfig) -> dict:
    return ex.validate_authorization(
        path, config, freeze_active=False, approved_units=frozenset({"row"})
    )


def test_matching_authorization_passes_the_binding(tmp_path):
    config = cfg("P-TAB", mode="real", groups=("g1",), study="s", purpose="pilot")
    path = _auth(tmp_path, config)
    assert _check(path, config)["study"] == "s"


def test_unit_not_approved_is_refused_even_with_a_matching_record(tmp_path):
    config = cfg("P-TAB", mode="real", groups=("g1",), study="s", purpose="pilot")
    with pytest.raises(PermissionError, match="awaits S03"):
        ex.validate_authorization(_auth(tmp_path, config), config, freeze_active=False)


def test_failed_run_writes_failure_and_no_result(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise of.DetectorFailure("detector exploded")

    monkeypatch.setattr(pe, "evaluate_data", boom)
    with pytest.raises(of.DetectorFailure):
        ex.execute(cfg("P-TAB"), output=tmp_path)
    run_dir = next(tmp_path.iterdir())
    assert (run_dir / "failure.json").is_file() and not (run_dir / "result.json").exists()


def test_artifact_write_failure_leaves_no_completion_marker(tmp_path, monkeypatch):
    real = ex._atomic_write

    def flaky(path, text):
        if path.name == "ledger_event.json":
            raise OSError("disk full")
        real(path, text)

    monkeypatch.setattr(ex, "_atomic_write", flaky)
    with pytest.raises(OSError):
        ex.execute(cfg("P-TAB"), output=tmp_path)
    assert not (next(tmp_path.iterdir()) / "result.json").exists()


def test_loader_reads_allowed_columns_only_and_bounds_rows(tmp_path):
    import pandas as pd

    path = tmp_path / "t.csv"
    pd.DataFrame({"x": [1, 2], "is_anomaly": [0, 1]}).to_csv(path, index=False)
    frame = ex._read_allowed(path)
    assert list(frame.columns) == ["x"]


def test_cli_synthetic_prints_result_and_refuses_real(tmp_path, capsys):
    argv = ["--protocol", "P-SEQ", "--output", str(tmp_path)]
    assert ex.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    assert ex.main([*argv, "--mode", "real", "--groups", "g"]) == 2


def test_real_run_with_matching_authorization_executes_and_marks_result_scientific(
    tmp_path, monkeypatch
):
    import pandas as pd

    config = cfg("P-TAB", "zscore", mode="real", groups=("g1",), study="s", purpose="pilot")
    frame = pd.DataFrame(
        {"amount": [float(i % 50) for i in range(200)], "k": [i % 3 for i in range(200)]}
    )
    monkeypatch.setattr(ex, "load_real", lambda *a, **k: (frame, {"view": "v", "rows": 200}))
    auth = _auth(tmp_path, config)
    result = ex.execute(
        config,
        output=tmp_path / "out",
        authorization=auth,
        evidence=tmp_path,
        views=tmp_path,
        freeze_active=False,
        approved_units=frozenset({"row"}),
    )
    assert result["scientific"] is True and result["evidence_class"] == "pilot"
    assert result["source"]["kind"] == "registered_view" and result["authorization_sha256"]
    event = json.loads((next((tmp_path / "out").iterdir()) / "ledger_event.json").read_text())
    assert event["scientific"] is True and event["groups"] == ["g1"]


def test_real_run_with_several_groups_is_refused_not_merged(tmp_path, monkeypatch):
    config = cfg("P-TAB", mode="real", groups=("g1", "g2"), study="s", purpose="pilot")
    monkeypatch.setattr(ex, "validate_authorization", lambda *a, **k: {})
    monkeypatch.setattr(ex, "load_real", lambda *a, **k: ({}, {}))
    with pytest.raises(ValueError, match="one group per run"):
        ex.execute(config, output=tmp_path, evidence=tmp_path, views=tmp_path)


def test_ts_and_tab_loaders_shape_real_tables(tmp_path):
    import pandas as pd

    path = tmp_path / "t.csv"
    pd.DataFrame(
        {
            "ts": pd.date_range("2024-01-01", periods=60, freq="h").astype(str)[::-1],
            "v": range(60),
            "label": [0] * 60,
        }
    ).to_csv(path, index=False)
    wide, meta = ex._load_ts([path], {}, {}, tmp_path)
    assert list(wide.columns) == ["v"] and meta["time_column"] == "ts"
    assert wide["v"].tolist() == list(range(59, -1, -1))  # sorted by instant
    tab, meta = ex._load_tab([path], {}, {}, tmp_path)
    assert "label" not in tab.columns and meta["rows"] == 60


def test_nest_loader_picks_the_most_common_nested_path(tmp_path):
    path = tmp_path / "d.jsonl"
    path.write_text(
        "\n".join(
            json.dumps({"id": i, "a": {"b": {"c": i}}, "z": {"q": 1} if i < 2 else 0})
            for i in range(10)
        )
        + "\nnot json\n"
    )
    records, meta = ex._load_nest([path], {}, {}, tmp_path)
    assert meta["path"] == "a.b.c" and len(records) == 10


def test_seq_loader_builds_ordered_traces(tmp_path):
    import pandas as pd

    path = tmp_path / "e.csv"
    rows = [
        (f"c{c}", f"2024-01-01T00:{e:02d}:00", ["a", "b", "c"][e % 3])
        for c in range(12)
        for e in range(6)
    ]
    pd.DataFrame(rows, columns=["case", "when", "act"]).to_csv(path, index=False)
    traces, meta = ex._load_seq([path], {}, {}, tmp_path)
    assert meta["case_column"] == "case" and meta["event_column"] == "act"
    assert len(traces) == 12 and traces["c0"] == ["a", "b", "c", "a", "b", "c"]


# ---- pinned behavior: configuration, parser, persistence, loaders ------------------------------


def test_config_digest_is_sha256_of_sorted_json_and_covers_every_field():
    import hashlib
    from dataclasses import asdict

    config = cfg("P-TAB", "zscore", groups=("a", "b"), category="C1")
    legacy = {
        k: v
        for k, v in asdict(config).items()
        if k
        not in (
            "operator",
            "severity",
            "preprocessing",
            "profile",
            "fit_cap",
            "representation",
            "rule_set",
            "prevalence",
            "contamination",
            "label_definition",
        )
    }
    expected = hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
    assert config.digest() == expected  # defaults are omitted so earlier digests stay valid
    for field, value in [
        ("seed", 5),
        ("faults", 3),
        ("budget", 0.2),
        ("variant", "x"),
        ("category", "C2"),
        ("groups", ("a",)),
        ("purpose", "pilot"),
        ("study", "t"),
        ("mode", "real"),
        ("detector", "iqr"),
        ("protocol", "P-TS"),
        ("operator", "shift"),
        ("severity", 2.0),
        ("preprocessing", "series_scaled"),
    ]:
        from dataclasses import replace

        assert replace(config, **{field: value}).digest() != config.digest(), field


def test_config_defaults_are_pinned():
    config = cfg("P-TAB")
    assert (config.mode, config.purpose, config.study, config.seed, config.faults) == (
        "synthetic",
        "descriptive",
        "synthetic-validation",
        0,
        2,
    )
    assert (config.budget, config.variant, config.groups, config.category) == (
        0.15,
        "default",
        (),
        "",
    )
    assert (
        ex.MAX_REAL_ROWS == 200_000 and Path("experiments/results/engine_runs") == ex.DEFAULT_OUTPUT
    )
    assert ex.PURPOSES == (
        "pilot",
        "confirmatory",
        "exploratory",
        "descriptive",
        "sensitivity",
        "batch",
    )
    assert ex.MODES == ("synthetic", "real")


@pytest.mark.parametrize(
    ("config", "message"),
    [
        (cfg("P-NOPE"), "^unsupported protocol 'P-NOPE'$"),
        (cfg("P-TAB", mode="x"), r"^mode must be one of \('synthetic', 'real'\)$"),
        (cfg("P-TAB", purpose="x"), "^purpose must be one of"),
        (cfg("P-TAB", faults=0), "^faults must be at least 1$"),
        (cfg("P-TAB", budget=1.5), r"^budget must lie in \(0, 1\]$"),
        (cfg("P-TS", "rule_baseline"), "^no rule baseline for P-TS$"),
        (cfg("P-TAB", "nope"), "^unknown detector 'nope'$"),
        (cfg("P-TAB", mode="real"), "^a real run names the groups it evaluates$"),
    ],
)
def test_validate_config_messages_are_exact(config, message):
    with pytest.raises(Exception, match=message):
        ex.validate_config(config)


def test_validate_config_accepts_budget_one_and_every_registered_detector():
    ex.validate_config(cfg("P-TAB", budget=1.0))
    for name in ex.dr.executor_table():
        ex.validate_config(cfg("P-TAB", name))
        assert callable(ex.make_detector(name))
    assert {"P-TAB", "P-SEQ", "P-REL", "P-NEST"} == ex.RULE_PROTOCOLS
    assert ex.RULE_BASELINE == "rule_baseline"


def test_authorization_messages_are_exact(tmp_path):
    config = cfg("P-TAB", mode="real", groups=("g1",), study="s", purpose="pilot")
    for override, message in [
        ({"study": "o"}, "^authorization study does not match this run$"),
        ({"purpose": "exploratory"}, "^authorization purpose does not match this run$"),
        ({"config_sha256": "x"}, "^authorization config_sha256 does not match this run$"),
        ({"detectors": []}, "^detector 'rule_baseline' is not covered by the authorization$"),
    ]:
        with pytest.raises(PermissionError, match=message):
            _check(_auth(tmp_path, config, **override), config)
    with pytest.raises(PermissionError, match="scientific freeze"):
        ex.validate_authorization(_auth(tmp_path, config), config)
    with pytest.raises(PermissionError, match="explicit --authorization"):
        ex.validate_authorization(
            None, config, freeze_active=False, approved_units=frozenset({"row"})
        )


def test_peak_memory_converts_by_platform(monkeypatch):
    class Usage:
        ru_maxrss = 3 * 1048576

    monkeypatch.setattr(ex.resource, "getrusage", lambda who: Usage)
    monkeypatch.setattr(ex.sys, "platform", "darwin")
    assert ex._peak_memory_mb() == 3.0
    monkeypatch.setattr(ex.sys, "platform", "linux")
    assert ex._peak_memory_mb() == 3072.0
    assert ex.resource.RUSAGE_SELF == 0


def test_dump_is_sorted_indented_json_with_trailing_newline_and_str_fallback():
    text = ex._dump({"b": Path("x"), "a": 1})
    assert text == '{\n "a": 1,\n "b": "x"\n}\n'


def test_atomic_write_creates_parents_and_leaves_no_temp(tmp_path):
    target = tmp_path / "a" / "b" / "f.txt"
    ex._atomic_write(target, "hello")
    assert target.read_text() == "hello" and [p.name for p in target.parent.iterdir()] == ["f.txt"]


def test_run_directory_and_artifact_contents_are_pinned(tmp_path):
    config = cfg("P-TAB", "zscore", seed=4, category="C1", groups=("g",))
    result = ex.execute(config, output=tmp_path)
    run_dir = tmp_path / config.digest()[:16]
    assert [p.name for p in tmp_path.iterdir()] == [config.digest()[:16]]
    assert json.loads((run_dir / "config.json").read_text()) == {
        "budget": 0.15,
        "category": "C1",
        "detector": "zscore",
        "faults": 2,
        "groups": ["g"],
        "mode": "synthetic",
        "operator": "registered",
        "preprocessing": "pooled",
        "protocol": "P-TAB",
        "purpose": "descriptive",
        "seed": 4,
        "severity": 0.0,
        "study": "synthetic-validation",
        "variant": "default",
    }
    assert json.loads((run_dir / "ledger_event.json").read_text()) == {
        "category": "C1",
        "config_sha256": config.digest(),
        "groups": ["g"],
        "protocol": "P-TAB",
        "purpose": "descriptive",
        "scientific": False,
    }
    assert result["source"] == {"kind": "synthetic", "variant": "default"}
    assert result["config_sha256"] == config.digest() and result["config"]["seed"] == 4
    assert result["unit"] == "row" and result["protocol"] == "P-TAB"
    assert set(result) == {
        "protocol", "unit", "partitions", "units_scored", "positives", "k", "recall_at_k",
        "max_recall", "checks", "detector_audit", "status", "scientific", "evidence_class",
        "config", "config_sha256", "source", "runtime", "metrics",
    }  # fmt: skip
    assert json.loads((run_dir / "result.json").read_text()) == json.loads(json.dumps(result))
    scores = (run_dir / "scores.csv").read_text().splitlines()
    assert scores[0] == "unit,score" and len(scores) == result["units_scored"] + 1
    truth = json.loads((run_dir / "ground_truth.json").read_text())
    assert set(truth) == {"alerts", "truth"} and len(truth["alerts"]) == result["k"]
    assert not (run_dir / "failure.json").exists()


def test_failure_artifact_contents_and_real_mode_requires_directories(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise of.DetectorFailure("detector exploded")

    monkeypatch.setattr(pe, "evaluate_data", boom)
    with pytest.raises(of.DetectorFailure):
        ex.execute(cfg("P-TAB"), output=tmp_path)
    failure = json.loads((next(tmp_path.iterdir()) / "failure.json").read_text())
    assert failure == {"status": "failed", "error": "DetectorFailure: detector exploded"}


def test_real_run_without_directories_is_refused(tmp_path):
    config = cfg("P-TAB", mode="real", groups=("g1",), study="s", purpose="pilot")
    with pytest.raises(ValueError, match="^a real run needs the evidence and views directories$"):
        ex.execute(
            config,
            output=tmp_path,
            authorization=_auth(tmp_path, config),
            freeze_active=False,
            approved_units=frozenset({"row"}),
        )


def test_real_run_records_loader_metadata_path_and_authorization_digest(tmp_path, monkeypatch):
    import hashlib

    import pandas as pd

    records = [{"id": i, "a": {"b": i}} for i in range(100)]
    config = cfg("P-NEST", mode="real", groups=("g1",), study="s", purpose="descriptive")
    monkeypatch.setattr(ex, "load_real", lambda *a, **k: (records, {"path": "a.b", "records": 100}))
    auth = _auth(tmp_path, config)
    result = ex.execute(
        config,
        output=tmp_path / "o",
        authorization=auth,
        evidence=tmp_path,
        views=tmp_path,
        freeze_active=False,
        approved_units=frozenset({"nested_path"}),
    )
    assert result["source"] == {"kind": "registered_view", "path": "a.b", "records": 100}
    record = json.loads(auth.read_text())
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    assert result["authorization_sha256"] == digest
    assert result["scientific"] is True and result["evidence_class"] == "descriptive"
    assert pd is not None


def test_evaluate_forwards_every_parameter(monkeypatch):
    seen = {}

    def fake(protocol, raw, make, **kw):
        seen.update(protocol=protocol, raw=raw, make=make, **kw)
        return {}

    monkeypatch.setattr(pe, "evaluate_data", fake)
    config = cfg("P-TAB", "iforest", seed=7, faults=3, budget=0.3)
    ex._evaluate(config, "RAW", "p.q")
    assert seen["make"] is ex.make_detector("iforest")
    assert (seen["protocol"], seen["raw"], seen["seed"], seen["faults"], seen["budget"]) == (
        "P-TAB", "RAW", 7, 3, 0.3,
    )  # fmt: skip
    assert seen["use_rule_baseline"] is False and seen["path"] == "p.q"
    assert seen["profile"] == "registered"
    ex._evaluate(cfg("P-TAB"), "RAW", "p.q")
    assert seen["make"] is None and seen["use_rule_baseline"] is True
    ex._evaluate(cfg("P-TAB", profile="small_source"), "RAW", "p.q")
    assert seen["profile"] == "small_source"


def test_build_parser_defaults_choices_and_required():
    parser = ex.build_parser()
    assert parser.description == ex.__doc__.splitlines()[0]
    args = parser.parse_args(["--protocol", "P-TAB"])
    assert vars(args) == {
        "protocol": "P-TAB", "detector": "rule_baseline", "mode": "synthetic",
        "purpose": "descriptive", "study": "synthetic-validation", "seed": 0, "faults": 2,
        "budget": 0.15, "variant": "default", "groups": [], "category": "",
        "output": ex.DEFAULT_OUTPUT, "authorization": None, "evidence": None, "views": None,
        "events": None,
        "operator": "registered", "severity": 0.0, "preprocessing": "pooled",
        "profile": "registered", "fit_cap": 0, "representation": "typed",
        "rule_set": "train_constraints",
        "prevalence": 0.0, "contamination": 0.0, "label_definition": "intended",
    }  # fmt: skip
    with pytest.raises(SystemExit):
        parser.parse_args([])
    with pytest.raises(SystemExit):
        parser.parse_args(["--protocol", "P-XX"])
    with pytest.raises(SystemExit):
        parser.parse_args(["--protocol", "P-TAB", "--mode", "x"])
    with pytest.raises(SystemExit):
        parser.parse_args(["--protocol", "P-TAB", "--purpose", "x"])
    full = parser.parse_args(
        ["--protocol", "P-TS", "--detector", "iqr", "--mode", "real", "--purpose", "pilot",
         "--study", "s", "--seed", "3", "--faults", "4", "--budget", "0.5", "--variant", "v",
         "--groups", "a", "b", "--category", "C3", "--output", "o", "--authorization", "a.json",
         "--evidence", "e", "--views", "w"]
    )  # fmt: skip
    assert (full.seed, full.faults, full.budget, full.groups) == (3, 4, 0.5, ["a", "b"])
    assert (full.output, full.authorization, full.evidence, full.views) == (
        Path("o"), Path("a.json"), Path("e"), Path("w"),
    )  # fmt: skip


def test_main_builds_the_config_and_forwards_paths(monkeypatch, capsys):
    seen = {}

    def fake(config, **kw):
        seen["config"], seen["kw"] = config, kw
        return {"status": "completed", "config": {}, "k": 1}

    monkeypatch.setattr(ex, "execute", fake)
    code = ex.main(
        ["--protocol", "P-TS", "--detector", "iqr", "--mode", "real", "--purpose", "pilot",
         "--study", "s", "--seed", "3", "--faults", "4", "--budget", "0.5", "--variant", "v",
         "--groups", "a", "b", "--category", "C3", "--output", "o", "--authorization", "a.json",
         "--evidence", "e", "--views", "w"]
    )  # fmt: skip
    assert code == 0
    assert seen["config"] == ex.ExecutionConfig(
        protocol="P-TS", detector="iqr", mode="real", purpose="pilot", study="s", seed=3,
        faults=4, budget=0.5, variant="v", groups=("a", "b"), category="C3",
    )  # fmt: skip
    assert seen["kw"] == {
        "output": Path("o"), "authorization": Path("a.json"), "evidence": Path("e"),
        "views": Path("w"),
    }  # fmt: skip
    assert capsys.readouterr().out == '{\n "k": 1,\n "status": "completed"\n}\n'


def test_main_forwards_the_profile_to_the_config(monkeypatch, capsys):
    seen = {}
    monkeypatch.setattr(
        ex, "execute", lambda config, **kw: seen.setdefault("config", config) and {"status": "ok"}
    )
    ex.main(["--protocol", "P-TAB", "--detector", "zscore", "--profile", "small_source"])
    assert seen["config"].profile == "small_source"
    seen.clear()
    ex.main(["--protocol", "P-TAB", "--detector", "zscore"])
    assert seen["config"].profile == "registered"
    capsys.readouterr()


@pytest.mark.parametrize(
    "error", [PermissionError("nope"), ValueError("bad"), of.DataQualityFailure("dq")]
)
def test_main_reports_refusals_on_stderr_with_exit_code_two(monkeypatch, capsys, error):
    def refuse(*a, **k):
        raise error

    monkeypatch.setattr(ex, "execute", refuse)
    assert ex.main(["--protocol", "P-TAB"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == f"refused: {error}\n"


def test_read_allowed_bounds_rows(tmp_path, monkeypatch):
    import pandas as pd

    path = tmp_path / "t.csv"
    pd.DataFrame({"x": range(10)}).to_csv(path, index=False)
    monkeypatch.setattr(ex, "MAX_REAL_ROWS", 4)
    assert len(ex._read_allowed(path)) == 4


def test_ts_loader_without_time_axis_and_without_numeric_series(tmp_path):
    import pandas as pd

    path = tmp_path / "t.csv"
    pd.DataFrame({"a": [3.0, 1.0, 2.0], "b": [1, 2, 3], "c": list("xyz")}).to_csv(path, index=False)
    wide, meta = ex._load_ts([path], {}, {}, tmp_path)
    assert list(wide.columns) == ["a", "b"] and wide["a"].tolist() == [3.0, 1.0, 2.0]
    assert meta == {"rows": 3, "series": ["a", "b"], "time_column": None}
    only_text = tmp_path / "u.csv"
    pd.DataFrame({"c": list("xyz")}).to_csv(only_text, index=False)
    with pytest.raises(of.DataQualityFailure, match="^no numeric series$"):
        ex._load_ts([only_text], {}, {}, tmp_path)


def test_seq_loader_failures_and_ordering_without_time(tmp_path):
    import pandas as pd

    few = tmp_path / "few.csv"
    pd.DataFrame({"case": ["a", "a", "b", "b"], "act": ["x", "y", "x", "y"]}).to_csv(
        few, index=False
    )
    with pytest.raises(of.DataQualityFailure, match="^fewer than 10 traces with two events$"):
        ex._load_seq([few], {}, {}, tmp_path)
    flat = tmp_path / "flat.csv"
    pd.DataFrame({"only": list("abab")}).to_csv(flat, index=False)
    with pytest.raises(of.DataQualityFailure, match="^no case and event-type column pair$"):
        ex._load_seq([flat], {}, {}, tmp_path)
    rows = [(f"c{c:02d}", ["a", "b", "c"][e % 3]) for c in range(12) for e in range(4)]
    path = tmp_path / "ok.csv"
    pd.DataFrame(rows, columns=["case", "act"]).to_csv(path, index=False)
    traces, meta = ex._load_seq([path], {}, {}, tmp_path)
    assert meta == {"case_column": "case", "event_column": "act", "cases": 12}
    assert traces["c00"] == ["a", "b", "c", "a"] and list(traces) == sorted(traces)


def test_seq_loader_drops_single_event_cases(tmp_path):
    import pandas as pd

    rows = [(f"c{c:02d}", "a" if e % 2 else "b") for c in range(12) for e in range(3)]
    rows.append(("single", "a"))
    path = tmp_path / "e.csv"
    pd.DataFrame(rows, columns=["case", "act"]).to_csv(path, index=False)
    traces, _ = ex._load_seq([path], {}, {}, tmp_path)
    assert "single" not in traces and len(traces) == 12


def test_nest_loader_skips_non_objects_flat_and_bounds_documents(tmp_path, monkeypatch):
    path = tmp_path / "d.jsonl"
    path.write_text('[1, 2]\n{"a": {"b": 1}}\n{"a": {"b": 2}}\n{"a": {"b": 3}}\n')
    monkeypatch.setattr(ex, "MAX_REAL_ROWS", 2)
    records, meta = ex._load_nest([path], {}, {}, tmp_path)
    assert records == [{"a": {"b": 1}}, {"a": {"b": 2}}] and meta == {"path": "a.b", "records": 2}
    flat = tmp_path / "f.jsonl"
    flat.write_text('{"x": 1}\n{"x": 2}\n')
    with pytest.raises(of.DataQualityFailure, match="^no nested object path$"):
        ex._load_nest([flat], {}, {}, tmp_path)


def test_rel_loader_uses_the_first_single_column_declared_key(tmp_path, monkeypatch):
    import pandas as pd

    class FK:
        def __init__(self, child, parent, columns, parent_columns):
            self.child, self.parent = child, parent
            self.columns, self.parent_columns = columns, parent_columns

    parent = tmp_path / "parent.csv"
    child = tmp_path / "child.csv"
    pd.DataFrame({"pid": [1, 2], "w": [1.0, 2.0]}).to_csv(parent, index=False)
    pd.DataFrame({"ref": [1, 2, 2], "q": [1.0, 2.0, 3.0]}).to_csv(child, index=False)
    import relational_units as rel

    keys = [
        (FK("child", "parent", ("a", "b"), ("x", "y")), 1),
        (FK("missing", "parent", ("ref",), ("pid",)), 1),
        (FK("child", "parent", ("nope",), ("pid",)), 1),
        (FK("child", "parent", ("ref",), ("pid",)), 3),
    ]
    monkeypatch.setattr(rel, "declared_keys", lambda m: {"v": keys})
    tables, meta = ex._load_rel([parent, child], {}, {"view": "v"}, tmp_path)
    assert list(tables["child"].columns) == ["parent_id", "q"]
    assert list(tables["parent"].columns) == ["parent_id", "w"]
    assert meta == {
        "child": "child",
        "parent": "parent",
        "child_rows": 3,
        "parent_truncated": False,
        "orphans_dropped": 0,
    }
    monkeypatch.setattr(rel, "declared_keys", lambda m: {"v": keys[:3]})
    with pytest.raises(of.DataQualityFailure, match="^no single-column declared foreign key"):
        ex._load_rel([parent, child], {}, {"view": "v"}, tmp_path)


# ---- boundaries and argument forwarding ----------------------------------------------------------


def test_fault_count_boundary_accepts_one_and_two():
    ex.validate_config(cfg("P-TAB", faults=1))
    ex.validate_config(cfg("P-TAB", faults=2))
    with pytest.raises(of.DataQualityFailure):
        ex.validate_config(cfg("P-TAB", faults=0))


def test_authorization_forwards_gate_arguments_and_requires_detector_key(tmp_path, monkeypatch):
    config = cfg("P-TAB", mode="real", groups=("g1",), study="s", purpose="pilot")
    seen = {}

    def spy(path, protocol, groups, **kw):
        seen.update(path=path, protocol=protocol, groups=groups, kw=kw)

    monkeypatch.setattr(pe, "check_unit_authorization", spy)
    path = _auth(tmp_path, config)
    ex.validate_authorization(path, config, freeze_active=False, approved_units=frozenset({"row"}))
    assert seen == {
        "path": path, "protocol": "P-TAB", "groups": ["g1"],
        "kw": {"purpose": "pilot", "freeze_active": False, "approved_units": frozenset({"row"})},
    }  # fmt: skip
    ex.validate_authorization(path, config)
    assert seen["kw"] == {"purpose": "pilot"}
    record = json.loads(path.read_text())
    del record["detectors"]
    path.write_text(json.dumps(record))
    with pytest.raises(PermissionError, match="is not covered by the authorization"):
        ex.validate_authorization(path, config)


def test_peak_memory_is_rounded_to_two_decimals(monkeypatch):
    class Usage:
        ru_maxrss = 10**12

    monkeypatch.setattr(ex.resource, "getrusage", lambda who: Usage)
    monkeypatch.setattr(ex.sys, "platform", "darwin")
    assert ex._peak_memory_mb() == 953674.32
    monkeypatch.setattr(ex.sys, "platform", "linux")
    assert ex._peak_memory_mb() == 976562500.0


def test_atomic_write_stages_through_a_sibling_temp_file(tmp_path, monkeypatch):
    seen = []
    real = ex.os.replace
    monkeypatch.setattr(
        ex.os, "replace", lambda a, b: (seen.append((Path(a).name, Path(b).name)), real(a, b))
    )
    ex._atomic_write(tmp_path / "f.json", "x")
    assert seen == [("f.json.tmp", "f.json")]


def test_execute_forwards_seed_variant_and_default_path_to_the_lifecycle(tmp_path, monkeypatch):
    calls = {}
    real_fixture = pe.synthetic_fixture

    def fixture(protocol, seed, variant="default"):
        calls["fixture"] = (protocol, seed, variant)
        return real_fixture(protocol, seed, variant=variant)

    def evaluate(config, raw, path):
        calls["path"] = path
        return real_evaluate(config, raw, path)

    real_evaluate = ex._evaluate
    monkeypatch.setattr(pe, "synthetic_fixture", fixture)
    monkeypatch.setattr(ex, "_evaluate", evaluate)
    ex.execute(cfg("P-TAB", seed=5, variant="categorical_only"), output=tmp_path)
    assert calls["fixture"] == ("P-TAB", 5, "categorical_only") and calls["path"] == ex.ur.PATH


def test_real_run_forwards_arguments_to_load_real_and_validates_each_directory(
    tmp_path, monkeypatch
):
    config = cfg("P-NEST", mode="real", groups=("g1",), category="C6", study="s", purpose="pilot")
    seen = {}

    def load(*args):
        seen["args"] = args
        return [{"a": {"b": i}} for i in range(100)], {"path": "a.b"}

    monkeypatch.setattr(ex, "load_real", load)
    auth = _auth(tmp_path, config)
    base = dict(
        output=tmp_path / "o", authorization=auth, freeze_active=False,
        approved_units=frozenset({"nested_path"}),
    )  # fmt: skip
    ev, vw = tmp_path / "ev", tmp_path / "vw"
    ex.execute(config, evidence=ev, views=vw, **base)
    assert seen["args"] == ("P-NEST", "g1", "C6", ev, vw)
    for kwargs in ({"evidence": None, "views": vw}, {"evidence": ev, "views": None}):
        with pytest.raises(
            ValueError, match="^a real run needs the evidence and views directories$"
        ):
            ex.execute(config, **kwargs, **{**base, "output": tmp_path / "o2"})


def test_real_run_with_default_path_and_group_count_message(tmp_path, monkeypatch):
    import pandas as pd

    config = cfg("P-TAB", mode="real", groups=("g1",), study="s", purpose="pilot")
    frame = pd.DataFrame({"amount": [float(i % 50) for i in range(200)]})
    monkeypatch.setattr(ex, "load_real", lambda *a: (frame, {"rows": 200}))
    seen = {}
    real = ex._evaluate
    monkeypatch.setattr(
        ex, "_evaluate", lambda c, r, p: (seen.setdefault("path", p), real(c, r, p))[1]
    )
    gate = {"evidence": tmp_path, "views": tmp_path, "freeze_active": False}
    gate["approved_units"] = frozenset({"row"})
    auth = _auth(tmp_path, config)
    ex.execute(config, output=tmp_path / "o", authorization=auth, **gate)
    assert seen["path"] == ex.ur.PATH
    two = cfg("P-TAB", mode="real", groups=("g1", "g2"), study="s", purpose="pilot")
    with pytest.raises(ValueError, match="^one group per run; schedule groups sequentially$"):
        ex.execute(two, output=tmp_path / "o3", authorization=_auth(tmp_path, two), **gate)


def test_runtime_seconds_and_error_truncation_are_exact(tmp_path, monkeypatch):
    ticks = iter([100.0, 100.123456, 200.0])
    monkeypatch.setattr(ex.time, "perf_counter", lambda: next(ticks))
    result = ex.execute(cfg("P-TAB"), output=tmp_path / "a")
    assert result["runtime"]["seconds"] == 0.123

    def boom(*a, **k):
        raise of.DetectorFailure("y" * 800)

    monkeypatch.setattr(pe, "evaluate_data", boom)
    with pytest.raises(of.DetectorFailure):
        ex.execute(cfg("P-TAB", seed=9), output=tmp_path / "b")
    error = json.loads((next((tmp_path / "b").iterdir()) / "failure.json").read_text())["error"]
    assert len(error) == 500 and error.startswith("DetectorFailure: yyy")


def test_seq_loader_orders_by_time_with_stable_ties_and_excludes_the_time_column(tmp_path):
    import pandas as pd

    rows = []
    for c in range(10):
        rows += [
            (f"c{c:02d}", "2024-01-01T00:00:02", "b"),
            (f"c{c:02d}", "2024-01-01T00:00:01", "a"),
        ]
        rows += [(f"c{c:02d}", "2024-01-01T00:00:02", "c")]
    path = tmp_path / "e.csv"
    pd.DataFrame(rows, columns=["case", "when", "act"]).to_csv(path, index=False)
    traces, meta = ex._load_seq([path], {}, {}, tmp_path)
    assert traces["c00"] == ["a", "b", "c"]  # time order, ties keep file order
    assert meta["case_column"] == "case" and meta["event_column"] == "act"


def test_seq_loader_thresholds_are_exact(tmp_path):
    import pandas as pd

    def table(cases, events_per_case, name):
        rows = [
            (f"c{c:02d}", "ab"[(c + e) % 2]) for c in range(cases) for e in range(events_per_case)
        ]
        path = tmp_path / name
        pd.DataFrame(rows, columns=["case", "act"]).to_csv(path, index=False)
        return path

    traces, _ = ex._load_seq([table(10, 2, "ten.csv")], {}, {}, tmp_path)
    assert len(traces) == 10 and all(len(v) == 2 for v in traces.values())
    with pytest.raises(of.DataQualityFailure, match="fewer than 10 traces"):
        ex._load_seq([table(9, 2, "nine.csv")], {}, {}, tmp_path)
    # a case with 3 events is kept: only 11 rows per... exact odd length keeps the case column
    odd = tmp_path / "odd.csv"
    rows = [(f"c{c:02d}", "ab"[e % 2]) for c in range(11) for e in range(3)]
    pd.DataFrame(rows, columns=["case", "act"]).to_csv(odd, index=False)
    traces, meta = ex._load_seq([odd], {}, {}, tmp_path)
    assert meta["case_column"] == "case" and len(traces) == 11


def test_seq_loader_picks_most_varied_case_and_least_varied_event(tmp_path):
    import pandas as pd

    rows = [(f"c{c:02d}", ["x", "y", "z"][e % 3], "ab"[e % 2]) for c in range(12) for e in range(4)]
    path = tmp_path / "e.csv"
    pd.DataFrame(rows, columns=["case", "act3", "act2"]).to_csv(path, index=False)
    _, meta = ex._load_seq([path], {}, {}, tmp_path)
    assert meta["case_column"] == "case" and meta["event_column"] == "act2"


def test_nest_loader_skips_bad_lines_arrays_and_counts_documents(tmp_path):
    path = tmp_path / "d.jsonl"
    lines = ["not json"] + [json.dumps({"a": {"b": 1}, "l": [{"m": 1}]}) for _ in range(3)]
    lines += [json.dumps({"a": {"c": 1}})] * 2
    path.write_text("\n".join(lines) + "\n")
    records, meta = ex._load_nest([path], {}, {}, tmp_path)
    assert len(records) == 5 and meta["path"] == "a.b"
    arrays = tmp_path / "arr.jsonl"
    arrays.write_text('{"l": [{"m": 1}]}\n')
    with pytest.raises(of.DataQualityFailure, match="^no nested object path$"):
        ex._load_nest([arrays], {}, {}, tmp_path)


def test_rel_loader_looks_up_the_view_manifest_and_handles_absent_keys(tmp_path, monkeypatch):
    import relational_units as rel

    seen = {}

    def declared(manifest):
        seen["manifest"] = manifest
        return {}

    monkeypatch.setattr(rel, "declared_keys", declared)
    with pytest.raises(of.DataQualityFailure, match="^no single-column declared foreign key"):
        ex._load_rel([], {"entry": 1}, {"view": "v"}, tmp_path)
    assert seen["manifest"] == {"v": {"entry": 1}}


def test_ts_loader_drops_a_numeric_time_axis(tmp_path, monkeypatch):
    import batch_panel as bp
    import pandas as pd

    path = tmp_path / "t.csv"
    pd.DataFrame({"epoch": [1, 2, 3], "v": [5.0, 6.0, 7.0]}).to_csv(path, index=False)
    monkeypatch.setattr(bp, "time_column", lambda frame: "epoch")
    monkeypatch.setattr(bp, "parse_time", lambda col: col)
    wide, meta = ex._load_ts([path], {}, {}, tmp_path)
    assert list(wide.columns) == ["v"] and meta["series"] == ["v"]


def test_a_tuned_detector_gets_the_run_seed_and_a_plain_one_stays_a_class():
    tuned = ex.make_detector("iforest_extended", 7)()
    assert (tuned.seed, tuned.budget) == (7, 32)
    assert ex.make_detector("iforest", 7) is ex.make_detector("iforest")
    assert ex.make_detector("iforest_tuned").__name__ == "TunedIforest"


def test_a_synthetic_run_of_a_tuned_detector_records_every_configuration(tmp_path):
    result = ex.execute(cfg("P-TAB", "hbos_tuned", seed=5), output=tmp_path)
    selection = result["detector_audit"]["settings"]["selection"]
    assert result["status"] == "completed" and len(selection["trials"]) == 8
    assert result["detector_audit"]["settings"]["seed"] == 5
    assert selection["trials"][0]["params"] == {}  # the library default is always the first


def test_the_tuned_selection_sees_only_the_training_rows_of_the_run(tmp_path, monkeypatch):
    import engine_tuning as et

    seen = []
    real = et.select
    monkeypatch.setattr(
        et, "select", lambda name, frame, **kw: seen.append(len(frame)) or real(name, frame, **kw)
    )
    result = ex.execute(cfg("P-TAB", "hbos_tuned", seed=5), output=tmp_path)
    parts = result["partitions"]
    assert seen == [parts["train_units"]]
    assert parts["train_units"] < parts["total_units"]  # validation and test rows never reach it


SYNTHETIC = ex.ExecutionConfig(protocol="P-TAB", detector="rule_baseline")


def _drop(node, keys):
    if isinstance(node, list):
        for item in node:
            _drop(item, keys)
    elif isinstance(node, dict) and keys[0] in node:
        if len(keys) == 1:
            del node[keys[0]]
        else:
            _drop(node[keys[0]], keys[1:])


def _comparable(root):
    result = json.loads((root / "result.json").read_text())
    for field in ex.VARIABLE_FIELDS:
        _drop(result, field.split("."))
    others = ("scores.csv", "ground_truth.json", "config.json", "ledger_event.json")
    return result, [(root / name).read_bytes() for name in others]


def test_events_change_no_scientific_content(tmp_path):
    seen = []
    ex.execute(SYNTHETIC, output=tmp_path / "off")
    ex.execute(SYNTHETIC, output=tmp_path / "on", report=lambda e, **f: seen.append((e, f)))
    run = SYNTHETIC.digest()[:16]
    assert _comparable(tmp_path / "off" / run) == _comparable(tmp_path / "on" / run)
    # a scientific field in this list would hide a change: it names runtime measurements only
    selection = "detector_audit.settings.selection."
    assert (
        "runtime",
        selection + "trials.seconds",
        selection + "trials.peak_bytes",
        selection + "pareto",
    ) == ex.VARIABLE_FIELDS
    names = ["run.started", "stage.completed", "stage.completed", "run.completed"]
    assert [e for e, _ in seen] == names
    assert {f["run_dir"] for _, f in seen} == {str(tmp_path / "on" / run)}
    assert seen[0][1] == {
        "run_dir": str(tmp_path / "on" / run),
        "protocol": "P-TAB",
        "detector": "rule_baseline",
        "mode": "synthetic",
    }
    assert [f["stage"] for e, f in seen if e == "stage.completed"] == ["load", "evaluate"]
    assert set(seen[1][1]) == {"run_dir", "stage", "duration_s"}
    runtime = json.loads((tmp_path / "on" / run / "result.json").read_text())["runtime"]
    assert seen[-1][1]["peak_rss_mb"] == runtime["peak_rss_mb"]
    assert set(seen[-1][1]) == {"run_dir", "duration_s", "peak_rss_mb"}
    seen.clear()
    assert ex.execute(SYNTHETIC, output=tmp_path / "on", report=seen.append)["resumed"]
    assert seen == []


def test_a_tuned_detector_differs_only_in_declared_fields(tmp_path):
    config = ex.ExecutionConfig(protocol="P-TAB", detector="vae_lean")
    ex.execute(config, output=tmp_path / "off")
    ex.execute(config, output=tmp_path / "on", report=lambda e, **f: None)
    run = config.digest()[:16]
    assert _comparable(tmp_path / "off" / run) == _comparable(tmp_path / "on" / run)


def test_event_durations_are_rounded_times_since_the_start(tmp_path, monkeypatch):
    ticks = iter(10 + i * 1.23456 for i in range(100))
    monkeypatch.setattr(ex.time, "perf_counter", lambda: next(ticks))
    seen = []
    result = ex.execute(SYNTHETIC, output=tmp_path, report=lambda e, **f: seen.append(f))
    assert [f.get("duration_s") for f in seen] == [None, 1.235, 3.704, 4.938]
    assert result["runtime"]["seconds"] == 2.469


@pytest.mark.parametrize("stage", ["load", "evaluate", "persist"])
def test_a_failure_is_reported_with_its_stage_and_class(tmp_path, monkeypatch, stage):
    def fail(*args, **kwargs):
        raise OSError("disk")

    targets = {
        "load": (ex.pe, "synthetic_fixture"),
        "evaluate": (ex, "_evaluate"),
        "persist": (ex, "_persist"),
    }
    monkeypatch.setattr(*targets[stage], fail)
    seen = []
    with pytest.raises(OSError, match="disk"):
        ex.execute(SYNTHETIC, output=tmp_path, report=lambda e, **f: seen.append((e, f)))
    failure = {
        "run_dir": str(tmp_path / SYNTHETIC.digest()[:16]),
        "failure_class": "infrastructure",
        "error_type": "OSError",
    }
    assert seen[-2] == ("stage.failed", {**failure, "stage": stage})
    event, fields = seen[-1]
    assert event == "run.failed" and fields.pop("duration_s") >= 0
    assert fields == failure


def test_a_broken_reporter_changes_nothing(tmp_path, capsys):
    def broken(event, **fields):
        raise OSError("collector down")

    assert ex.execute(SYNTHETIC, output=tmp_path, report=broken)["status"] == "completed"
    assert "run event run.started dropped: OSError\n" in capsys.readouterr().err


@pytest.fixture
def restored_logging():
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers[:]:
        if handler not in handlers:
            root.removeHandler(handler)
            handler.close()
    root.setLevel(level)
    logging.captureWarnings(False)


def test_the_command_writes_events_only_when_asked(tmp_path, monkeypatch, restored_logging):
    monkeypatch.delenv("ETLB_EVENTS", raising=False)
    argv = ["--protocol", "P-TAB", "--output", str(tmp_path / "out")]
    assert ex.build_parser().parse_args(argv).events is None
    monkeypatch.setenv("ETLB_EVENTS", str(tmp_path / "env.jsonl"))
    assert ex.build_parser().parse_args(argv).events == tmp_path / "env.jsonl"
    events = tmp_path / "events.jsonl"
    assert ex.main([*argv, "--events", str(events)]) == 0
    lines = [json.loads(line) for line in events.read_text().splitlines()]
    assert lines[0]["event"] == "run.started" and lines[-1]["event"] == "run.completed"
    run = ex.build_parser().parse_args(argv)
    assert run.protocol == "P-TAB"
    assert len({line["pipeline_run_id"] for line in lines}) == 1
    assert lines[0]["run_dir"].endswith(lines[0]["pipeline_run_id"])
    assert {line["logger"] for line in lines} == {"etl.executor"}


BASE = {"protocol": "P-TAB", "detector": "rule_baseline"}
ONLY_TAB = "prevalence, contamination and labels apply to P-TAB only"


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"fit_cap": -1}, "fit_cap is 0 (no cap) or at least 100 rows"),
        ({"fit_cap": 99}, "fit_cap is 0 (no cap) or at least 100 rows"),
        ({"protocol": "P-SEQ", "fit_cap": 100}, "a fit cap applies to P-TAB only"),
        ({"representation": "x"}, f"representation must be one of {ex.pe.rep.REPRESENTATIONS}"),
        ({"prevalence": -0.1}, "prevalence and contamination lie in [0, 1)"),
        ({"prevalence": 1.0}, "prevalence and contamination lie in [0, 1)"),
        ({"contamination": -0.1}, "prevalence and contamination lie in [0, 1)"),
        ({"contamination": 1.0}, "prevalence and contamination lie in [0, 1)"),
        (
            {"label_definition": "x"},
            f"label_definition must be one of {ex.pe.gt.LABEL_DEFINITIONS}",
        ),
        ({"protocol": "P-SEQ", "prevalence": 0.1}, ONLY_TAB),
        ({"protocol": "P-SEQ", "contamination": 0.1}, ONLY_TAB),
        ({"rule_set": "x"}, f"rule_set must be one of {ex.pe.RULE_SETS}"),
        (
            {"protocol": "P-SEQ", "representation": "one_hot"},
            "a representation or rule set applies to P-TAB only",
        ),
        (
            {"protocol": "P-SEQ", "rule_set": "OTHER_RULES"},
            "a representation or rule set applies to P-TAB only",
        ),
        (
            {"detector": "iforest", "rule_set": "OTHER_RULES"},
            "a rule set applies to the rule baseline only",
        ),
        ({"representation": "OTHER"}, "a rule baseline has no representation"),
    ],
)
def test_factor_and_representation_messages_are_exact(changes, message):
    other = {
        "OTHER_RULES": next(r for r in ex.pe.RULE_SETS if r != "train_constraints"),
        "OTHER": next(r for r in ex.pe.rep.REPRESENTATIONS if r != "typed"),
        "one_hot": next(r for r in ex.pe.rep.REPRESENTATIONS if r != "typed"),
    }
    changes = {k: other.get(v, v) if isinstance(v, str) else v for k, v in changes.items()}
    with pytest.raises((ValueError, ex.of.Failure)) as error:
        ex.validate_config(ex.ExecutionConfig(**{**BASE, **changes}))
    assert str(error.value) == message


def test_factor_bounds_are_accepted():
    for changes in ({"fit_cap": 100}, {"prevalence": 0.0, "contamination": 0.5}):
        ex.validate_config(ex.ExecutionConfig(**{**BASE, **changes}))
    ex.validate_config(ex.ExecutionConfig(**BASE, prevalence=0.5))
    both = {**BASE, "mode": "real", "groups": ("g",), "prevalence": 0.1, "faults": 2}
    with pytest.raises(ValueError, match="^give a prevalence or a fault count, not both$"):
        ex.validate_config(ex.ExecutionConfig(**both))


FACTORS = {
    "fit_cap": 200,
    "representation": "rep",
    "rule_set": "rules",
    "prevalence": 0.25,
    "contamination": 0.125,
    "label_definition": "observed",
}


def test_the_factors_reach_the_engine_and_the_command_line(monkeypatch):
    seen = {}
    monkeypatch.setattr(ex.pe, "evaluate_data", lambda *a, **kw: seen.update(kw))
    ex._evaluate(ex.ExecutionConfig(**BASE, **FACTORS), None, "p")
    assert {k: seen[k] for k in FACTORS} == FACTORS
    configs = []
    monkeypatch.setattr(
        ex, "execute", lambda config, **kw: configs.append(config) or {"status": "completed"}
    )
    argv = ["--protocol", "P-TAB"]
    for key, value in FACTORS.items():
        argv += [f"--{key.replace('_', '-')}", str(value)]
    assert ex.main(argv) == 0
    assert {k: getattr(configs[0], k) for k in FACTORS} == FACTORS


def test_the_command_wraps_the_run_in_a_span_only_with_events(
    tmp_path, monkeypatch, restored_logging
):
    monkeypatch.delenv("ETLB_EVENTS", raising=False)
    seen = []

    @contextlib.contextmanager
    def span(name, parent=None, **attributes):
        seen.append((name, attributes, "in"))
        yield
        seen.append((name, attributes, "out"))

    monkeypatch.setattr(ex.obs_tracing, "span", span)
    argv = ["--protocol", "P-TAB", "--output", str(tmp_path / "out")]
    assert ex.main(argv) == 0 and seen == []
    assert ex.main([*argv, "--events", str(tmp_path / "e.jsonl")]) == 0
    attributes = {"protocol": "P-TAB", "detector": "rule_baseline", "mode": "synthetic"}
    assert seen == [("unit_executor.run", attributes, side) for side in ("in", "out")]


def test_under_the_job_runner_the_records_share_its_identifiers(
    tmp_path, monkeypatch, restored_logging
):
    monkeypatch.setenv("ETL_CORR_PIPELINE_RUN_ID", "batch-7")
    monkeypatch.setenv("ETLB_RUN_DIR", str(tmp_path / "attempt-1"))
    seen = []

    @contextlib.contextmanager
    def span(name, parent=None, **attributes):
        seen.append(parent["ETL_CORR_PIPELINE_RUN_ID"])
        yield

    monkeypatch.setattr(ex.obs_tracing, "span", span)
    events = tmp_path / "events.jsonl"
    argv = ["--protocol", "P-TAB", "--output", str(tmp_path / "out"), "--events", str(events)]
    assert ex.main(argv) == 0 and seen == ["batch-7"]
    records = [json.loads(line) for line in events.read_text().splitlines()]
    assert {r["pipeline_run_id"] for r in records} == {"batch-7"}
    assert {r["attempt_dir"] for r in records} == {str(tmp_path / "attempt-1")}
