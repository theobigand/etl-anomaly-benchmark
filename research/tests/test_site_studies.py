"""The Explorer payload of the exploratory studies is traceable and consistent with its sources."""
# ruff: noqa: E501

from __future__ import annotations

import json
from pathlib import Path

import site_studies as ss

ROOT = Path(__file__).resolve().parents[2]
PAYLOAD = ss.studies_payload(ROOT)
BY_KEY = {s["key"]: s for s in PAYLOAD["studies"]}


def test_every_study_names_an_existing_registration_and_a_spec_digest():
    assert list(BY_KEY) == [
        "other_sources",
        "neural",
        "tuning",
        "fit_cap",
        "tuned_neural",
        "factorial",
    ]
    for study in BY_KEY.values():
        assert (ROOT / study["registration"]).is_file()
        assert study["results"] is None or (ROOT / study["results"]).is_file()
        assert len(study["spec_sha256"]) == 64 and study["evidence_class"] == "injected"


def test_run_counts_come_from_the_reconciliation_and_keep_failures_visible():
    ex = {k: BY_KEY[k]["execution"] for k in ("other_sources", "neural", "tuning")}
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
    first = BY_KEY["neural"]["contrasts"][0]
    mean, lo, hi = neural["registered:0.0"]["means"]["a"]
    assert (first["mean"], first["lo"], first["hi"]) == (mean, lo, hi)
    assert first["interval"].startswith("90%") and first["n"] == 25
    assert all(c["lo"] <= c["mean"] <= c["hi"] for s in BY_KEY.values() for c in s["contrasts"])
    assert {c["reading"] for c in BY_KEY["tuning"]["contrasts"]} >= {
        "no detectable change",
        "improves",
    }


def test_the_later_studies_carry_their_analysis_counts_and_failures():
    ex = {k: BY_KEY[k]["execution"] for k in ("fit_cap", "tuned_neural", "factorial")}
    assert (ex["fit_cap"]["planned"], ex["fit_cap"]["timed_out"]) == (1248, 2)
    assert (ex["tuned_neural"]["planned"], ex["tuned_neural"]["timed_out"]) == (960, 0)
    assert (ex["factorial"]["planned"], ex["factorial"]["completed"]) == (1260, 1260)
    for key in ("fit_cap", "tuned_neural", "factorial"):
        study = BY_KEY[key]
        assert study["status"] == "analysed" and study["contrasts"] and study["per_detector"]
        assert study["results"] and study["design"]["tables"] > 0
    assert BY_KEY["fit_cap"]["limitations"] and "timed out" in " ".join(
        BY_KEY["fit_cap"]["limitations"]
    )


def test_inventory_rows_match_the_registry_and_the_gap_counts():
    inv = PAYLOAD["inventory"]
    assert len(inv["rows"]) == 20 and sum(inv["gap_counts"].values()) > 0
    assert {r["family"] for r in inv["rows"]} >= {"neural", "classical"}
