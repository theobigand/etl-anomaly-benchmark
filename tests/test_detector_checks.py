"""The reliability checks report what a detector does; checked on two fast ones and a unit rule."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research"), str(ROOT / "tools")]

import detector_checks as dc  # noqa: E402
import detector_registry as dr  # noqa: E402


def test_every_numeric_detector_has_a_declared_optimiser():
    numeric = {n for n in dr.names() if not dr.spec(n).unit_protocol} | {"deep_svdd_seeded"}
    assert numeric == set(dc.OPTIMISER)


def test_a_deterministic_and_a_neighbour_detector_pass_the_checks():
    for name in ("zscore", "knn"):
        found = dc.numeric_checks(name)
        assert found["completed"] and found["finite"] and found["planted_roc_auc"] > 0.9
        assert found["rerun_max_difference"] == 0.0 and found["subset_max_difference"] < 1e-9
        assert found["convergence"] == "not applicable" and found["seeded"] is not None


def test_an_input_that_fails_is_named_and_a_unit_rule_runs_on_its_own_fixture():
    def refuse():
        raise ValueError("no")

    assert dc.attempt(refuse) == "refused: ValueError"
    assert dc.attempt(lambda: [1.0, float("nan")]) == "not finite"
    for name in ("sequence_constraints", "fk_integrity", "schema_path_rules"):
        found = dc.rule_checks(name)
        assert found["completed"] and found["rerun_identical"] and found["faults"] > 0


def test_full_rank_principal_components_are_reported_as_round_off():
    found = dc.numeric_checks("pca")["equally_correlated_columns"]
    assert found["components_kept"] == found["columns"] and found["scores_are_round_off"]
