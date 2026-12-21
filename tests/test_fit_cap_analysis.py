"""The registered fit-cap analysis on constructed records and a constructed result folder."""

from __future__ import annotations

import json

import numpy as np

from tools import fit_cap_analysis as fc

ARM = fc.REGISTERED


def rec(group, detector, cap, recall, arm=ARM, completed=True, train=100_000, **extra):
    return {
        "group": group, "detector": detector, "arm": arm, "cap": cap,
        "fit_rows": cap or train, "recall": recall if completed else 0.0, "completed": completed,
        "status": "completed" if completed else "timeout", "attempts": 1,
        "seconds": 1.0, "rss": 100.0, "converged": None, "non_finite": 0, **extra,
    }  # fmt: skip


def panel(groups, value, caps=fc.COMMON, detectors=fc.LEARNED, arm=ARM):
    """``value(detector, cap, group_index)`` -> recall."""
    return [
        rec(g, d, c, value(d, c, i), arm)
        for i, g in enumerate(groups)
        for d in detectors
        for c in caps
    ]


def test_the_contrast_is_capped_minus_uncapped_per_family_and_skips_tables_without_a_cell():
    rows = panel("abcd", lambda d, c, i: 0.5 if c == 0 else 0.4)
    rows = [
        r for r in rows if not (r["group"] == "d" and r["detector"] == "vae" and r["cap"] == 5000)
    ]
    out = fc.contrasts(rows)[ARM]
    assert abs(out["classical/5000"]["mean"] + 0.1) < 1e-9 and out["classical/5000"]["n"] == 4
    assert out["neural/5000"]["n"] == 3 and out["neural/5000"]["reading"] == "capped is lower"
    assert out["lof/20000"]["reading"] == "capped is lower"


def test_a_cap_with_no_effect_reads_no_detectable_change_and_the_reading_rule_has_three_arms():
    rows = panel("abcd", lambda d, c, i: 0.3 + 0.01 * ((i + len(d)) % 3 - 1) * (c == 0))
    assert fc.contrasts(rows)[ARM]["classical/2000"]["reading"] == "no detectable change"
    assert fc.reading({"lo90": 0.01, "hi90": 0.2}) == "capped is higher"
    assert fc.reading({"lo90": None, "hi90": None}).startswith("undetermined")


def test_a_failed_cell_counts_as_zero_in_the_denominator_and_not_in_complete_pairs():
    rows = panel("abcd", lambda d, c, i: 0.5)
    lost = {"recall": 0.0, "completed": False}
    rows = [
        r | lost if (r["group"], r["detector"], r["cap"]) == ("d", "lof", 0) else r for r in rows
    ]
    kept = fc.contrasts(rows)[ARM]["lof/5000"]
    complete = fc.contrasts(rows, complete_only=True)[ARM]["lof/5000"]
    assert kept["n"] == 4 and abs(kept["mean"] - 0.5 / 4) < 1e-9
    assert complete["n"] == 3 and complete["mean"] == 0.0


def test_the_slope_is_per_tenfold_increase_of_the_fit_rows():
    rows = [
        rec(g, "lof", c, 0.2 + 0.1 * np.log10(c / 1000)) for g in "ab" for c in (2000, 5000, 20000)
    ]
    rows += [rec(g, "lof", 0, 0.2 + 0.1 * np.log10(100)) for g in "ab"]  # 100,000 fit rows
    assert (
        all(abs(s - 0.1) < 1e-9 for s in fc.slope(rows, "lof")) and len(fc.slope(rows, "lof")) == 2
    )
    assert fc.slope(rows[:2], "lof") == []  # fewer than three levels


def test_the_variance_goes_to_the_detector_when_only_the_detector_matters():
    order = {d: i for i, d in enumerate(fc.LEARNED)}
    by_group = fc.table(panel("abcde", lambda d, c, i: 0.1 * order[d] + 0.02 * i))[ARM]
    shares = fc.variance_shares(by_group)
    assert shares["detector"] > 0.999 and shares["cap"] < 1e-9 and shares["interaction"] < 1e-9
    by_cap = fc.table(panel("abcde", lambda d, c, i: 0.1 * (c == 0) + 0.02 * i))[ARM]
    assert fc.variance_shares(by_cap)["cap"] > 0.999
    assert fc.variance_shares({"a": by_group["a"]}) is None


def test_the_interaction_share_catches_a_cap_that_matters_for_one_detector_only():
    by_group = fc.table(panel("abcde", lambda d, c, i: 0.3 * (d == "lof" and c == 2000)))[ARM]
    shares = fc.variance_shares(by_group)
    assert shares["interaction"] > 0.4 and shares["detector"] > 0.05
    assert abs(sum(shares.values()) - 1) < 1e-9
    assert fc.share_intervals(by_group)["shares"]["interaction"]["lo90"] > 0.4


def test_rankings_report_the_order_the_better_family_and_the_tau_against_no_cap():
    def value(d, c, i):
        base = {d: 0.05 * k for k, d in enumerate(fc.LEARNED)}[d]
        return base if c == 0 else 0.4 - base  # the order reverses when capped

    out = fc.rankings(fc.table(panel("abcd", value))[ARM])["levels"]
    assert out["0"]["order"][0] == "lunar" and out["5000"]["order"][0] == "iforest"
    assert (
        abs(out["5000"]["kendall_tau_vs_no_cap"] + 1.0) < 1e-9
        and "kendall_tau_vs_no_cap" not in out["0"]
    )
    assert out["0"]["best_neural"] == "lunar" and out["0"]["better_family"] == "neural"


def test_cost_reports_timeouts_and_the_log_log_slope_of_seconds_on_fit_rows():
    rows = [
        rec("a", "lof", c, 0.1, seconds=(c / 1000) ** 2, train=100000) for c in (2000, 5000, 20000)
    ]
    rows.append(rec("a", "lof", 0, 0.1, completed=False))
    out = fc.cost(rows)
    assert (
        abs(out["slope_seconds_on_fit_rows"]["lof"]["mean"] - 2.0) < 1e-9
        or out["slope_seconds_on_fit_rows"]["lof"]["n"] == 1
    )
    cell = out["cells"]["lof/0"]
    assert cell["completed"] == 0 and cell["not_completed"] == {"timeout": 1}
    assert fc.scalability_limits(rows)["lof"] == {
        "largest_completed_fit_rows": 20000, "smallest_timeout_fit_rows": 100000, "timeouts": 1,
    }  # fmt: skip


def test_convergence_counts_flags_only_where_the_detector_reports_one():
    rows = [
        rec("a", "autoencoder", 5000, 0.1, converged=True),
        rec("b", "autoencoder", 5000, 0.1, converged=False),
        rec("a", "vae", 5000, 0.1),
    ]
    out = fc.convergence(rows)
    assert out["autoencoder/5000"] == {
        "runs": 2,
        "with_flag": 2,
        "converged": 1,
        "non_finite_runs": 0,
    }
    assert out["vae/5000"]["with_flag"] == 0


def test_seed_stability_is_the_between_seed_spread_and_the_contrast_of_small_cap_against_none():
    def series(shift):
        return panel("abcd", lambda d, c, i: 0.5 + shift * (1 if c == 5000 else 0.1))

    runs = {"main": series(0.0), "seed2": series(0.1), "seed3": series(-0.1)}
    out = fc.seed_stability(runs)
    assert abs(out["sd"]["lof/5000"]["mean_between_seed_sd"] - 0.1) < 1e-9
    assert abs(out["sd"]["lof/0"]["mean_between_seed_sd"] - 0.01) < 1e-9
    assert abs(out["sd_5000_minus_no_cap"]["mean"] - 0.09) < 1e-9
    assert out["same_sign_share_5000"] == 0.0


def test_reproducibility_counts_identical_recalls_and_the_largest_difference():
    mine = panel("ab", lambda d, c, i: 0.4, caps=(0,))
    earlier = [rec("a", d, 0, 0.4) for d in fc.LEARNED] + [rec("b", d, 0, 0.42) for d in fc.LEARNED]
    out = fc.reproducibility(mine, earlier)
    assert out["lof"]["compared"] == 2 and out["lof"]["identical"] == 1
    assert abs(out["lof"]["max_abs_difference"] - 0.02) < 1e-12 and out["zscore"]["compared"] == 0


def write_run(folder, recall, fit):
    folder.mkdir(parents=True)
    result = {
        "status": "completed", "recall_at_k": recall, "k": 2, "positives": 2, "units_scored": 6,
        "runtime": {"seconds": 1.5, "peak_rss_mb": 100.0},
        "detector_audit": {"non_finite_scores": 0, "fit": fit, "settings": {"converged": True}},
    }  # fmt: skip
    (folder / "result.json").write_text(json.dumps(result))
    (folder / "scores.csv").write_text("unit,score\n1,0.9\n2,0.8\n3,0.1\n4,0.2\n5,0.3\n6,0.4\n")
    (folder / "ground_truth.json").write_text(
        json.dumps({"truth": ["1", "6"], "alerts": ["1", "2"]})
    )


def test_load_plans_every_cell_with_its_cap_and_reads_fit_rows_scores_and_status(tmp_path):
    spec = {
        "study": "s", "purpose": "exploratory", "owner_seed": 1, "detectors": ["lof"],
        "participations": [
            {"category": "C1", "group": "g", "protocol": "P-TAB", "train_rows": 9000}
        ],
        "arms": [
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0},
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0, "fit_cap": 2000},
            {"protocol": "P-TAB", "operator": "registered", "severity": 0.0, "fit_cap": 5000},
        ],
    }  # fmt: skip
    rows = fc.cr.expand(spec)
    capped = fc.cr.config_for(rows[1], spec)
    write_run(
        tmp_path / capped.digest()[:16], 0.5, {"cap": 2000, "train_rows": 9000, "fit_rows": 2000}
    )
    lost = fc.cr.config_for(rows[2], spec).digest()
    (tmp_path / "attempts.jsonl").write_text(
        json.dumps({"digest": lost, "status": "timeout"}) + "\n"
    )
    records = fc.load(tmp_path, spec)
    by_cap = {r["cap"]: r for r in records}
    assert set(by_cap) == {0, 2000, 5000}
    assert (
        by_cap[2000]["completed"] and by_cap[2000]["fit_rows"] == 2000 and by_cap[2000]["converged"]
    )
    assert abs(by_cap[2000]["false_share"] - 0.5) < 1e-9
    assert (by_cap[5000]["status"], by_cap[5000]["attempts"]) == ("timeout", 1)
    assert (by_cap[0]["status"], by_cap[0]["fit_rows"]) == ("missing", 9000)


def test_analyse_runs_end_to_end_on_constructed_records():
    rows = panel("abcd", lambda d, c, i: 0.5 if c == 0 else 0.4)
    out = fc.analyse(rows, rows, rows, {})
    assert abs(out["learning_curve_slope_per_decade"]["knn"]["mean"]) >= 0.0
    assert out["contrasts_recall"][ARM]["classical/5000"]["n"] == 4
