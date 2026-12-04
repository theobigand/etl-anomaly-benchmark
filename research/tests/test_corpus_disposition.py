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
