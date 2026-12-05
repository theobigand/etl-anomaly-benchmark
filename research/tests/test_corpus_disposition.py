"""Every provenance group gets exactly one scientific disposition, by a fixed priority."""

from __future__ import annotations

import corpus_disposition as cd
import pytest

CTX = {
    "pilot": {"p"},
    "exploratory": {"e"},
    "reserved_clusters": {"cr"},
    "eligible": {"p", "e", "r1", "sib", "s1", "x"},
    "floor_failed_load": {"bad"},
}


def _entry(cluster, floor=True, exposed=False):
    return {"cluster": cluster, "floor": floor, "exposed": exposed}


@pytest.mark.parametrize(
    ("group", "entry", "protocols", "expected"),
    [
        ("p", _entry("c1"), ["P-TAB"], "pilot_evidence"),
        ("e", _entry("c2"), ["P-TAB"], "exploratory_evaluation_e1"),
        ("r1", _entry("cr"), ["P-TAB"], "reserved_holdout"),
        ("h", _entry("c3", exposed=True), ["P-TAB"], "prior_evidence_exposed"),
        ("sib", _entry("c2"), ["P-TAB"], "represented_by_cluster_sibling"),
        ("s1", _entry("c9"), ["P-SEQ"], "planned_exploratory_structural"),
        ("bad", _entry("c5"), ["P-TAB"], "excluded_with_evidence"),
        ("x", _entry("c6"), ["P-TAB"], "pending_selection"),
        ("new", _entry("c8"), ["P-TS"], "pending_executor_probe"),
        ("small", _entry("c7", floor=False), ["P-TAB"], "descriptive_profile_only"),
    ],
)
def test_disposition_priority(group, entry, protocols, expected):
    siblings = {"c1": {"p"}, "c2": {"e", "sib"}, "cr": {"r1"}}
    assert cd.classify(group, entry, protocols, CTX, siblings) == expected


def test_a_cluster_without_a_selected_sibling_keeps_a_selectable_group():
    assert cd.classify("x", _entry("c6"), ["P-TS"], CTX, {"c6": {"x"}}) == "pending_selection"


def test_a_group_with_every_structural_protocol_is_planned_for_the_structural_study():
    entry = _entry("c9")
    protocols = ["P-SEQ", "P-REL", "P-NEST"]
    assert cd.classify("s1", entry, protocols, CTX, {}) == "planned_exploratory_structural"
    assert cd.classify("s1", entry, [*protocols, "P-TAB"], CTX, {}) == "pending_selection"


def test_build_reads_the_records_and_counts_each_disposition(tmp_path):
    import json

    ledger = {
        g: {"protocols": p}
        for g, p in {
            "pil": ["P-TAB"],
            "exp": ["P-TS"],
            "res": ["P-TAB"],
            "old": ["P-TAB"],
            "sib": ["P-TAB"],
            "bad": ["P-TAB"],
            "str": ["P-SEQ"],
            "sml": ["P-TAB"],
            "tec": ["P-TAB"],
            "unp": ["P-TAB"],
        }.items()
    }
    table = {
        "pil": {"cluster": "c1", "floor": True, "exposed": False},
        "exp": {"cluster": "c2", "floor": True, "exposed": False},
        "res": {"cluster": "c3", "floor": True, "exposed": False},
        "old": {"cluster": "c4", "floor": True, "exposed": True},
        "sib": {"cluster": "c2", "floor": True, "exposed": False},
        "bad": {"cluster": "c5", "floor": True, "exposed": False},
        "str": {"cluster": "c6", "floor": True, "exposed": False},
        "sml": {"cluster": "c7", "floor": False, "exposed": False},
        "tec": {"cluster": "c8", "floor": True, "exposed": False},
        "unp": {"cluster": "c9", "floor": True, "exposed": False},
    }
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot = tmp_path / "pilot.json"
    pilot.write_text(json.dumps({"groups": ["pil"], "technical_exclusions": {"c8": "structural"}}))
    e1 = tmp_path / "e1.json"
    e1.write_text(json.dumps({"groups": ["exp"]}))
    reserved = tmp_path / "reserved.json"
    reserved.write_text(json.dumps({"clusters": {"c3": "P-TAB"}}))
    pool = tmp_path / "pool.json"
    rows = [
        {"group": "str", "status": "ok", "test_units": 1000},
        {"group": "bad", "status": "fail", "test_units": 0},
    ]
    pool.write_text(json.dumps(rows))
    out = cd.build(tmp_path, pilot, e1, reserved, pool)
    assert out["dispositions"] == {
        "bad": "excluded_with_evidence",
        "exp": "exploratory_evaluation_e1",
        "old": "prior_evidence_exposed",
        "pil": "pilot_evidence",
        "res": "reserved_holdout",
        "sib": "represented_by_cluster_sibling",
        "sml": "descriptive_profile_only",
        "str": "planned_exploratory_structural",
        "tec": "excluded_with_evidence",
        "unp": "pending_executor_probe",
    }
    assert out["counts"] == {
        "descriptive_profile_only": 1,
        "excluded_with_evidence": 2,
        "exploratory_evaluation_e1": 1,
        "pending_executor_probe": 1,
        "pilot_evidence": 1,
        "planned_exploratory_structural": 1,
        "prior_evidence_exposed": 1,
        "represented_by_cluster_sibling": 1,
        "reserved_holdout": 1,
    }
    assert list(out["dispositions"]) == sorted(out["dispositions"])


def test_an_extension_study_claims_its_groups_and_makes_their_cluster_siblings_represented():
    context = {**CTX, "extensions": {"exploratory_evaluation_e3": {"g3"}}}
    siblings = {"c3": {"g3", "sib3"}}
    assert cd.classify("g3", _entry("c3"), ["P-TAB"], context, siblings) == (
        "exploratory_evaluation_e3"
    )
    assert cd.classify("sib3", _entry("c3"), ["P-TAB"], context, siblings) == (
        "represented_by_cluster_sibling"
    )
    assert cd.classify("g3", _entry("c3"), ["P-TAB"], CTX, siblings) == "pending_executor_probe"


def test_build_adds_the_groups_and_reserved_clusters_of_an_extension_study(tmp_path):
    import json

    table = {
        "a": {"cluster": "c1", "floor": True, "exposed": False},
        "b": {"cluster": "c2", "floor": True, "exposed": False},
        "r": {"cluster": "c3", "floor": True, "exposed": False},
        "f": {"cluster": "c4", "floor": True, "exposed": False},
    }
    ledger = {g: {"protocols": ["P-TAB"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved = (tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json"))
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": []}))
    panel, extra_reserved = tmp_path / "e3_panel.json", tmp_path / "e3_reserved.json"
    panel.write_text(json.dumps({"groups": ["a"]}))
    extra_reserved.write_text(json.dumps({"clusters": ["c3"]}))
    pool = tmp_path / "pool.json"
    rows = [{"group": g, "status": "ok", "test_units": 1000} for g in ("a", "b", "r")]
    rows.append({"group": "f", "status": "fail", "test_units": 5000})  # large but did not load
    pool.write_text(json.dumps(rows))
    out = cd.build(
        tmp_path, pilot, e1, reserved, pool, {"exploratory_evaluation_e3": (panel, extra_reserved)}
    )
    assert out["dispositions"] == {
        "a": "exploratory_evaluation_e3",
        "b": "pending_selection",
        "f": "excluded_with_evidence",
        "r": "reserved_holdout",
    }
    assert out["counts"] == {
        "excluded_with_evidence": 1,
        "exploratory_evaluation_e3": 1,
        "pending_selection": 1,
        "reserved_holdout": 1,
    }


def test_a_reserved_group_with_outcome_exposure_is_not_confirmatory_capacity():
    context = {**CTX, "outcome_exposed": {"r1"}}
    siblings = {"cr": {"r1", "r2"}}
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], context, siblings) == (
        "reserved_outcome_exposed"
    )
    assert cd.classify("r2", _entry("cr"), ["P-TAB"], context, siblings) == "reserved_holdout"
    assert cd.classify("r1", _entry("cr"), ["P-TAB"], CTX, siblings) == "reserved_holdout"


def test_an_outcome_exposed_group_outside_a_reserved_cluster_keeps_its_other_disposition():
    context = {**CTX, "outcome_exposed": {"x"}}
    assert cd.classify("x", _entry("c6"), ["P-TAB"], context, {}) == "pending_selection"


def test_build_reads_the_outcome_class_of_the_audit(tmp_path):
    import json

    table = {
        "r": {"cluster": "c3", "floor": True, "exposed": False},
        "u": {"cluster": "c4", "floor": True, "exposed": False},
    }
    ledger = {g: {"protocols": ["P-TAB"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved = (tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json"))
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": ["c3", "c4"]}))
    pool = tmp_path / "pool.json"
    pool.write_text(json.dumps([]))
    audit = tmp_path / "audit.json"
    classes = {"r": "outcome", "u": "unexposed"}
    audit.write_text(
        json.dumps(
            {
                "groups": {
                    g: {"exposure_restrictions": {"exposure_class": c}} for g, c in classes.items()
                }
            }
        )
    )
    out = cd.build(tmp_path, pilot, e1, reserved, pool, audit=audit)
    assert out["dispositions"] == {"r": "reserved_outcome_exposed", "u": "reserved_holdout"}
    assert out["counts"] == {"reserved_holdout": 1, "reserved_outcome_exposed": 1}
    without = cd.build(tmp_path, pilot, e1, reserved, pool)
    assert without["dispositions"] == {"r": "reserved_holdout", "u": "reserved_holdout"}


def test_an_extension_study_without_a_reserve_claims_its_groups_and_represents_siblings(tmp_path):
    import json

    table = {
        "a": {"cluster": "c1", "floor": True, "exposed": False},
        "sib": {"cluster": "c1", "floor": True, "exposed": False},
        "b": {"cluster": "c2", "floor": True, "exposed": False},
    }
    ledger = {g: {"protocols": ["P-SEQ"]} for g in table}
    (tmp_path / "utilization_ledger.json").write_text(json.dumps({"groups": ledger}))
    (tmp_path / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    pilot, e1, reserved = (tmp_path / n for n in ("pilot.json", "e1.json", "reserved.json"))
    pilot.write_text(json.dumps({"groups": [], "technical_exclusions": {}}))
    e1.write_text(json.dumps({"groups": []}))
    reserved.write_text(json.dumps({"clusters": []}))
    panel = tmp_path / "e2_panel.json"
    panel.write_text(json.dumps({"groups": ["a"]}))
    pool = tmp_path / "pool.json"
    rows = [{"group": g, "status": "ok", "test_units": 1000} for g in table]
    pool.write_text(json.dumps(rows))
    out = cd.build(
        tmp_path, pilot, e1, reserved, pool, {"exploratory_evaluation_e2": (panel, None)}
    )
    assert out["dispositions"] == {
        "a": "exploratory_evaluation_e2",
        "b": "planned_exploratory_structural",
        "sib": "represented_by_cluster_sibling",
    }
