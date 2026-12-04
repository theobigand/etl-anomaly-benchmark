"""Purpose-scoped lift of the scientific freeze (D-17); fail-closed unless a registry lifts it."""

from __future__ import annotations

import hashlib
import json

import protocol_engine as pe
import pytest


def _panel_digest(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _evidence(tmp_path, groups):
    body = {"groups": sorted(groups), "seed": 1}
    digest = _panel_digest(body)
    panel = tmp_path / "panel.json"
    panel.write_text(json.dumps({**body, "panel_sha256": digest}))
    ledger = tmp_path / "ledger.json"
    ledger.write_text(
        json.dumps({"panel_sha256": digest, "purpose": "pilot", "exposed_groups": sorted(groups)})
    )
    return digest, {"pilot": {"panel": str(panel), "exposure_ledger": str(ledger)}}


def _scope(tmp_path, **override):
    allowed = override.get("allowed_groups", {"pilot": ["g1"]})
    groups = allowed.get("pilot", ["g1"]) if isinstance(allowed, dict) else ["g1"]
    digest, evidence = _evidence(tmp_path, groups or ["g1"])
    record = {
        "schema": 1,
        "lifted_purposes": ["pilot"],
        "allowed_groups": {"pilot": ["g1"]},
        "approved_units": ["row"],
        "decision_record": "docs/roadmap/DELEGATED_DECISIONS_2026-12-04.md",
        "panel_sha256": digest,
        "evidence": evidence,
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


def _mutate(path, **changes):
    record = json.loads(path.read_text())
    record.update(changes)
    path.write_text(json.dumps(record))


def test_lift_refuses_an_altered_frozen_panel(tmp_path):
    scope = _scope(tmp_path)
    _mutate(tmp_path / "panel.json", groups=["g1", "intruder"])  # digest no longer matches content
    with pytest.raises(PermissionError, match="panel digest"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1"], purpose="pilot", scope_path=scope
        )


def test_lift_refuses_a_registry_digest_that_differs_from_the_panel(tmp_path):
    scope = _scope(tmp_path)
    _mutate(scope, panel_sha256="0" * 64)
    with pytest.raises(PermissionError, match="panel digest"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1"], purpose="pilot", scope_path=scope
        )


def test_lift_refuses_an_allowlist_outside_the_frozen_panel(tmp_path):
    scope = _scope(tmp_path)
    _mutate(scope, allowed_groups={"pilot": ["g1", "g2"]})
    with pytest.raises(PermissionError, match="allowlist"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1"], purpose="pilot", scope_path=scope
        )


def test_lift_refuses_an_exposure_ledger_that_diverges_from_the_panel(tmp_path):
    scope = _scope(tmp_path)
    _mutate(tmp_path / "ledger.json", exposed_groups=["g1", "g9"])
    with pytest.raises(PermissionError, match="exposure ledger"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1"], purpose="pilot", scope_path=scope
        )
    _mutate(tmp_path / "ledger.json", exposed_groups=["g1"], panel_sha256="1" * 64)
    with pytest.raises(PermissionError, match="exposure ledger"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1"], purpose="pilot", scope_path=scope
        )


def test_lift_without_evidence_binding_is_refused(tmp_path):
    scope = _scope(tmp_path)
    _mutate(scope, evidence={})
    with pytest.raises(PermissionError, match="evidence"):
        pe.check_unit_authorization(
            _auth_file(tmp_path), "P-TAB", ["g1"], purpose="pilot", scope_path=scope
        )
