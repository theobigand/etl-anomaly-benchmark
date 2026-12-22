"""Label levels and the rules that move a label from one level to the next; plus the metrics.

Levels: cell (a value changed), row (any of its cells changed), window or batch (at least
``min_share`` of its rows are positive, or any row when ``min_share`` is 0). "Semantically
anomalous" is not derived here: it needs domain knowledge that neither the operator nor the data
carry, so it is never inferred from a change.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

import numpy as np
import pandas as pd

LABEL_DEFINITIONS = ("intended", "effective")


def changed_cells(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """Boolean cell mask over the rows of ``before``; missing to missing is not a change."""
    old = before.astype(object)
    new = after.iloc[: len(before)].astype(object)
    new.index, new.columns = old.index, old.columns
    return old.ne(new) & ~(old.isna() & new.isna())


def effective_rows(before: pd.DataFrame, after: pd.DataFrame, truth: list[str]) -> list[str]:
    """The labelled rows with at least one changed cell, in the order of ``truth``."""
    changed = changed_cells(before, after).any(axis=1)
    hit = {str(i) for i in changed.index[changed]}
    return [t for t in truth if t in hit]


def group_labels(
    positive: Iterable[str], groups: Mapping[str, Any], min_share: float = 0.0
) -> set[Any]:
    """Window or batch labels from row labels; ``groups`` maps every row id to its group."""
    if not 0 <= min_share <= 1:
        raise ValueError("min_share lies in [0, 1]")
    size: dict[Any, int] = {}
    for group in groups.values():
        size[group] = size.get(group, 0) + 1
    hits: dict[Any, int] = {}
    for row in set(positive):
        hits[groups[row]] = hits.get(groups[row], 0) + 1
    return {g for g, n in hits.items() if n >= min_share * size[g]}


def metrics(scores: pd.Series, truth: list[str], alerts: list[str]) -> dict[str, float | None]:
    """Budget and threshold-free metrics. A non-finite score leaves the ranking metrics empty."""
    from sklearn.metrics import average_precision_score, roc_auc_score

    positives = set(truth)
    label = np.array([unit in positives for unit in scores.index])
    values = scores.to_numpy(dtype=float)
    negatives = int((~label).sum())
    ranked = bool(np.isfinite(values).all() and label.any() and negatives)
    top = scores.sort_values(ascending=False, kind="stable").index[: len(positives)]
    false = len(set(alerts) - positives)
    return {
        "prevalence": float(label.mean()),
        "average_precision": float(average_precision_score(label, values)) if ranked else None,
        "auroc": float(roc_auc_score(label, values)) if ranked else None,
        "recall_at_positives": len(set(top) & positives) / len(positives) if ranked else None,
        "precision_at_budget": 1 - false / len(alerts) if alerts else None,
        "false_alert_rate": false / negatives if negatives else None,
    }
