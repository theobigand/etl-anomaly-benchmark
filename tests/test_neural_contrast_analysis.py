"""The registered neural contrast analysis on constructed recalls."""

from __future__ import annotations

from tools import neural_contrast_analysis as nc


def run(group, detector, recall, operator="registered", severity=0.0):
    return {
        "config": {
            "groups": [group],
            "detector": detector,
            "operator": operator,
            "severity": severity,
        },
        "recall_at_k": recall,
    }


def full(group, rule, classical, neural):
    runs = [run(group, d, rule if d == "zscore" else 0.0) for d in nc.RULES]
    runs += [run(group, d, classical if d == "iforest" else 0.0) for d in nc.CLASSICAL]
    runs += [run(group, d, neural if d == "vae" else 0.0) for d in nc.NEURAL]
    return runs


def test_contrasts_use_the_best_of_each_family_and_drop_incomplete_clusters():
    runs = full("g1", 0.9, 0.5, 0.2) + full("g2", 0.4, 0.6, 0.1)
    runs += [r for r in full("g3", 0.5, 0.5, 0.5) if r["config"]["detector"] != "lunar"]
    cols, missing = nc.contrasts(nc.cells(runs)["registered:0.0"])
    assert missing == ["g3"]
    assert [round(x, 6) for x in cols["a"]] == [0.4, -0.2]
    assert [round(x, 6) for x in cols["b"]] == [0.3, 0.5]
    assert [round(x, 6) for x in cols["rn"]] == [0.7, 0.3]


def test_ratio_and_design_rule():
    cols = {"a": [0.0, 0.2, 0.4], "b": [0.0, 0.1, 0.2], "rn": [0.0, 0.4, 0.8]}
    assert abs(nc.ratio(cols) - 2.0) < 1e-9
    assert nc.ratio({"a": [1.0, 1.0], "b": [0.0, 1.0], "rn": [0.0, 1.0]}) is None
    assert nc.design_rule(1.5).startswith("family sizing")
    assert nc.design_rule(1.51).startswith("planning basis is contrast a alone")
    assert nc.design_rule(None).startswith("undetermined")
    assert (
        nc.bootstrap_ratio({"a": [0.0, 1.0], "b": [0.0, 1.0], "rn": [0.0, 1.0]})["upper90"] is None
    )


def test_a_cell_whose_detectors_saw_different_injections_is_not_paired():
    runs = full("g1", 0.9, 0.5, 0.2)
    runs[-1] = {**runs[-1], "k": 5}
    cols, missing = nc.contrasts(nc.cells(runs)["registered:0.0"])
    assert missing == ["g1"] and cols["a"] == []
