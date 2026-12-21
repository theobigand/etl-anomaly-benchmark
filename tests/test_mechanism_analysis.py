"""The mechanism-sensitivity analysis on constructed records: pairing, exclusions and readings."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from tools import mechanism_analysis as ma  # noqa: E402
from tools import mechanism_spec as ms  # noqa: E402

GROUPS = [g for g, _, _ in ms.TABLES]


def records(recall, applicable=lambda *_: True):
    out = []
    for g in GROUPS:
        for operator, levels in ms.LEVELS.items():
            for level, severity in enumerate(levels):
                for d in ma.DETECTORS:
                    ok = applicable(g, operator, d)
                    out.append(
                        {
                            "group": g,
                            "operator": operator,
                            "severity": severity,
                            "detector": d,
                            "status": "completed" if ok else "not_applicable",
                            "completed": ok,
                            "recall": recall(g, operator, level, d) if ok else 0.0,
                        }
                    )
    return out


def test_every_contrast_names_registered_operators_and_the_spec_has_the_registered_size():
    for reference, alternative in ms.CONTRASTS.values():
        assert reference in ms.LEVELS and alternative in ms.LEVELS
    spec = ms.build()
    assert len(spec["arms"]) == 60 and len(spec["participations"]) == 6
    assert {d for a in spec["arms"] for d in a["detectors"]} == {
        "iforest",
        "knn",
        "autoencoder",
        "rule_baseline",
    }


def test_levels_are_paired_by_rank_and_a_single_level_reference_meets_each_alternative_level():
    assert ma.paired_levels("shift", "scale") == [(0, 0), (1, 1)]
    assert ma.paired_levels("duplicate_row", "near_duplicate_row") == [(0, 0), (0, 1)]
    assert ma.paired_levels("misaligned_fields", "order_violation") == [(0, 0)]


def test_kendall_agreement_is_one_for_equal_order_minus_one_for_reversed_and_none_for_ties():
    assert ma.kendall([1, 2, 3], [10, 20, 30]) == 1.0
    assert ma.kendall([1, 2, 3], [3, 2, 1]) == -1.0
    assert ma.kendall([1, 1, 1], [1, 2, 3]) is None


def test_a_mechanism_that_changes_nothing_is_not_material_and_one_that_halves_recall_is():
    same = ma.contrasts(records(lambda g, o, level, d: 0.5))
    assert not any(c["material"] for c in same)
    assert all(c["main_effect"]["mean"] == 0.0 for c in same)
    halved = ma.contrasts(
        records(lambda g, o, level, d: 0.25 if o in {"scale", "collective_shift"} else 0.5)
    )
    by_name = {(c["contrast"], c["alternative"]): c for c in halved}
    block = by_name[("additive_vs_multiplicative", "scale[10.0]")]
    assert block["material"] and block["main_effect"]["mean"] == pytest.approx(-0.25)
    assert block["main_effect"]["reading"] == "material decrease with the alternative"


def test_a_ranking_reversal_and_a_reversed_family_gap_are_detected():
    def recall(g, o, level, d):
        base = {
            "iforest": 0.9,
            "knn": 0.8,
            "autoencoder": 0.7,
            "ge_generic": 0.2,
            "train_constraints": 0.1,
        }[d]
        return base if o != "order_violation" else 1.0 - base

    block = next(
        c for c in ma.contrasts(records(recall)) if c["contrast"] == "swap_vs_order_violation"
    )
    assert block["rank_agreement"]["mean"] == -1.0 and block["material"]
    assert block["gap_sign_flips"] == {"tables": 6, "flipped": 6}
    assert block["family_interaction"]["mean"] < 0


def test_not_applicable_runs_are_excluded_and_never_scored_zero():
    refuse = lambda g, o, d: not (g == "openml_981" and o == "order_violation")  # noqa: E731
    recs = records(lambda g, o, level, d: 0.4, refuse)
    block = next(c for c in ma.contrasts(recs) if c["contrast"] == "swap_vs_order_violation")
    assert block["tables"] == 5 and block["main_effect"]["mean"] == 0.0
    cell = next(
        c
        for c in ma.coverage(recs)
        if (c["operator"], c["group"]) == ("order_violation", "openml_981")
    )
    assert cell["not_applicable"] == 5 and cell["completed"] == 0


def test_a_failed_run_counts_as_zero_in_the_primary_and_is_dropped_in_the_complete_pairs_reading():
    recs = records(lambda g, o, level, d: 0.5)
    for r in recs:
        if r["group"] == "openml_40536" and r["operator"] == "scale" and r["detector"] == "knn":
            r["status"], r["completed"], r["recall"] = "failed", False, 0.0
    primary = next(c for c in ma.contrasts(recs) if c["alternative"] == "scale[10.0]")
    paired = next(
        c for c in ma.contrasts(recs, complete_only=True) if c["alternative"] == "scale[10.0]"
    )
    assert (
        primary["per_detector"]["knn"]["mean"] < 0 and paired["per_detector"]["knn"]["mean"] == 0.0
    )
    assert paired["per_detector"]["knn"]["n"] == 5


def test_intensity_and_seed_agreement_are_reported(tmp_path):
    result = ma.analyse(
        records(lambda g, o, level, d: 0.3 + 0.2 * level),
        records(lambda g, o, level, d: 0.3 + 0.2 * level),
    )
    assert {e["operator"] for e in result["primary"]["intensity"]} == {
        o for o, lv in ms.LEVELS.items() if len(lv) == 2
    }
    assert result["primary"]["intensity"][0]["detectors"]["knn"]["mean"] == pytest.approx(0.2)
    assert result["seed_agreement"]["same_sign"] == result["seed_agreement"]["contrasts"]
    json.dumps(result)
