"""Alert thresholds that use past scores only (CALIBRATION_PROTOCOL_2026-12-24).

A day of rows gets one threshold, computed from the scores of earlier rows. No label enters any
deployable method; ``oracle`` reads labels and is an upper reference only.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import unit_temporal as ut

METHODS = ("fixed", "rolling7", "rolling30", "exponential", "censored7", "on_drift", "feedback")
QUANTILE = 0.99
WARMUP = 100  # past scores needed before a method may replace the stored fixed alerts
GAMMA = 0.005


def weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    """Smallest value whose cumulative normalised weight reaches ``q``."""
    order = np.argsort(values, kind="stable")
    total = np.cumsum(weights[order])
    at = int(np.searchsorted(total, q * total[-1] * (1 - 1e-12)))
    return float(values[order][min(at, len(values) - 1)])


def calibrate(
    scores: np.ndarray,
    fixed: np.ndarray,
    day: int,
    method: str,
    *,
    quantile: float = QUANTILE,
    warmup: int = WARMUP,
) -> dict[str, Any]:
    """Alerts of ``method`` on the scored rows, and the threshold where it replaced the fixed one.

    ``fixed`` are the stored alerts of the historical threshold; they stay in force until the method
    has ``warmup`` finite past scores. A row without a score raises no alert.
    """
    if method not in METHODS:
        raise ValueError(f"method is one of {METHODS}")
    scores = np.asarray(scores, dtype=float)
    alerts = np.asarray(fixed, dtype=bool).copy()
    threshold = np.full(len(scores), np.nan)
    if method == "fixed":
        return {"alerts": alerts, "threshold": threshold}
    level = 1.0 - quantile
    current, reference, checked = level, None, 0
    adopted: float | None = None
    for lo in range(0, len(scores), day):
        hi = min(lo + day, len(scores))
        finite = np.isfinite(scores[:lo])
        if method == "censored7":
            finite &= ~alerts[:lo]
        past = scores[:lo][finite]
        if len(past) >= warmup:
            limit = None
            if method in ("rolling7", "rolling30", "censored7"):
                days = 30 if method == "rolling30" else 7
                kept = scores[:lo][-days * day :][finite[-days * day :]]
                if len(kept) >= warmup:
                    limit = float(np.quantile(kept, quantile))
            elif method == "exponential":
                age = (lo - np.flatnonzero(finite)) / (7 * day)
                limit = weighted_quantile(past, 0.5**age, quantile)
            elif method == "feedback":
                recent = scores[:lo][-30 * day :][finite[-30 * day :]]
                limit = float(np.quantile(recent, float(np.clip(1.0 - current, 0.0, 1.0))))
            else:  # on_drift
                if reference is None:
                    reference = np.sort(past[: 7 * day])
                    window = min(day, len(reference))
                    rng = np.random.default_rng(0)
                    starts = rng.integers(0, len(reference) - window + 1, ut.DRIFT_RESAMPLES)
                    raw = past[: 7 * day]
                    null = [
                        ut.ks_statistic(reference, np.sort(raw[s : s + window])) for s in starts
                    ]
                    checked = float(np.quantile(null, 0.99))
                if ut.ks_statistic(reference, np.sort(past[-day:])) > checked:
                    recent = past[-7 * day :]
                    adopted, reference = float(np.quantile(recent, quantile)), np.sort(recent)
                limit = adopted
            if limit is not None:
                threshold[lo:hi] = limit
                alerts[lo:hi] = scores[lo:hi] > limit
        if method == "feedback":
            current += GAMMA * (level - float(alerts[lo:hi].mean()))
    return {"alerts": alerts, "threshold": threshold}


def oracle(
    scores: np.ndarray, labels: np.ndarray, day: int, quantile: float = QUANTILE
) -> np.ndarray:
    """Alerts from the same day's normal rows. Reads labels and the future: not deployable."""
    scores, labels = np.asarray(scores, dtype=float), np.asarray(labels, dtype=bool)
    alerts = np.zeros(len(scores), dtype=bool)
    for lo in range(0, len(scores), day):
        block = slice(lo, lo + day)
        normal = scores[block][~labels[block] & np.isfinite(scores[block])]
        if len(normal):
            alerts[block] = scores[block] > np.quantile(normal, quantile)
    return alerts
