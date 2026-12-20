"""The empirical design effect from interval widths."""

from __future__ import annotations

import json

from tools import design_effect_empirical as de


def test_intervals_are_found_at_any_depth_and_zero_width_is_skipped():
    tree = {
        "a": {
            "analysis": {
                "bootstrap_ci95": [0, 1],
                "curator_block_ci95": [0, 2],
                "curators": 3,
                "n": 9,
            }
        },
        "b": [{"bootstrap_ci95": [0, 0], "curator_block_ci95": [0, 1]}],
    }
    found: list = []
    de.intervals(tree, found)
    assert found == [{"curators": 3, "n": 9, "ratio": 2.0}]


def test_summary_squares_the_ratio_and_counts_the_share_above_the_planning_value():
    out = de.summarise([1.0, 1.0, 1.5])
    assert out["intervals"] == 3 and out["ratio_median"] == 1.0
    assert out["design_effect_median"] == 1.0 and abs(out["share_above_1.3"] - 1 / 3) < 1e-9
    assert de.summarise([]) == {"intervals": 0}


def test_build_sets_singleton_curator_intervals_apart(tmp_path):
    study = tmp_path / "exploratory-x"
    (study / "analysis").mkdir(parents=True)
    node = {"bootstrap_ci95": [0, 1], "curator_block_ci95": [0, 2], "n": 4}
    (study / "analysis" / "r.json").write_text(
        json.dumps({"s": {**node, "curators": 2}, "t": {**node, "curators": 4}})
    )
    out = de.build(tmp_path)
    assert out["singleton_curator_intervals_set_apart"] == 1
    assert out["all"]["intervals"] == 1 and out["by_study"]["exploratory-x"]["ratio_median"] == 2.0
