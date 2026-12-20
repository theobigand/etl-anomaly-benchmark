"""Licence classes and their effect on cluster counts."""

from __future__ import annotations

from tools import candidate_licences as cl


def test_licence_classes():
    assert cl.licence_class("cc-by-4.0") == "open"
    assert cl.licence_class("cc-zero") == "open"
    assert cl.licence_class("cc-by-sa-4.0") == "open"
    assert cl.licence_class("cc-by-nc-sa-4.0") == "non_commercial"
    assert cl.licence_class("cc-by-nc-nd-4.0") == "no_derivatives"
    assert cl.licence_class(None) == "unstated"


def test_effect_drops_records_and_their_clusters():
    rec = lambda g, s, c: {"group": g, "source": s, "cluster_cautious": c, "cluster_best": g}  # noqa: E731
    cands = [
        rec("zenodo_1", "zenodo", "c1"),
        rec("zenodo_2", "zenodo", "c2"),
        rec("o1", "openml", "c2"),
    ]
    out = cl.build(cands, {"zenodo_1": "cc-by-nc-4.0", "zenodo_2": "cc-by-4.0"})
    assert out["classes"] == {"n/a": 1, "non_commercial": 1, "open": 1}
    assert out["effect"]["all"]["cautious_clusters"] == 2
    effect = out["effect"]["without_non_commercial_or_no_derivatives"]
    assert (effect["records"], effect["cautious_clusters"], effect["best_case_clusters"]) == (
        2,
        1,
        2,
    )
    assert out["effect"]["without_no_derivatives"]["records"] == 3
