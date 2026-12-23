"""Calendar splits and past-only representations (TEMPORAL_QUALITY_HYBRID_PROTOCOL_2026-12-23).

Everything computed at a row uses that row and earlier rows only. No function reads a label except
``monthly_auroc``, which evaluates scores that already exist.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

MIN_FIT = pd.Timedelta(days=28)
MIN_EVAL = pd.Timedelta(days=7)
CLIP = 20.0
SEED = 20261223
RESAMPLES = 1000


def calendar_folds(times: pd.Series, rows_per_hour: int) -> list[tuple[str, int, int, int]]:
    """(month, fit end, threshold end, evaluation end) rows; rows before the fit end train.

    The threshold month is the calendar month before the evaluated one. Positions of anomalies
    never enter.
    """
    if not times.is_monotonic_increasing:
        raise ValueError("sort the rows by time first")
    month = times.dt.strftime("%Y-%m").to_numpy()
    starts = [0, *(np.flatnonzero(month[1:] != month[:-1]) + 1), len(month)]
    enough = MIN_EVAL / pd.Timedelta(hours=1) * rows_per_hour
    out = []
    for i in range(2, len(starts) - 1):
        fit_end, cal_end, end = starts[i - 1], starts[i], starts[i + 1]
        if times.iloc[fit_end] - times.iloc[0] >= MIN_FIT and end - cal_end >= enough:
            out.append((str(month[cal_end]), int(fit_end), int(cal_end), int(end)))
    return out


def residual(x: pd.DataFrame, rows_per_hour: int) -> pd.DataFrame:
    """Distance of each value from the mean of the previous seven days, in their deviations."""
    window = 7 * 24 * rows_per_hour
    past = x.shift(1).rolling(window, min_periods=24 * rows_per_hour)
    spread = past.std().replace(0.0, np.nan)
    return ((x - past.mean()) / spread).clip(-CLIP, CLIP)


def smooth(scores: np.ndarray, rows: int) -> np.ndarray:
    """Mean of the last ``rows`` scores, the current one included."""
    return pd.Series(scores).rolling(rows, min_periods=1).mean().to_numpy()


def service_signals(chunks: Iterable[pd.DataFrame]) -> pd.DataFrame:
    """Per data centre: requests by status class, latency mean and maximum, server-error share.

    Columns are named ``datacenterN_..._CODE_endpointM_STAT``; a code of -1 is the class ``none``.
    ``chunks`` are column groups of one table, so the sums never need all columns at once.
    """
    total: dict[str, pd.Series] = {}

    def add(name: str, value: pd.Series) -> None:
        total[name] = total[name].add(value) if name in total else value

    top: dict[str, pd.Series] = {}
    for chunk in chunks:
        for column in chunk.columns:
            parts = column.split("_")
            stem, stat = "_".join(parts[:-1]), parts[-1]
            if stat != "count":
                continue
            centre, code = parts[0], parts[-3]
            kind = "none" if code == "-1" else f"{code[0]}xx"
            count = chunk[column].fillna(0.0)
            add(f"{centre}__requests_{kind}", count)
            average = chunk.get(f"{stem}_avg")
            if average is not None:
                add(f"{centre}__latency_sum", (average * chunk[column]).fillna(0.0))
                add(f"{centre}__latency_weight", count.where(average.notna(), 0.0))
            peak = chunk.get(f"{stem}_max")
            if peak is not None:
                name = f"{centre}__latency_max"
                top[name] = np.fmax(top[name], peak) if name in top else peak
    out = pd.DataFrame(total | top)
    for centre in sorted({name.split("__")[0] for name in out.columns}):
        requests = out.filter(like=f"{centre}__requests_")
        errors = out.get(f"{centre}__requests_5xx", 0.0)
        out[f"{centre}__error_share"] = errors / requests.sum(axis=1).replace(0.0, np.nan)
        if f"{centre}__latency_weight" in out:
            weight = out.pop(f"{centre}__latency_weight").replace(0.0, np.nan)
            out[f"{centre}__latency_mean"] = out.pop(f"{centre}__latency_sum") / weight
    return out[sorted(out.columns)]


class LinearForecast:
    """Ridge forecast of every signal from all signals of the previous row.

    The score is the largest standardised forecast error. The first row of a scored block uses the
    last row seen before it, given by ``previous``.
    """

    RIDGE = 1.0

    def fit(self, frame: pd.DataFrame) -> LinearForecast:
        values = frame.to_numpy(dtype=float)
        if len(values) < 3:
            raise ValueError("a forecast needs at least three rows")
        before = np.column_stack([np.ones(len(values) - 1), values[:-1]])
        penalty = self.RIDGE * np.eye(before.shape[1])
        penalty[0, 0] = 0.0
        self.weights = np.linalg.solve(before.T @ before + penalty, before.T @ values[1:])
        error = values[1:] - before @ self.weights
        spread = error.std(axis=0)
        self.spread = np.where(spread > 0, spread, 1.0)
        self.previous = values[-1]
        return self

    def score(self, frame: pd.DataFrame) -> np.ndarray:
        values = frame.to_numpy(dtype=float)
        before = np.vstack([self.previous, values[:-1]])
        expected = np.column_stack([np.ones(len(values)), before]) @ self.weights
        return np.abs((values - expected) / self.spread).max(axis=1)


def monthly_auroc(folds: list[tuple[np.ndarray, np.ndarray]]) -> float | None:
    """Area under the ROC curve per month, weighted by the positive rows of the month."""
    total = weight = 0.0
    for score, label in folds:
        positives = int(label.sum())
        if 0 < positives < len(label):
            total += positives * roc_auc_score(label, score)
            weight += positives
    return total / weight if weight else None


def auroc_difference(
    a: list[tuple[np.ndarray, np.ndarray]],
    b: list[tuple[np.ndarray, np.ndarray]],
    block: int,
    resamples: int = RESAMPLES,
) -> dict[str, float] | None:
    """``monthly_auroc(a) - monthly_auroc(b)`` with a 95% interval over blocks within months."""
    point_a, point_b = monthly_auroc(a), monthly_auroc(b)
    if point_a is None or point_b is None:
        return None
    rng = np.random.default_rng(SEED)
    found = []
    for _ in range(resamples):
        left, right = [], []
        for (score_a, label), (score_b, other) in zip(a, b, strict=True):
            if not np.array_equal(label, other):
                raise ValueError("paired scores need the same rows")
            starts = np.arange(0, len(label), block)
            picked = rng.choice(starts, len(starts))
            rows = np.concatenate([np.arange(s, min(s + block, len(label))) for s in picked])
            left.append((score_a[rows], label[rows]))
            right.append((score_b[rows], label[rows]))
        x, y = monthly_auroc(left), monthly_auroc(right)
        if x is not None and y is not None:
            found.append(x - y)
    lo, hi = np.quantile(found, [0.025, 0.975])
    return {"difference": point_a - point_b, "lo95": float(lo), "hi95": float(hi)}
