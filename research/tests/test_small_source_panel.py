"""Outcome-blind selection of the E4 panel from load-only probe rows."""

from __future__ import annotations

import small_source_panel as sp


def _row(group, protocol="P-TAB", total=500, status="ok", **extra):
    return {
        "group": group,
        "protocol": protocol,
        "category": "C1",
        "status": status,
        "total": total,
        **extra,
    }


DISP = {
    "a": "descriptive_profile_only",
    "b": "excluded_with_evidence",
    "c": "prior_evidence_exposed",
    "d": "represented_by_cluster_sibling",
    "e": "descriptive_profile_only",
    "r": "descriptive_profile_only",
    "p": "pilot_evidence",
    "f": "descriptive_profile_only",
    "g": "descriptive_profile_only",
}
CLUSTERS = {
    "a": "A",
    "b": "B",
    "c": "C",
    "d": "D",
    "e": "E",
    "r": "R",
    "p": "P",
    "f": "A",
    "g": "G",
}


def test_eligible_candidates_are_selected_with_their_units():
    out = sp.select([_row("a"), _row("b"), _row("c")], DISP, CLUSTERS, [])
    assert [r["group"] for r in out["selected"]] == ["a", "b", "c"]
    assert out["selected"][0]["test_units"] == 200 and out["by_protocol"] == {"P-TAB": 3}


def test_every_blocked_row_has_a_concrete_reason():
    rows = [
        _row("e", total=100),
        _row("r"),
        _row("p"),
        _row("g", status="fail", error="DataQualityFailure: no nested object path"),
    ]
    out = sp.select(rows, DISP, CLUSTERS, ["R"])
    reasons = {b["group"]: b["reason"] for b in out["blocked"]}
    assert out["selected"] == []
    assert reasons["e"].startswith("below_small_source_floor: 40 test units, need 100")
    assert reasons["r"].startswith("reserved_cluster")
    assert reasons["p"].startswith("not_a_candidate")
    assert reasons["g"] == "load_failed: DataQualityFailure: no nested object path"


def test_the_cluster_is_the_unit_so_only_its_largest_group_is_selected():
    out = sp.select([_row("a", total=400), _row("f", total=900)], DISP, CLUSTERS, [])
    assert [r["group"] for r in out["selected"]] == ["f"]
    assert out["blocked"][0]["group"] == "a"
    assert out["blocked"][0]["reason"].startswith("represented_in_cluster")


def test_a_sibling_group_is_descriptive_only():
    out = sp.select([_row("d"), _row("a")], DISP, CLUSTERS, [])
    kinds = {r["group"]: r["inference"] for r in out["selected"]}
    assert kinds == {"d": "descriptive_only", "a": "cluster_level"}


def test_the_floor_is_the_profile_floor_per_protocol_unit():
    out = sp.select(
        [_row("a", "P-TS", total=2000), _row("e", "P-TS", total=4000)], DISP, CLUSTERS, []
    )
    assert [r["group"] for r in out["selected"]] == ["e"]  # 400 windows -> 160 test windows
