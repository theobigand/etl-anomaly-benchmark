import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import robustness_analysis as ra  # noqa: E402


def test_each_factor_cell_has_its_base_and_base_cells_have_none():
    assert ra.base_of(("shift", 4.0, 0.05, 0.0)) == ("shift", 4.0, 0.0, 0.0)
    assert ra.base_of(("missing_random", 0.0, 0.0, 0.1)) == ("missing_random", 0.0, 0.0, 0.0)
    assert ra.base_of(("shift", 6.0, 0.0, 0.0)) == ("shift", 4.0, 0.0, 0.0)
    assert ra.base_of(("shift_correlated", 8.0, 0.0, 0.0)) == ("shift_correlated", 4.0, 0.0, 0.0)
    assert ra.base_of(("shift", 4.0, 0.0, 0.0)) is None
    assert ra.base_of(("misaligned_fields_v2", 0.0, 0.0, 0.0)) is None


def run(cell, group, detector, value, outcome="completed"):
    metrics = {m: value for m in ra.METRICS} if outcome == "completed" else None
    return {
        "cell": cell,
        "group": group,
        "detector": detector,
        "outcome": outcome,
        "metrics": metrics,
    }


def test_contrasts_are_paired_by_table_with_exclusions_and_zero_for_failures():
    base, cell = ("shift", 4.0, 0.0, 0.0), ("shift", 4.0, 0.05, 0.0)
    found = []
    for i, group in enumerate("abcd"):
        for detector in ("knn", "ge_generic"):
            found.append(run(base, group, detector, 0.5))
            found.append(run(cell, group, detector, 0.8 if detector == "knn" else 0.5 + i * 0.001))
    found[1] = run(cell, "a", "knn", None, "not_applicable")
    out = {(c["metric"], c["detector"]): c for c in ra.contrasts(found, ra.base_of)}
    knn = out[("auroc", "knn")]
    assert knn["n"] == 3 and round(knn["mean"], 6) == 0.3 and knn["material"]
    assert not out[("auroc", "ge_generic")]["material"]
    assert round(out[("auroc", "learned_minus_rules")]["mean"], 2) == 0.3
    found[1] = run(cell, "a", "knn", None, "timeout")
    out = {(c["metric"], c["detector"]): c for c in ra.contrasts(found, ra.base_of)}
    assert out[("recall_over_ceiling", "knn")]["n"] == 4
    assert round(out[("recall_over_ceiling", "knn")]["mean"], 6) == 0.1
    assert out[("auroc", "knn")]["n"] == 3
    assert not out[("average_precision", "knn")]["material"]
