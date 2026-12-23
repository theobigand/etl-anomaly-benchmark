"""Label-free combination of stored detector scores (COMBINATION_PROTOCOL_2026-12-24).

Members are compared through their ranks inside the scored batch, so score scales never mix. This
reads the whole batch: batch mode only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

REDUNDANT = 0.9
RULES = ("mean_rank", "median_rank", "max_rank", "trimmed_rank", "agreement", "decorrelated")


def ranks(scores: pd.DataFrame) -> pd.DataFrame:
    """Each member's scores as ranks in [0, 1]; a missing score ranks lowest."""
    filled = scores.fillna(-np.inf)
    return filled.rank(method="average") / len(filled)


def decorrelated(ranked: pd.DataFrame, limit: float = REDUNDANT) -> list[str]:
    """Members in column order, dropping one whose ranks nearly repeat a kept one."""
    correlation = ranked.corr()
    kept: list[str] = []
    for name in ranked.columns:
        if not any(correlation.loc[name, other] > limit for other in kept):
            kept.append(name)
    return kept


def agreement_weights(ranked: pd.DataFrame) -> pd.Series:
    """Mean rank correlation of each member with the others, floored at zero."""
    correlation = ranked.corr().fillna(0.0)
    others = (correlation.sum() - np.diag(correlation)) / max(len(ranked.columns) - 1, 1)
    weights = others.clip(lower=0.0)
    return weights if weights.sum() > 0 else pd.Series(1.0, index=ranked.columns)


def combine(scores: pd.DataFrame, rule: str) -> pd.Series:
    """One score per row from the members (columns) of ``scores``."""
    if rule not in RULES:
        raise ValueError(f"rule is one of {RULES}")
    ranked = ranks(scores)
    if rule == "mean_rank":
        return ranked.mean(axis=1)
    if rule == "median_rank":
        return ranked.median(axis=1)
    if rule == "max_rank":
        return ranked.max(axis=1)
    if rule == "trimmed_rank":
        if ranked.shape[1] < 3:
            return ranked.mean(axis=1)
        total = ranked.sum(axis=1) - ranked.min(axis=1) - ranked.max(axis=1)
        return total / (ranked.shape[1] - 2)
    if rule == "agreement":
        weights = agreement_weights(ranked)
        return ranked.mul(weights, axis=1).sum(axis=1) / weights.sum()
    return ranked[decorrelated(ranked)].mean(axis=1)


def screened(rule_scores: pd.Series, learned: pd.Series) -> pd.Series:
    """Rows a rule flags come first; the learned score orders rows inside each group."""
    flagged = rule_scores.fillna(0) > 0
    order = learned.fillna(-np.inf).rank(method="average") / len(learned)
    return order + flagged.astype(float)
