"""Numbers and decision rules the thesis states, checked against the evidence and the executed code."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from research.hybrid_pipeline import alerts

MATRIX = json.loads(
    (
        Path(__file__).resolve().parents[1]
        / "verification/evidence/coverage/group_coverage_matrix_2026-12-23.json"
    ).read_text()
)


def test_records_before_and_in_the_small_source_study_add_to_the_evaluated_total():
    counts = Counter(row["disposition"] for row in MATRIX["rows"])
    before = counts["pilot_evidence"] + sum(
        counts[f"exploratory_evaluation_e{n}"] for n in (1, 2, 3)
    )
    assert (before, counts["exploratory_evaluation_e4"]) == (94, 89)
    evaluated = [
        row
        for row in MATRIX["rows"]
        if row["disposition"] == "pilot_evidence" or row["disposition"].startswith("exploratory_")
    ]
    assert (len(evaluated), len({row["cluster"] for row in evaluated})) == (183, 182)


def test_the_batch_threshold_interpolates_and_is_strict():
    validation = np.arange(1.0, 21.0)
    assert np.isclose(np.quantile(validation, 0.95), 19.05)
    assert alerts(validation, np.array([19.02, 19.05, 19.06]), 0.05).tolist() == [
        False,
        False,
        True,
    ]
    assert round(100 * (1 - 19.05 / 21), 2) == 9.29
    assert [int(np.ceil(0.95 * (n + 1))) <= n for n in (16, 17, 18, 19, 20, 21)] == [False] * 3 + [
        True
    ] * 3
