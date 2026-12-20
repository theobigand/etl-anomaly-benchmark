"""The registered tuning analysis on constructed records and a constructed result folder."""

from __future__ import annotations

import json

import pytest

from tools import tuning_contrast_analysis as tc

ARM = tc.REGISTERED_ARM


def rec(group, detector, recall, arm=ARM, completed=True, **extra):
    return {
        "group": group, "detector": detector, "arm": arm, "recall": recall if completed else 0.0,
        "completed": completed, "status": "completed" if completed else "timeout", **extra,
    }  # fmt: skip


def panel(groups, default, tuned, extended, arm=ARM):
    out = []
    for g in groups:
        for b in tc.BASES:
            out += [
                rec(g, b, default, arm),
                rec(g, f"{b}_tuned", tuned, arm),
                rec(g, f"{b}_extended", extended, arm),
            ]
    return out


def test_the_reading_rule_names_improves_reduces_or_no_change():
    assert tc.reading({"lo90": 0.01, "hi90": 0.2}) == "improves"
    assert tc.reading({"lo90": -0.2, "hi90": -0.01}) == "reduces"
    assert tc.reading({"lo90": -0.1, "hi90": 0.1}) == "no detectable change"
    assert tc.reading({"lo90": None, "hi90": None}).startswith("undetermined")
    assert tc.interval([1.0, 2.0])["lo90"] is None
    ci = tc.interval([0.1, 0.2, 0.3, 0.4])
    assert ci["n"] == 4 and abs(ci["mean"] - 0.25) < 1e-12 and ci["lo90"] <= 0.25 <= ci["hi90"]


def test_paired_contrasts_are_means_over_the_bases_and_skip_incomplete_tables():
    rows = panel(["a", "b", "c"], 0.2, 0.3, 0.35)
    rows = [r for r in rows if not (r["group"] == "c" and r["detector"] == "lof_tuned")]
    by_group = tc.table(rows)[ARM]
    assert [round(x, 6) for x in tc.paired(by_group)] == [0.1, 0.1]
    assert [round(x, 6) for x in tc.paired(by_group, steps=("_extended", "_tuned"))] == [0.05, 0.05]


def test_a_failed_cell_counts_as_zero_in_the_denominator_and_not_in_complete_pairs():
    rows = panel(["a", "b", "c", "d"], 0.5, 0.6, 0.6)
    lost = {"recall": 0.0, "completed": False}
    rows = [r | lost if (r["group"], r["detector"]) == ("d", "knn_tuned") else r
            for r in rows]  # fmt: skip
    kept = tc.contrasts(rows)[ARM]["d1"]["pooled"]
    complete = tc.contrasts(rows, complete_only=True)[ARM]["d1"]["pooled"]
    assert kept["n"] == 4 and abs(kept["mean"] - (0.1 * 3 - 0.05) / 4) < 1e-9
    assert complete["n"] == 3 and abs(complete["mean"] - 0.1) < 1e-9


def test_diminishing_returns_compare_the_gain_per_added_configuration():
    flat = tc.contrasts(panel(list("abcd"), 0.2, 0.3, 0.31))[ARM]["diminishing_returns"]
    steep = tc.contrasts(panel(list("abcd"), 0.2, 0.21, 0.5))[ARM]["diminishing_returns"]
    assert flat["declared"] is True and steep["declared"] is False
    assert abs(flat["mean"] - (0.01 / 24 - 0.1 / 7)) < 1e-9


def trial(index, params, auc, seconds, status="ok"):
    return {"index": index, "params": params, "status": status, "auc": auc,
            "seconds": seconds, "peak_bytes": 100 * (index + 1), "error": None}  # fmt: skip


def test_inner_gain_and_the_cost_aware_counterfactual_use_the_stored_trials():
    trials = [
        trial(0, {}, 0.80, 1.0),
        trial(1, {"a": 1}, 0.90, 9.0),
        trial(2, {"a": 2}, 0.895, 2.0),
    ]
    assert abs(tc.inner_gain(trials, {"a": 1}) - 0.10) < 1e-12
    assert tc.inner_gain(trials, {}) == 0.0 and tc.inner_gain(trials, {"zzz": 1}) is None
    assert tc.inner_gain([trial(0, {}, 0.8, 1.0, "failed"), trials[1]], {"a": 1}) is None
    assert tc.cheapest_within(trials, 0.01)["index"] == 2
    assert tc.cheapest_within(trials, 0.0)["index"] == 1
    assert tc.cheapest_within([trial(1, {}, 0.5, 1.0, "not_run")], 0.01) is None


def test_seed_sensitivity_reports_sign_agreement_and_the_two_standard_deviations():
    runs = {
        "main": panel(list("abc"), 0.2, 0.30, 0.3),
        "seed2": panel(list("abc"), 0.2, 0.32, 0.3),
        "seed3": panel(list("abc"), 0.2, 0.28, 0.3),
    }
    out = tc.seed_sensitivity(runs)[f"{ARM}/d1"]
    assert out["cells"] == 12 and out["same_sign_share"] == 1.0
    assert abs(out["between_seed_sd"] - 0.02) < 1e-9 and out["between_table_sd"] == 0.0
    flipped = {**runs, "seed3": panel(list("abc"), 0.2, 0.10, 0.3)}
    assert tc.seed_sensitivity(flipped)[f"{ARM}/d1"]["same_sign_share"] == 0.0


def test_reproducibility_counts_identical_default_recalls_against_the_earlier_study():
    mine = panel(["a", "b"], 0.4, 0.5, 0.5)
    earlier = [rec("a", b, 0.4) for b in tc.BASES] + [rec("b", b, 0.41) for b in tc.BASES]
    assert tc.reproducibility(mine, {"records": earlier}) == {
        "identical": 4, "different": 4, "not_comparable": 0,
    }  # fmt: skip


def test_contrast_a_replaces_the_four_tunable_classical_detectors_by_their_variants():
    earlier = [
        rec("a", d, v)
        for d, v in (("zscore", 0.6), ("iqr", 0.5), ("ecod", 0.1), ("copod", 0.1), ("pca", 0.1))
    ]
    earlier += [rec("a", b, 0.4) for b in tc.BASES]
    mine = panel(["a"], 0.4, 0.55, 0.7)
    out = tc.contrast_a(mine, {"records": earlier})[ARM]
    assert [round(out[k]["mean"], 6) for k in ("default", "tuned", "extended")] == [0.2, 0.05, -0.1]


def write_run(folder, config, recall, selection=None):
    folder.mkdir(parents=True)
    result = {
        "config": config, "status": "completed", "recall_at_k": recall, "k": 2, "positives": 2,
        "units_scored": 6, "runtime": {"seconds": 1.5, "peak_rss_mb": 100.0},
        "detector_audit": {"settings": {"selection": selection}},
    }  # fmt: skip
    (folder / "result.json").write_text(json.dumps(result))
    (folder / "scores.csv").write_text("unit,score\n1,0.9\n2,0.8\n3,0.1\n4,0.2\n5,0.3\n6,0.4\n")
    (folder / "ground_truth.json").write_text(
        json.dumps({"truth": ["1", "6"], "alerts": ["1", "2"]})
    )


def test_load_keeps_every_expected_cell_and_reads_scores_and_attempt_status(tmp_path):
    spec = {
        "arms": [
            {"operator": "registered", "preprocessing": "pooled", "protocol": "P-TAB",
             "severity": 0.0}  # fmt: skip
        ],
        "detectors": ["iforest", "iforest_tuned"], "owner_seed": 1, "purpose": "exploratory",
        "participations": [{"category": "C1", "group": "g1", "protocol": "P-TAB"}], "study": "s",
    }  # fmt: skip
    rows = tc.cr.expand(spec)
    digest = tc.cr.config_for(rows[0], spec).digest()[:16]
    lost = tc.cr.config_for(rows[1], spec).digest()
    write_run(
        tmp_path / digest,
        rows[0] | {"groups": ["g1"], "operator": "registered", "severity": 0.0},
        0.5,
    )
    (tmp_path / "attempts.jsonl").write_text(
        json.dumps({"digest": lost, "status": "timeout"}) + "\n"
    )
    done, failed = tc.load(tmp_path, spec)
    assert done["completed"] and done["recall"] == 0.5 and done["seconds"] == 1.5
    assert abs(done["auc"] - 0.875) < 1e-9 and abs(done["false_share"] - 0.5) < 1e-9
    assert abs(done["lift"] - 1.5) < 1e-9
    assert (failed["status"], failed["recall"], failed["attempts"], failed["completed"]) == (
        "timeout",
        0.0,
        1,
        False,
    )
    assert tc.costs([done, failed])["iforest_tuned"]["not_completed"] == {"timeout": 1}


def test_transfer_correlates_the_inner_gain_with_the_outer_gain():
    def sel(gain):
        return {
            "trials": [trial(0, {}, 0.5, 1.0), trial(1, {"a": 1}, 0.5 + gain, 1.0)],
            "chosen": {"a": 1},
        }

    rows = []
    for g, gain, outer in (("a", 0.1, 0.3), ("b", 0.2, 0.1), ("c", 0.3, 0.0), ("d", 0.05, 0.4)):
        rows += [rec(g, "hbos", 0.2), rec(g, "hbos_tuned", 0.2 + outer, selection=sel(gain))]
    out = tc.transfer(rows)["_tuned"]
    assert out["runs"] == 4 and out["spearman"] == pytest.approx(-1.0)
    assert out["mean_inner_gain"] == pytest.approx(0.1625)


def test_diminishing_returns_skip_a_table_missing_a_step_instead_of_failing():
    records = panel(list("abcd"), 0.2, 0.3, 0.31)
    records = [
        r for r in records if not (r["group"] == "a" and r["detector"].endswith("_extended"))
    ]
    out = tc.contrasts(records, complete_only=True)[ARM]["diminishing_returns"]
    assert out["n"] == 3
