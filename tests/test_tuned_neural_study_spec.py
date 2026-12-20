"""The tuned-neural study specs: committed files equal the generator, panel clear of the reserve."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT))

import campaign_runner as cr  # noqa: E402
import detector_registry as dr  # noqa: E402

from tools import tuned_neural_study_spec as spec_tool  # noqa: E402

EVIDENCE = ROOT / "verification/evidence"
FIFTH = json.loads((EVIDENCE / "exploratory-e5-non-uci-2026-12-19/study_spec.json").read_text())
RESERVE = json.loads(
    (EVIDENCE / "exploratory-e5-non-uci-2026-12-19/reserved_holdout.json").read_text()
)
DIR = EVIDENCE / "exploratory-e9-tuned-neural-2026-12-20"
MAIN = json.loads((DIR / "study_spec.json").read_text())
SIZES = {p["group"]: p["train_rows"] for p in MAIN["participations"]}


def test_every_planned_detector_is_constructible_and_the_panel_is_clear_of_the_reserve():
    assert set(MAIN["detectors"]) <= set(dr.executor_table())
    assert not set(SIZES) & set(RESERVE["clusters"])
    assert max(SIZES.values()) <= spec_tool.MAX_TRAIN_ROWS and len(SIZES) == 16


def test_committed_specs_equal_the_generator_output_and_the_planned_counts():
    counts = {}
    for series, name in (
        ("main", "study_spec"),
        ("seed2", "study_spec_seed2"),
        ("seed3", "study_spec_seed3"),
    ):
        committed = json.loads((DIR / f"{name}.json").read_text())
        assert committed == spec_tool.build(series, FIFTH, SIZES)
        counts[series] = len(cr.expand(committed))
    assert counts == {"main": 576, "seed2": 192, "seed3": 192}


def test_replicates_use_the_smallest_tables_and_the_seeds_of_the_tuning_study():
    seed2 = json.loads((DIR / "study_spec_seed2.json").read_text())
    smallest = sorted(SIZES, key=lambda g: (SIZES[g], g))[: spec_tool.REPLICATE_TABLES]
    assert [p["group"] for p in seed2["participations"]] == smallest
    tuning = EVIDENCE / "exploratory-e7-tuning-2026-12-20"
    for series in ("seed2", "seed3"):
        theirs = json.loads((tuning / f"study_spec_{series}.json").read_text())
        assert theirs["owner_seed"] == spec_tool.OWNER_SEEDS[series]
