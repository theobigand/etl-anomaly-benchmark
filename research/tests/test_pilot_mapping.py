"""Group to cluster and curator mapping is generated from registry metadata and validated."""

from __future__ import annotations

import json

import pilot_mapping as pm
import pytest


def _evidence(tmp_path):
    table = {
        "a": {"cluster": "X", "curator": "u1"},
        "b": {"cluster": "X", "curator": "u1"},
        "c": {"cluster": "Y", "curator": "u2"},
    }
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    return tmp_path


def test_mapping_lists_every_requested_group_with_cluster_and_curator(tmp_path):
    mapping = pm.build(_evidence(tmp_path), ["a", "b", "c"])
    assert mapping["clusters"] == {"a": "X", "b": "X", "c": "Y"}
    assert mapping["curators"] == {"X": "u1", "Y": "u2"}
    assert len(mapping["sha256"]) == 64


def test_unknown_group_is_an_explicit_error(tmp_path):
    with pytest.raises(ValueError, match="unmapped groups: \\['zz'\\]"):
        pm.build(_evidence(tmp_path), ["a", "zz"])


def test_conflicting_curators_inside_a_cluster_are_refused(tmp_path):
    table = {"a": {"cluster": "X", "curator": "u1"}, "b": {"cluster": "X", "curator": "u9"}}
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    with pytest.raises(ValueError, match="cluster X has several curators"):
        pm.build(tmp_path, ["a", "b"])


def test_cli_writes_mapping(tmp_path):
    ev = _evidence(tmp_path)
    panel = tmp_path / "panel.json"
    panel.write_text(json.dumps({"groups": ["a", "c"]}))
    out = tmp_path / "map.json"
    argv = ["--evidence", str(ev), "--panel", str(panel), "--output", str(out)]
    assert pm.main(argv) == 0
    assert json.loads(out.read_text())["clusters"] == {"a": "X", "c": "Y"}
