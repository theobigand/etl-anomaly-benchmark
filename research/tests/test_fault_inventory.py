"""The fault inventory is derived from source and agrees with the registry and the taxonomy."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import fault_inventory as fi  # noqa: E402
import protocol_engine as pe  # noqa: E402


def test_every_registered_tabular_operator_is_listed_and_validated():
    data = fi.build()
    listed = {r["operator"] for r in data["operators"] if r["protocol"] == "P-TAB"}
    assert listed == set(pe.OPERATORS["P-TAB"]) - {"registered"}
    assert data["counts"]["p_tab_validated"] == data["counts"]["p_tab_operators"]


def test_coverage_tiers_never_exceed_the_tier_before_and_claim_no_incident_support():
    counts = fi.build()["counts"]
    assert (
        counts["evaluated"] <= counts["verified"] <= counts["implemented"] <= counts["conceptual"]
    )
    assert counts["incident_supported"] == 0


def test_the_committed_inventory_is_current():
    path = ROOT / "verification/evidence/fault_inventory_2026-12-21/inventory.json"
    assert json.loads(path.read_text()) == json.loads(json.dumps(fi.build(), sort_keys=True))
