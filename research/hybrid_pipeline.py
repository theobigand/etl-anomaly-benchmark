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
    ordered = np.sort(validation)
    if not len(ordered):
        raise ValueError("a tail probability needs validation scores")
    above = len(ordered) - np.searchsorted(ordered, scores)
    return (1.0 + above) / (len(ordered) + 1.0)


def combine(validation: Sequence[np.ndarray], scores: Sequence[np.ndarray]) -> np.ndarray:
    """Pipeline score of each load from the stages' validation and scored values, in one order."""
    pairs = zip(validation, scores, strict=True)
    return 1.0 - np.min([tail(v, s) for v, s in pairs], axis=0)


def alerts(validation: np.ndarray, scores: np.ndarray, budget: float) -> np.ndarray:
    """Scores above the validation quantile that leaves ``budget`` of the validation loads."""
    return np.asarray(scores) > np.quantile(validation, 1.0 - budget)


def conformal_p(validation: Sequence[np.ndarray], scores: Sequence[np.ndarray]) -> np.ndarray:
    """Pooled rank of each scored load (HYBRID_FOLLOWUP_PROTOCOL_2026-12-24).

    For each load the pool is the validation loads and that load, so both are ranked the same way:
    each member gets its smallest stage tail probability within the pool, and the load's value is
    the share of the pool at least as extreme. One stage gives the usual conformal p-value. Alerting
    at ``p <= budget`` holds the budget under exchangeability; ties count against alerting.
    """
    pairs = list(zip(validation, scores, strict=True))
    lengths = {len(v) for v, _ in pairs}
    if len(lengths) != 1 or 0 in lengths:
        raise ValueError("a pooled rank needs the same non-empty validation loads for every stage")
    out = np.empty(len(np.asarray(pairs[0][1])))
    for i in range(len(out)):
        pooled = [np.append(v, s[i]) for v, s in pairs]
        # counts at least as large; the pools have one size, so the minimum needs no division
        smallest = np.min([len(p) - np.searchsorted(np.sort(p), p) for p in pooled], axis=0)
        out[i] = np.mean(smallest <= smallest[-1])
    return out


def recall_at_false_alert_rate(faulty: np.ndarray, scores: np.ndarray, rate: float) -> float:
    """Recall on the ROC curve at one false-alert rate (retrospective: it uses the labels)."""
    faulty, scores = np.asarray(faulty, dtype=bool), np.asarray(scores, dtype=float)
    if faulty.all() or not faulty.any():
        raise ValueError("a ROC curve needs both classes")
    cuts = np.unique(scores)[::-1]
    x = [0.0] + [float((scores[~faulty] >= c).mean()) for c in cuts]
    y = [0.0] + [float((scores[faulty] >= c).mean()) for c in cuts]
    # of the points at one false-alert rate, the curve continues from the highest
    at = max(i for i in range(len(x)) if x[i] <= rate)
    if at == len(x) - 1 or x[at] == rate:
        return y[at]
    share = (rate - x[at]) / (x[at + 1] - x[at])
    return y[at] + share * (y[at + 1] - y[at])
