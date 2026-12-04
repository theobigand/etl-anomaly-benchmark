"""Purpose-scoped lift of the scientific freeze (D-17); fail-closed unless a registry lifts it."""

from __future__ import annotations

import json

import protocol_engine as pe
import pytest


def _scope(tmp_path, **override):
    record = {
        "schema": 1,
        "lifted_purposes": ["pilot"],
        "allowed_groups": {"pilot": ["g1"]},
        "approved_units": ["row"],
        "decision_record": "docs/roadmap/DELEGATED_DECISIONS_2026-12-04.md",
    }
    record.update(override)
    path = tmp_path / "scope.json"
    path.write_text(json.dumps(record))
    return path


def _auth_file(tmp_path):
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"protocol": "P-TAB", "unit": "row", "groups": ["g1"]}))
    return auth


def test_scoped_lift_applies_only_to_listed_purposes_and_units(tmp_path):
    scope = _scope(tmp_path)
    auth = _auth_file(tmp_path)
    # the listed purpose and approved unit pass although the global freeze constant stays active
    pe.check_unit_authorization(auth, "P-TAB", ["g1"], purpose="pilot", scope_path=scope)
    # the confirmatory holdout stays protected
    with pytest.raises(PermissionError, match="scientific freeze is active"):
        pe.check_unit_authorization(auth, "P-TAB", ["g1"], purpose="confirmatory", scope_path=scope)
    with pytest.raises(PermissionError, match="scientific freeze is active"):
        pe.check_unit_authorization(auth, "P-TAB", ["g1"], scope_path=scope)
    # a unit without an approved amendment stays refused for the lifted purpose
    with pytest.raises(PermissionError, match="S03 amendment approval"):
        pe.check_unit_authorization(auth, "P-NEST", ["g1"], purpose="pilot", scope_path=scope)


def test_scoped_lift_still_requires_a_matching_authorization_file(tmp_path):
    scope = _scope(tmp_path, allowed_groups={"pilot": ["g1", "g2"]})
    with pytest.raises(PermissionError, match="--authorization"):
        pe.check_unit_authorization(None, "P-TAB", ["g1"], purpose="pilot", scope_path=scope)
    with pytest.raises(PermissionError, match="not covered by authorization"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1", "g2"], purpose="pilot", scope_path=scope
        )


def test_scoped_lift_fails_closed_on_missing_or_malformed_registry(tmp_path):
    auth = _auth_file(tmp_path)
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    bad_types = _scope(tmp_path, lifted_purposes="pilot")
    for path in (tmp_path / "absent.json", bad_types, bad):
        with pytest.raises(PermissionError, match="scientific freeze is active"):
            pe.check_unit_authorization(auth, "P-TAB", ["g1"], purpose="pilot", scope_path=path)
    # a purpose outside the known vocabulary is never honoured
    odd = _scope(tmp_path, lifted_purposes=["anything"])
    with pytest.raises(PermissionError, match="scientific freeze is active"):
        pe.check_unit_authorization(auth, "P-TAB", ["g1"], purpose="anything", scope_path=odd)


def test_committed_registry_default_keeps_confirmatory_protected():
    lifted, units = pe.load_scope()
    assert "confirmatory" not in lifted
    assert set(lifted) <= {"pilot", "exploratory", "descriptive", "sensitivity", "calibration"}
    assert units <= set(pe.PROTOCOL_UNITS.values())


def test_lifted_purpose_is_limited_to_its_allowlisted_groups(tmp_path):
    scope = _scope(tmp_path)
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"protocol": "P-TAB", "unit": "row", "groups": ["g1", "holdout"]}))
    with pytest.raises(PermissionError, match="not allowlisted for pilot: \\['holdout'\\]"):
        pe.check_unit_authorization(
            auth, "P-TAB", ["g1", "holdout"], purpose="pilot", scope_path=scope
        )


def test_purpose_without_an_allowlist_is_not_lifted(tmp_path):
    auth = _auth_file(tmp_path)
    for override in (
        {"allowed_groups": {}},
        {"allowed_groups": {"pilot": []}},
        {"allowed_groups": []},
    ):
        scope = _scope(tmp_path, **override)
        with pytest.raises(PermissionError, match="scientific freeze is active"):
            pe.check_unit_authorization(auth, "P-TAB", ["g1"], purpose="pilot", scope_path=scope)
