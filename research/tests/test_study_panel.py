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
