"""Tests for the unit execution lifecycle (synthetic end to end, authorization, artifacts)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import obs_failures as of  # noqa: E402
import protocol_engine as pe  # noqa: E402
import unit_executor as ex  # noqa: E402

ARTIFACTS = {"result.json", "scores.csv", "ground_truth.json", "config.json", "ledger_event.json"}


def cfg(protocol: str, detector: str = "rule_baseline", **kw) -> ex.ExecutionConfig:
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
