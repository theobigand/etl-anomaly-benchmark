"""The registered factorial analysis on constructed records and a constructed result folder."""

from __future__ import annotations

import json

import numpy as np

from tools import factorial_analysis as fa
from tools import factorial_pilot_spec as fp

ALL_ARMS = (fa.REGISTERED, *fa.INJECTED_ARMS)
CELLS = (
    [(d, "capped") for d in (*fp.RULES, *fp.LEARNED)]
    + [(d, "uncapped") for d in (*fp.RULES, *fp.LEARNED)]
    + [(d, "tuned") for d in fp.LEARNED]
)


def rec(group, detector, level, arm, recall, completed=True, **extra):
    return {
        "group": group, "detector": detector, "level": level, "family": fp.FAMILY[detector],
        "arm": arm, "recall": recall if completed else 0.0, "completed": completed,
        "status": "completed" if completed else "timeout", "attempts": 1, "seconds": 2.0,
        "rss": 100.0, **extra,
    }  # fmt: skip


def design(groups, value, arms=ALL_ARMS):
    """``value(group_index, detector, level, arm)`` -> recall for every cell of every table."""
    return [
        rec(g, d, lv, a, value(i, d, lv, a))
        for i, g in enumerate(groups)
        for a in arms
        for d, lv in CELLS
    ]


def family_effect(d, lv, base=0.2):
    """Neural gains from tuning, classical does not: the family ranking changes with the level."""
    fam = fp.FAMILY[d]
    return {"statistical_rule": 0.3, "constraint_rule": 0.3, "classical": 0.5, "neural": 0.4}[
        fam
    ] + (0.3 if fam == "neural" and lv == "tuned" else 0.0)


def test_the_two_comparisons_use_their_own_levels_and_are_reported_separately():
    rows = design("abcd", lambda i, d, lv, a: family_effect(d, lv))
    out = fa.comparison_contrasts(rows, fa.INJECTED_ARMS)
    equal, best = out["equal_resource"], out["best_achievable"]
    assert abs(equal["classical-neural"]["mean"] - 0.1) < 1e-9
    assert equal["classical-neural"]["reading"] == "first is higher"
    assert abs(best["classical-neural"]["mean"] + 0.2) < 1e-9
    assert best["classical-neural"]["reading"] == "first is lower"
    assert abs(equal["classical-statistical_rule"]["mean"] - 0.2) < 1e-9


def test_the_resource_interaction_declares_a_ranking_change_only_when_the_readings_flip():
    rows = design("abcd", lambda i, d, lv, a: family_effect(d, lv) + 0.001 * ((i + len(d)) % 3))
    out = fa.resource_interaction(rows, fa.INJECTED_ARMS)
    assert abs(out["difference_of_differences"]["classical-neural"]["mean"] + 0.3) < 0.01
    assert out["ranking_changes"]["classical-neural"] is True
    assert out["ranking_changes"]["classical-statistical_rule"] is False


def test_a_failed_cell_counts_as_zero_in_the_denominator_and_not_in_complete_pairs():
    rows = design("abcd", lambda i, d, lv, a: 0.5, arms=(fa.REGISTERED,))
    lost = {"recall": 0.0, "completed": False, "status": "timeout"}
    rows = [
        r | lost if (r["group"], r["detector"], r["level"]) == ("d", "knn", "tuned") else r
        for r in rows
    ]
    pair = "classical-neural"
    kept = fa.comparison_contrasts(rows, (fa.REGISTERED,))["best_achievable"][pair]
    complete = fa.comparison_contrasts(rows, (fa.REGISTERED,), complete_only=True)[
        "best_achievable"
    ][pair]
    assert kept["n"] == 4 and abs(kept["mean"] - (-0.25 / 4)) < 1e-9
    assert complete["n"] == 4 and abs(complete["mean"]) < 1e-9


def test_the_best_of_the_family_differs_from_the_family_mean():
    rows = design("abcd", lambda i, d, lv, a: 0.8 if d == "iforest" else 0.2)
    mean = fa.comparison_contrasts(rows, fa.INJECTED_ARMS)["equal_resource"]
    best = fa.comparison_contrasts(rows, fa.INJECTED_ARMS, best=True)["equal_resource"]
    assert abs(mean["classical-neural"]["mean"] - 0.3) < 1e-9
    assert abs(best["classical-neural"]["mean"] - 0.6) < 1e-9


def test_operator_and_intensity_effects_are_read_per_family():
    def value(i, d, lv, a):
        gain = {"scale:3.0": 0.1, "scale:30.0": 0.5, "shift:2.0": 0.1, "shift:8.0": 0.2}.get(a, 0)
        return 0.1 + gain * (fp.FAMILY[d] == "classical")

    out = fa.operator_effects(design("abcd", value))["equal_resource/classical"]
    assert abs(out["scale_minus_shift"]["mean"] - 0.15) < 1e-9
    assert abs(out["scale_high_minus_low"]["mean"] - 0.4) < 1e-9
    assert abs(out["shift_high_minus_low"]["mean"] - 0.1) < 1e-9
    other = fa.operator_effects(design("abcd", value))["equal_resource/neural"]
    assert other["scale_minus_shift"]["mean"] == 0.0


def test_variance_goes_to_the_factor_that_drives_the_recall():
    groups = "abcde"
    arm_effect = {a: 0.05 * k for k, a in enumerate(ALL_ARMS)}
    by_arm = fa.variance_shares(design(groups, lambda i, d, lv, a: 0.01 * i + arm_effect[a]))
    assert by_arm["shares"]["arm"]["point"] > 0.99
    by_level = fa.variance_shares(
        design(groups, lambda i, d, lv, a: 0.1 * (lv == "tuned") + 0.01 * i)
    )
    assert by_level["shares"]["level"]["point"] > 0.99
    mixed = fa.variance_shares(design(groups, lambda i, d, lv, a: family_effect(d, lv)))
    assert mixed["shares"]["family_x_level"]["point"] > 0.05
    assert abs(sum(v["point"] for v in mixed["shares"].values()) - 1) < 1e-9
    assert fa.variance_shares(design("ab", lambda i, d, lv, a: 0.1))["shares"] is None


def test_rankings_order_detectors_and_compare_the_equal_resource_and_tuned_orders():
    order = ["iforest", "knn", "autoencoder", "vae"]

    def value(i, d, lv, a):
        if d not in order:
            return 0.0
        return 0.1 * order.index(d) if lv == "capped" else 0.1 * (3 - order.index(d))

    out = fa.rankings(design("abc", value, arms=(fa.REGISTERED,)))
    assert out["capped"]["order"][0] == "vae" and out["tuned"]["order"][0] == "iforest"
    assert out["kendall_tau_capped_vs_tuned"] == -1.0


def test_cost_multiples_and_failures_are_reported_per_family_and_level():
    rows = design("ab", lambda i, d, lv, a: 0.2, arms=(fa.REGISTERED,))
    rows = [r | {"seconds": 10.0} if r["level"] == "tuned" else r for r in rows]
    rows[0] = rows[0] | {"completed": False, "status": "timeout"}
    out = fa.cost(rows)
    assert out["multiple"]["classical/tuned_over_capped"] == 5.0
    cell = out["cells"][f"{rows[0]['family']}/{rows[0]['level']}"]
    assert cell["not_completed"] == {"timeout": 1}


def test_replicate_compares_the_contrast_signs_on_the_shared_tables():
    main = design("abc", lambda i, d, lv, a: family_effect(d, lv))
    again = design("ab", lambda i, d, lv, a: family_effect(d, lv), arms=fa.SEED_ARMS)
    out = fa.replicate(main, again)
    assert out["equal_resource/classical-neural"]["same_sign"] is True
    flipped = design("ab", lambda i, d, lv, a: 0.5 - family_effect(d, lv), arms=fa.SEED_ARMS)
    assert fa.replicate(main, flipped)["equal_resource/classical-neural"]["same_sign"] is False


def test_load_plans_every_cell_and_assigns_family_and_level(tmp_path):
    spec = fp.build("seed2", {"participations": [{"group": "g", "category": "C1"}]}, {"g": 6000})
    spec["arms"] = spec["arms"][:3]
    rows = fa.cr.expand(spec)
    assert len(rows) == 18
    lost = fa.cr.config_for(rows[0], spec).digest()
    (tmp_path / "attempts.jsonl").write_text(
        json.dumps({"digest": lost, "status": "timeout"}) + "\n"
    )
    records = fa.load(tmp_path, spec)
    assert {(r["family"], r["level"]) for r in records} >= {
        ("neural", "tuned"),
        ("constraint_rule", "capped"),
    }
    first = records[0]
    assert (first["status"], first["attempts"], first["completed"]) == ("timeout", 1, False)
    assert not np.isnan(sum(r["recall"] for r in records))
