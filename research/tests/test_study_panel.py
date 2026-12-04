"""Study panel freeze: a digest-bound group list plus exposure ledger for a scope registry."""

from __future__ import annotations

import json

import protocol_engine as pe
import pytest
import study_panel as sp


def test_freeze_writes_a_panel_and_ledger_that_the_scope_check_accepts(tmp_path, monkeypatch):
    panel, ledger = sp.freeze(
        tmp_path, study="s", purpose="sensitivity", groups=["b", "a"], rule="r", seed=3
    )
    record = {
        "panel_sha256": panel["panel_sha256"],
        "evidence": {
            "sensitivity": {
                "panel": str(tmp_path / "panel.json"),
                "exposure_ledger": str(tmp_path / "exposure_ledger.json"),
            }
        },
    }
    pe._bound_evidence(record, "sensitivity", frozenset({"a", "b"}))
    assert panel["groups"] == ["a", "b"] and ledger["exposed_groups"] == ["a", "b"]
    with pytest.raises(PermissionError, match="allowlist"):
        pe._bound_evidence(record, "sensitivity", frozenset({"a"}))


def test_freeze_refuses_to_overwrite_and_to_freeze_nothing(tmp_path):
    sp.freeze(tmp_path, study="s", purpose="pilot", groups=["a"], rule="r", seed=1)
    with pytest.raises(FileExistsError):
        sp.freeze(tmp_path, study="s", purpose="pilot", groups=["a"], rule="r", seed=1)
    with pytest.raises(ValueError, match="no groups"):
        sp.freeze(tmp_path / "x", study="s", purpose="pilot", groups=[], rule="r", seed=1)
    assert json.loads((tmp_path / "panel.json").read_text())["study"] == "s"


def test_confirmatory_panels_are_refused(tmp_path):
    with pytest.raises(ValueError, match="confirmatory"):
        sp.freeze(tmp_path, study="s", purpose="confirmatory", groups=["a"], rule="r", seed=1)


def test_panel_and_ledger_content_files_and_digest_are_exact(tmp_path):
    import hashlib

    target = tmp_path / "deep" / "nested"
    panel, ledger = sp.freeze(
        target, study="st", purpose="exploratory", groups=["z", "a", "a"], rule="rr", seed=9
    )
    body = {
        "study": "st",
        "purpose": "exploratory",
        "groups": ["a", "z"],
        "selection_rule": "rr",
        "seed": 9,
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    assert panel == {**body, "panel_sha256": digest}
    assert ledger == {
        "study": "st",
        "purpose": "exploratory",
        "panel_sha256": digest,
        "exposed_groups": ["a", "z"],
        "rule": "exposed at launch regardless of run outcome (D-02, D-08)",
    }
    assert (target / "panel.json").read_text() == json.dumps(panel, indent=1, sort_keys=True) + "\n"
    assert (target / "exposure_ledger.json").read_text() == (
        json.dumps(ledger, indent=1, sort_keys=True) + "\n"
    )


def test_error_messages_are_exact_and_nothing_is_written_when_one_target_exists(tmp_path):
    with pytest.raises(ValueError, match="^no groups to freeze$"):
        sp.freeze(tmp_path, study="s", purpose="pilot", groups=[], rule="r", seed=1)
    with pytest.raises(ValueError, match="^purpose 'confirmatory' cannot be frozen here"):
        sp.freeze(tmp_path, study="s", purpose="confirmatory", groups=["a"], rule="r", seed=1)
    (tmp_path / "exposure_ledger.json").write_text("{}")
    with pytest.raises(FileExistsError) as stopped:
        sp.freeze(tmp_path, study="s", purpose="pilot", groups=["a"], rule="r", seed=1)
    assert str(stopped.value) == str(tmp_path / "exposure_ledger.json")
    assert not (tmp_path / "panel.json").exists()
