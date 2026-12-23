"""One alert budget for several stages (TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23).

Each stage's score becomes its tail probability among the validation loads; the pipeline score is
one minus the smallest of them. The pipeline then has a single threshold at the same budget as each
component, set on the same clean validation loads. No label enters.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

#: pipeline name -> stages, in the order they would run
HYBRIDS = {
    "rules+knn": ("constraint_rules", "knn"),
    "rules+iforest": ("constraint_rules", "isolation_forest"),
    "rules+distance+knn": ("constraint_rules", "distribution_distance", "knn"),
}


def tail(validation: np.ndarray, scores: np.ndarray) -> np.ndarray:
    """(1 + validation scores at least as large) / (n + 1), per score."""
    ordered = np.sort(np.asarray(validation, dtype=float))
    if not len(ordered):
        raise ValueError("a tail probability needs validation scores")
    above = len(ordered) - np.searchsorted(ordered, np.asarray(scores, dtype=float), "left")
    return (1.0 + above) / (len(ordered) + 1.0)


def combine(validation: Sequence[np.ndarray], scores: Sequence[np.ndarray]) -> np.ndarray:
    """Pipeline score of each load from the stages' validation and scored values, in one order."""
    pairs = zip(validation, scores, strict=True)
    return 1.0 - np.min([tail(v, s) for v, s in pairs], axis=0)


def alerts(validation: np.ndarray, scores: np.ndarray, budget: float) -> np.ndarray:
    """Scores above the validation quantile that leaves ``budget`` of the validation loads."""
    return np.asarray(scores) > np.quantile(validation, 1.0 - budget)
