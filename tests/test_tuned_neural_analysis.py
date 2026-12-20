"""The registered tuned-neural analysis on constructed records and a constructed result folder."""

from __future__ import annotations

import json

import numpy as np

from tools import tuned_neural_analysis as tn

ARM = tn.REGISTERED


def trial(index, params, auc, seconds=1.0, status="ok", converged=None):
    return {
        "index": index, "params": params, "status": status, "auc": auc, "seconds": seconds,
        "peak_bytes": 0, "error": None, "converged": converged,
    }  # fmt: skip


def rec(group, detector, recall, arm=ARM, completed=True, selection=None, **extra):
    return {
        "group": group, "detector": detector, "arm": arm, "recall": recall if completed else 0.0,
        "completed": completed, "status": "completed" if completed else "timeout", "attempts": 1,
        "seconds": 2.0, "rss": 300.0, "selection": selection, "converged": None, **extra,
    }  # fmt: skip


def selection(n_ok=8, chosen=None, gain=0.05, not_run=0, converged=None):
    trials = [trial(0, {}, 0.5, converged=converged)]
    trials += [trial(i, {"a": i}, 0.5 + gain, converged=converged) for i in range(1, n_ok)]
    trials += [trial(n_ok + i, {"a": 9}, None, 0.0, "not_run") for i in range(not_run)]
    return {"chosen": {"a": 1} if chosen is None else chosen, "trials": trials}


def panel(groups, default, lean, tuned, arm=ARM, n_lean=4, n_tuned=8):
    out = []
    for g in groups:
        for b in tn.NEURAL:
            out += [
                rec(g, b, default, arm),
                rec(g, f"{b}_lean", lean, arm, selection=selection(n_lean)),
                rec(g, f"{b}_tuned", tuned, arm, selection=selection(n_tuned)),
            ]
    return out


def test_contrasts_are_tuned_minus_default_lean_minus_default_and_tuned_minus_lean():
    out = tn.contrasts(panel("abcd", 0.2, 0.25, 0.4))[ARM]
    assert [round(out[k]["pooled"]["mean"], 6) for k in ("d1", "l1", "d2")] == [0.2, 0.05, 0.15]
    assert out["d1"]["pooled"]["reading"] == "improves" and out["d1"]["family_best"]["mean"] == 0.2
    assert set(out["d1"]["by_detector"]) == set(tn.NEURAL)


def test_a_failed_cell_counts_as_zero_in_the_denominator_and_not_in_complete_pairs():
    rows = panel("abcd", 0.5, 0.5, 0.6)
    lost = {"recall": 0.0, "completed": False, "status": "timeout"}
    rows = [r | lost if (r["group"], r["detector"]) == ("d", "lunar_tuned") else r for r in rows]
    kept = tn.contrasts(rows)[ARM]["d1"]["pooled"]
    complete = tn.contrasts(rows, complete_only=True)[ARM]["d1"]["pooled"]
    assert kept["n"] == 4 and abs(kept["mean"] - (0.1 * 3 + (0.1 * 3 - 0.5) / 4) / 4) < 1e-9
    assert complete["n"] == 3 and abs(complete["mean"] - 0.1) < 1e-9


def test_the_budget_sensitivity_uses_the_configurations_actually_evaluated():
    flat = tn.budget_sensitivity(panel("abcd", 0.2, 0.3, 0.31))  # 0.11/7 against 0.1/3
    assert abs(flat["mean"] - (0.11 / 7 - 0.1 / 3)) < 1e-9 and flat["declared"] is True
    cut = panel("abcd", 0.2, 0.3, 0.31, n_tuned=4)  # the same recalls at four evaluated: 0.11/3
    assert abs(tn.budget_sensitivity(cut)["mean"] - (0.11 / 3 - 0.1 / 3)) < 1e-9
    single = panel("abcd", 0.2, 0.3, 0.31, n_lean=1)  # a selection of one has no per-config gain
    assert tn.budget_sensitivity(single)["n"] == 0


def test_evaluated_counts_every_trial_that_was_not_skipped():
    assert tn.evaluated(rec("a", "vae_tuned", 0.1, selection=selection(5, not_run=3))) == 5
    assert tn.evaluated(rec("a", "vae", 0.1)) is None
    assert tn.evaluated(rec("a", "vae_tuned", 0.1, completed=False, selection=selection())) is None


def test_the_time_budget_reports_cut_selections_and_repeated_attempts():
    rows = [
        rec("a", "vae_tuned", 0.1, selection=selection(8)),
        rec("b", "vae_tuned", 0.1, selection=selection(3, not_run=5), attempts=2),
        rec("c", "vae_tuned", 0.0, completed=False),
    ]
    out = tn.time_budget(rows)["vae_tuned"]
    assert (out["cells"], out["completed"], out["not_completed"]) == (3, 2, {"timeout": 1})
    assert out["cut_by_time_limit"] == 1 and out["resumed_or_repeated_attempts"] == 1
    assert (
        out["median_configurations_evaluated"] == 5.5 and out["min_configurations_evaluated"] == 3
    )
    assert out["median_selection_seconds"] == 5.5


def test_convergence_counts_the_autoencoder_flags_of_trials_defaults_and_chosen_configurations():
    rows = [
        rec("a", "autoencoder", 0.1, converged=True),
        rec("b", "autoencoder", 0.1, converged=False),
        rec("a", "autoencoder_tuned", 0.1, selection=selection(3, converged=True)),
        rec("a", "vae_tuned", 0.1, selection=selection(3)),
    ]
    out = tn.convergence(rows)
    assert (
        out["autoencoder_default_runs_with_flag"],
        out["autoencoder_default_runs_converged"],
    ) == (2, 1)
    assert (out["autoencoder_trials_with_flag"], out["autoencoder_trials_converged"]) == (3, 3)
    assert (out["autoencoder_chosen_with_flag"], out["autoencoder_chosen_converged"]) == (1, 1)


def test_transfer_correlates_inner_and_outer_gain_and_default_choice_is_counted():
    rows = []
    for g, gain, outer in (("a", 0.1, 0.3), ("b", 0.2, 0.1), ("c", 0.3, 0.0), ("d", 0.05, 0.4)):
        rows += [
            rec(g, "vae", 0.2),
            rec(g, "vae_tuned", 0.2 + outer, selection=selection(3, gain=gain)),
        ]
    out = tn.transfer(rows)["_tuned"]
    assert out["runs"] == 4 and abs(out["mean_inner_gain"] - 0.1625) < 1e-9 and out["spearman"] < 0
    rows.append(rec("e", "vae_tuned", 0.2, selection=selection(3, chosen={})))
    assert tn.default_selected_share(rows)["vae_tuned"] == {"runs": 5, "default_chosen": 1}


def test_seed_sensitivity_compares_the_between_seed_and_between_table_spread():
    def series(shift):
        return panel("abcd", 0.2, 0.2, 0.3 + shift)

    out = tn.seed_sensitivity({"main": series(0.0), "seed2": series(0.05), "seed3": series(-0.05)})[
        ARM
    ]
    assert out["cells"] == 16 and abs(out["between_seed_sd"] - 0.05) < 1e-9
    assert out["same_sign_share"] == 1.0 and abs(out["between_table_sd"]) < 1e-9


def test_neural_against_classical_tuning_uses_the_shared_tables_and_arms():
    neural = panel("abc", 0.2, 0.2, 0.4)
    classical = [
        rec(g, f"{b}{s}", 0.3 + (0.1 if s else 0.0))
        for g in "abc"
        for b in tn.TUNED_CLASSICAL
        for s in ("", "_tuned")
    ]
    out = tn.neural_vs_classical(neural, classical)[ARM]
    assert out["tables"] == 3 and abs(out["neural_d1"]["mean"] - 0.2) < 1e-9
    assert abs(out["classical_d1"]["mean"] - 0.1) < 1e-9
    assert abs(out["neural_minus_classical"]["mean"] - 0.1) < 1e-9


def test_contrast_b_is_the_best_classical_minus_the_best_neural_with_and_without_tuning():
    classical = []
    for g in "abc":
        classical += [rec(g, d, 0.5) for d in tn.CLASSICAL]
        classical += [rec(g, f"{d}_tuned", 0.6) for d in tn.TUNED_CLASSICAL]
    out = tn.contrast_b(panel("abc", 0.2, 0.2, 0.4), classical)[ARM]
    assert (
        abs(out["default_both"]["mean"] - 0.3) < 1e-9
        and abs(out["tuned_both"]["mean"] - 0.2) < 1e-9
    )


def test_load_adds_the_convergence_flag_of_the_final_model(tmp_path):
    spec = {
        "study": "s", "purpose": "exploratory", "owner_seed": 1, "detectors": ["autoencoder"],
        "participations": [{"category": "C1", "group": "g", "protocol": "P-TAB"}],
        "arms": [{"protocol": "P-TAB", "operator": "registered", "severity": 0.0}],
    }  # fmt: skip
    row = tn.tca.cr.expand(spec)[0]
    folder = tmp_path / tn.tca.cr.config_for(row, spec).digest()[:16]
    folder.mkdir()
    result = {
        "status": "completed", "recall_at_k": 0.5, "k": 2, "positives": 2, "units_scored": 6,
        "runtime": {"seconds": 1.0, "peak_rss_mb": 10.0},
        "detector_audit": {"settings": {"converged": False}},
    }  # fmt: skip
    (folder / "result.json").write_text(json.dumps(result))
    (folder / "scores.csv").write_text("unit,score\n1,0.9\n2,0.8\n3,0.1\n4,0.2\n5,0.3\n6,0.4\n")
    (folder / "ground_truth.json").write_text(json.dumps({"truth": ["1", "6"], "alerts": []}))
    (record,) = tn.load(tmp_path, spec)
    assert (
        record["completed"] and record["converged"] is False and np.isclose(record["recall"], 0.5)
    )
