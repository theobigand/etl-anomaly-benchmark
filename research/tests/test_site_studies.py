"""The Explorer payload of the exploratory studies is traceable and consistent with its sources."""
# ruff: noqa: E501

from __future__ import annotations

import json
from pathlib import Path

import site_studies as ss

ROOT = Path(__file__).resolve().parents[2]


def payload():
    return ss.studies_payload(ROOT)


def by_key():
    return {s["key"]: s for s in payload()["studies"]}


def test_every_study_names_an_existing_registration_and_a_spec_digest():
    assert list(by_key()) == [
        "other_sources",
        "neural",
        "tuning",
        "fit_cap",
        "tuned_neural",
        "factorial",
        "rules_versus_models",
        "mechanism_sensitivity",
        "robustness_extension",
        "natural_telemetry",
        "natural_multi_dataset",
        "duplicate_detection",
        "performance_maps",
        "isolated_cost",
    ]
    for study in by_key().values():
        assert (ROOT / study["registration"]).is_file()
        assert study["results"] is None or (ROOT / study["results"]).is_file()
        assert len(study["spec_sha256"]) == 64
        assert study["evidence_class"] in ("injected", "measurement", "natural")


def test_run_counts_come_from_the_reconciliation_and_keep_failures_visible():
    ex = {k: by_key()[k]["execution"] for k in ("other_sources", "neural", "tuning")}
    assert (ex["other_sources"]["planned"], ex["other_sources"]["timed_out"]) == (1125, 0)
    assert (ex["neural"]["planned"], ex["neural"]["attempts"], ex["neural"]["timed_out"]) == (
        750,
        752,
        3,
    )
    assert (ex["tuning"]["planned"], ex["tuning"]["timed_out"], ex["tuning"]["without_result"]) == (
        2700,
        35,
        33,
    )


def test_contrasts_equal_the_analysis_files_and_carry_their_interval_level():
    neural = json.loads(
        (
            ROOT
            / "verification/evidence/exploratory-e6-neural-2026-12-20/analysis/neural_contrast_report.json"
        ).read_text()
    )
    first = by_key()["neural"]["contrasts"][0]
    mean, lo, hi = neural["registered:0.0"]["means"]["a"]
    assert (first["mean"], first["lo"], first["hi"]) == (mean, lo, hi)
    assert first["interval"].startswith("90%") and first["n"] == 25
    assert all(c["lo"] <= c["mean"] <= c["hi"] for s in by_key().values() for c in s["contrasts"])
    assert {c["reading"] for c in by_key()["tuning"]["contrasts"]} >= {
        "no detectable change",
        "improves",
    }


def test_the_later_studies_carry_their_analysis_counts_and_failures():
    ex = {k: by_key()[k]["execution"] for k in ("fit_cap", "tuned_neural", "factorial")}
    assert (ex["fit_cap"]["planned"], ex["fit_cap"]["timed_out"]) == (1248, 2)
    assert (ex["tuned_neural"]["planned"], ex["tuned_neural"]["timed_out"]) == (960, 0)
    assert (ex["factorial"]["planned"], ex["factorial"]["completed"]) == (1260, 1260)
    for key in ("fit_cap", "tuned_neural", "factorial"):
        study = by_key()[key]
        assert study["status"] == "analysed" and study["contrasts"] and study["per_detector"]
        assert study["results"] and study["design"]["tables"] > 0
    assert by_key()["fit_cap"]["limitations"] and "timed out" in " ".join(
        by_key()["fit_cap"]["limitations"]
    )


def test_inventory_rows_match_the_registry_and_the_gap_counts():
    inv = payload()["inventory"]
    assert len(inv["rows"]) == 20 and sum(inv["gap_counts"].values()) > 0
    assert {r["family"] for r in inv["rows"]} >= {"neural", "classical"}


def test_the_payload_equals_the_committed_explorer_data_so_a_changed_projection_is_noticed():
    committed = json.loads((ROOT / "site/public/data/exploratory_program.json").read_text())
    for key in payload():
        assert committed[key] == payload()[key], key


def test_the_comparison_and_cost_entries_read_their_committed_analyses():
    comparison, cost = by_key()["rules_versus_models"], by_key()["isolated_cost"]
    assert comparison["execution"]["planned"] == 538 and comparison["execution"]["attempts"] == 564
    assert (
        comparison["execution"]["timed_out"] == 0 and comparison["execution"]["without_result"] == 0
    )
    unequal = [c for c in comparison["contrasts"] if "unequal information" in c["label"]]
    assert unequal and all("Oracle" in c["label"] for c in unequal)
    assert cost["execution"]["planned"] == 560 and cost["execution"]["without_result"] == 0
    assert cost["evidence_class"] == "measurement" and cost["contrasts"] == []


def test_new_cards_read_their_numbers_from_the_committed_reports():
    cards = by_key()
    assert (
        cards["natural_multi_dataset"]["execution"]["planned"],
        cards["natural_multi_dataset"]["execution"]["without_result"],
    ) == (2152, 0)
    maps = json.loads(
        (ROOT / "verification/evidence/performance-maps-2026-12-23/maps.json").read_text()
    )
    knn = next(r for r in cards["performance_maps"]["per_detector"] if r["detector"] == "knn")
    cell = next(c for c in maps["breadth"][0]["cells"] if c["method"] == "knn")
    assert knn["recall_by_arm"][maps["breadth"][0]["mechanism"]] == cell["auroc"]["mean"]
    assert (
        cards["duplicate_detection"]["execution"]["completed"]
        == cards["duplicate_detection"]["execution"]["planned"]
    )
