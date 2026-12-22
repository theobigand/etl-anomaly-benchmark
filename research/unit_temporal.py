"""Ordered evaluation: chronological, micro-batch and streaming scoring with drift and adaptation.

Every quantity used at a position comes from rows before it: transforms, detector fits, thresholds,
drift references and refits. Labels are never passed to this module's execution path; they enter
``evaluate`` only, after all alerts exist.

Modes: ``batch`` (the whole future block at once), ``micro_batch`` (blocks of ``batch_size`` rows)
and ``stream`` (one row at a time). Adaptation: ``frozen``; ``periodic`` (refit every
``retrain_every`` rows on the last ``window`` rows); ``drift`` (the same refit, when the drift
monitor fired on the previous block); ``incremental`` (``partial_fit`` after scoring, only for a
detector that has it). A run writes one JSON line per block and resumes from them.
"""

from __future__ import annotations

import hashlib
import json
import resource
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import ground_truth as gt
import numpy as np
import pandas as pd

MODES = ("batch", "micro_batch", "stream")
ADAPTATIONS = ("frozen", "periodic", "drift", "incremental")
FRACTIONS = (0.6, 0.2, 0.2)
MIN_BLOCK = 30
DRIFT_RESAMPLES = 200


class RunningZScore:
    """Largest absolute z-score; mean and variance are updated row by row (Welford)."""

    def fit(self, frame: pd.DataFrame) -> RunningZScore:
        self.n, self.mean, self.m2 = 0, np.zeros(frame.shape[1]), np.zeros(frame.shape[1])
        self.partial_fit(frame)
        return self

    def partial_fit(self, frame: pd.DataFrame) -> RunningZScore:
        for row in frame.to_numpy(dtype=float):
            self.n += 1
            delta = row - self.mean
            self.mean = self.mean + delta / self.n
            self.m2 = self.m2 + delta * (row - self.mean)
        return self

    def score(self, frame: pd.DataFrame) -> pd.Series:
        spread = np.sqrt(self.m2 / max(self.n, 1))
        spread[spread == 0] = 1.0
        z = np.abs((frame.to_numpy(dtype=float) - self.mean) / spread)
        return pd.Series(z.max(axis=1), index=frame.index)


def time_order(times: pd.Series) -> np.ndarray:
    """Positions in time order; equal timestamps keep their order of arrival."""
    if times.isna().any():
        raise ValueError("every row needs a timestamp")
    return np.argsort(times.to_numpy(), kind="stable")


def chrono_bounds(times: pd.Series, fractions: Sequence[float] = FRACTIONS) -> tuple[int, int]:
    """End of the fit block and of the calibration block; rows of one timestamp stay together."""
    if len(fractions) != 3 or not np.isclose(sum(fractions), 1.0) or min(fractions) <= 0:
        raise ValueError("three positive fractions that sum to 1")
    if not times.is_monotonic_increasing:
        raise ValueError("sort the rows by time first")
    values = times.to_numpy()
    cuts = []
    for share in (fractions[0], fractions[0] + fractions[1]):
        cut = int(round(len(values) * share))
        while 0 < cut < len(values) and values[cut] == values[cut - 1]:
            cut += 1
        cuts.append(cut)
    if not MIN_BLOCK <= cuts[0] <= cuts[1] - MIN_BLOCK <= len(values) - 2 * MIN_BLOCK:
        raise ValueError(f"every block needs at least {MIN_BLOCK} rows")
    return cuts[0], cuts[1]


class PastTransform:
    """Median imputation and standardisation fitted on the rows it is given."""

    def fit(self, frame: pd.DataFrame) -> PastTransform:
        self.median = frame.median().fillna(0.0)
        filled = frame.fillna(self.median)
        self.mean, self.std = filled.mean(), filled.std(ddof=0).replace(0.0, 1.0)
        return self

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        return (frame.fillna(self.median) - self.mean) / self.std


def ks_statistic(reference: np.ndarray, window: np.ndarray) -> float:
    """Two-sample Kolmogorov-Smirnov distance of two sorted samples.

    Both step functions only move at sample points, so the largest gap is at, or just before, a
    point of the window.
    """
    found = 0.0
    for side in ("left", "right"):
        a = np.searchsorted(reference, window, side) / len(reference)
        b = np.searchsorted(window, window, side) / len(window)
        found = max(found, float(np.abs(a - b).max()))
    return found


class DriftMonitor:
    """Largest per-column Kolmogorov-Smirnov distance of a window from the reference rows.

    The threshold is the ``quantile`` of the same distance over windows drawn from the reference
    itself, so no label and no later row is used.
    """

    def __init__(self, reference: pd.DataFrame, window: int, seed: int, quantile: float = 0.99):
        if not MIN_BLOCK <= window <= len(reference):
            raise ValueError(f"the drift window lies in [{MIN_BLOCK}, reference rows]")
        self.reference, self.window = reference, window
        self.sorted = {c: np.sort(reference[c].dropna().to_numpy()) for c in reference.columns}
        rng = np.random.default_rng(seed)
        starts = rng.integers(0, len(reference) - window + 1, DRIFT_RESAMPLES)
        null = [self.distance(reference.iloc[s : s + window]) for s in starts]
        self.threshold = float(np.quantile(null, quantile))

    def distance(self, rows: pd.DataFrame) -> float:
        found = 0.0
        for column in self.reference.columns:
            new = np.sort(rows[column].dropna().to_numpy())
            if not len(new):
                return 1.0  # a column that stopped arriving
            found = max(found, ks_statistic(self.sorted[column], new))
        return found

    def fired(self, rows: pd.DataFrame) -> bool:
        return self.distance(rows) > self.threshold


def _peak_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1048576 if sys.platform == "darwin" else 1024), 1)


class _Model:
    """Fit on ``[start, fit_end)``, threshold from ``[fit_end, end)``."""

    def __init__(self, x, make, start: int, fit_end: int, end: int, quantile: float):
        clock = time.perf_counter()
        self.start, self.fit_end, self.end = start, fit_end, end
        self.transform = PastTransform().fit(x.iloc[start:fit_end])
        self.detector = make().fit(self.transform.transform(x.iloc[start:fit_end]))
        calibration = self.score(x.iloc[fit_end:end])
        self.threshold = float(np.quantile(calibration, quantile))
        self.seconds = time.perf_counter() - clock

    def score(self, rows: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.detector.score(self.transform.transform(rows)), dtype=float)


def run(
    x: pd.DataFrame,
    times: pd.Series,
    make: Callable[[], Any],
    *,
    mode: str = "batch",
    adaptation: str = "frozen",
    batch_size: int = 100,
    retrain_every: int = 0,
    window: int = 0,
    drift_window: int = 0,
    quantile: float = 0.99,
    fractions: Sequence[float] = FRACTIONS,
    seed: int = 0,
    checkpoint: Path | None = None,
    stop_after: int | None = None,
) -> dict[str, Any]:
    """Score the future block in order. ``x`` is numeric and already sorted by ``times``."""
    if mode not in MODES or adaptation not in ADAPTATIONS:
        raise ValueError(f"mode is one of {MODES}, adaptation one of {ADAPTATIONS}")
    if mode == "batch" and adaptation != "frozen":
        raise ValueError("a single batch cannot adapt")
    if adaptation == "periodic" and retrain_every < 1:
        raise ValueError("periodic retraining needs retrain_every")
    if adaptation == "incremental" and not hasattr(make(), "partial_fit"):
        raise ValueError("this detector has no partial_fit: it does not learn incrementally")
    train_end, start = chrono_bounds(times, fractions)
    n = len(x)
    size = {"batch": n - start, "stream": 1, "micro_batch": batch_size}[mode]
    if size < 1:
        raise ValueError("batch_size is at least 1")
    window = window or start
    drift_window = drift_window or max(MIN_BLOCK, min(batch_size, train_end))
    monitor = DriftMonitor(x.iloc[:train_end], drift_window, seed)
    header = {
        "mode": mode,
        "adaptation": adaptation,
        "batch_size": size,
        "retrain_every": retrain_every,
        "window": window,
        "drift_window": drift_window,
        "quantile": quantile,
        "fractions": list(fractions),
        "seed": seed,
        "data_sha256": hashlib.sha256(
            pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()
        ).hexdigest(),
    }
    done: list[dict[str, Any]] = []
    if checkpoint is not None and checkpoint.exists():
        lines = [json.loads(line) for line in checkpoint.read_text().splitlines()]
        if lines and lines[0] != header:
            raise ValueError("the checkpoint belongs to another configuration or data")
        done = lines[1:]
    elif checkpoint is not None:
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        checkpoint.write_text(json.dumps(header) + "\n")

    def fit(lo: int) -> _Model:
        first = max(0, lo - window)
        cut = first + int((lo - first) * fractions[0] / (fractions[0] + fractions[1]))
        return _Model(x, make, first, cut, lo, quantile)

    first_model = done[-1]["model"] if done else [0, train_end, start]
    model = _Model(x, make, *first_model, quantile)
    if adaptation == "incremental":
        for record in done:
            model.detector.partial_fit(
                model.transform.transform(x.iloc[record["lo"] : record["hi"]])
            )
    checked = max((r["drift_checked_to"] for r in done), default=start)
    lo = done[-1]["hi"] if done else start
    made = 0
    while lo < n and (stop_after is None or made < stop_after):
        hi = min(lo + size, n)
        record: dict[str, Any] = {"lo": lo, "hi": hi, "status": "completed", "refit_seconds": 0.0}
        stale = adaptation == "periodic" and lo - model.end >= retrain_every
        stale = stale or (adaptation == "drift" and bool(done) and done[-1]["drift"])
        if stale:
            try:
                model = fit(lo)
                record["refit_seconds"] = round(model.seconds, 6)
            except Exception as error:  # the old model keeps serving; the failure is counted
                record["refit_error"] = f"{type(error).__name__}: {error}"
        clock = time.perf_counter()
        try:
            scores = model.score(x.iloc[lo:hi])
        except Exception as error:  # no score means no alert; the block stays in every denominator
            record["status"], record["error"] = "failed", f"{type(error).__name__}: {error}"
            scores = np.full(hi - lo, np.nan)
        record["score_seconds"] = round(time.perf_counter() - clock, 6)
        record["scores"] = [None if not np.isfinite(s) else float(s) for s in scores]
        record["alerts"] = [bool(s > model.threshold) for s in scores]
        record["threshold"] = model.threshold
        record["model"] = [model.start, model.fit_end, model.end]
        record["drift"], record["drift_checked_to"] = False, checked
        if hi - checked >= drift_window or (mode == "batch" and hi == n):
            record["drift"] = monitor.fired(x.iloc[max(start, hi - drift_window) : hi])
            checked = record["drift_checked_to"] = hi
        if adaptation == "incremental" and record["status"] == "completed":
            model.detector.partial_fit(model.transform.transform(x.iloc[lo:hi]))
        done.append(record)
        made += 1
        if checkpoint is not None:
            with checkpoint.open("a") as handle:
                handle.write(json.dumps(record) + "\n")
        lo = hi

    scores = np.array([np.nan if s is None else s for r in done for s in r["scores"]], dtype=float)
    per_row = [r["score_seconds"] / (r["hi"] - r["lo"]) for r in done]
    total = sum(r["score_seconds"] for r in done)
    return {
        "header": header,
        "complete": lo >= n,
        "future_start": start,
        "scores": scores,
        "alerts": np.array([a for r in done for a in r["alerts"]], dtype=bool),
        "drift_alarms": [r["hi"] for r in done if r["drift"]],
        "blocks": len(done),
        "failed_blocks": sum(r["status"] == "failed" for r in done),
        "refits": sum(r["refit_seconds"] > 0 for r in done),
        "cost": {
            "initial_fit_seconds": round(model.seconds, 6),
            "refit_seconds": round(sum(r["refit_seconds"] for r in done), 6),
            "score_seconds": round(total, 6),
            "rows_per_second": round(len(scores) / total, 1) if total else None,
            "latency_ms_p50": round(1000 * float(np.median(per_row)), 4) if per_row else None,
            "latency_ms_p99": round(1000 * float(np.quantile(per_row, 0.99)), 4)
            if per_row
            else None,
            "peak_memory_mb": _peak_mb(),
        },
    }


def evaluate(
    result: dict[str, Any],
    labels: np.ndarray,
    *,
    periods: int = 4,
    change_at: int | None = None,
    tolerance: float = 0.02,
    recovery_window: int = 100,
) -> dict[str, Any]:
    """Metrics of a finished run. ``labels`` cover every row; ``change_at`` is a row position."""
    if not result["complete"]:
        raise ValueError("evaluate a complete run")
    start = result["future_start"]
    y = np.asarray(labels, dtype=bool)[start:]
    alerts, scores = result["alerts"], result["scores"]
    if len(y) != len(alerts):
        raise ValueError("one label per row of the data")

    def share(mask: np.ndarray, within: np.ndarray) -> float | None:
        return float(mask[within].mean()) if within.any() else None

    events, i = [], 0
    while i < len(y):
        if y[i]:
            j = i
            while j < len(y) and y[j]:
                j += 1
            hits = np.flatnonzero(alerts[i:j])
            events.append(int(hits[0]) if len(hits) else None)
            i = j
        else:
            i += 1
    out: dict[str, Any] = {
        "recall": share(alerts, y),
        "false_alert_rate": share(alerts, ~y),
        "events": len(events),
        "events_detected": sum(d is not None for d in events),
        "median_delay_rows": float(np.median([d for d in events if d is not None]))
        if any(d is not None for d in events)
        else None,
        "false_alert_rate_by_period": [
            share(alerts[a], ~y[a]) for a in np.array_split(np.arange(len(y)), periods)
        ],
        "recall_by_period": [
            share(alerts[a], y[a]) for a in np.array_split(np.arange(len(y)), periods)
        ],
    }
    if y.any() and (~y).any():
        ranked = gt.metrics(
            pd.Series(scores, index=[str(k) for k in range(len(y))]),
            [str(k) for k in np.flatnonzero(y)],
            [str(k) for k in np.flatnonzero(alerts)],
        )
        out["auroc"], out["average_precision"] = ranked["auroc"], ranked["average_precision"]
    if change_at is not None:
        cut = change_at - start
        if not 0 < cut < len(y):
            raise ValueError("the change point lies inside the future block")
        before, after = np.arange(len(y)) < cut, np.arange(len(y)) >= cut
        fired = [d for d in result["drift_alarms"] if d > change_at]
        out["drift"] = {
            "delay_rows": fired[0] - change_at if fired else None,
            "false_alarms_before": sum(d <= change_at for d in result["drift_alarms"]),
            "recall_before": share(alerts, y & before),
            "recall_after": share(alerts, y & after),
            "false_alert_rate_before": share(alerts, ~y & before),
            "false_alert_rate_after": share(alerts, ~y & after),
        }
        # rows after the change until a trailing window is back near the earlier false-alert share
        target = (out["drift"]["false_alert_rate_before"] or 0.0) + tolerance
        clean = pd.Series(np.where(y, np.nan, alerts.astype(float)))
        trailing = clean.rolling(recovery_window, min_periods=recovery_window // 2).mean()
        above = trailing.iloc[cut:] > target
        out["drift"]["recovery_rows"] = (
            None
            if len(above) and bool(above.iloc[-1])
            else int(np.flatnonzero(above.to_numpy())[-1] + 1)
            if above.any()
            else 0
        )
    return out


def random_baseline(
    x: pd.DataFrame,
    labels: np.ndarray,
    make: Callable[[], Any],
    *,
    seed: int,
    quantile: float = 0.99,
    fractions: Sequence[float] = FRACTIONS,
) -> dict[str, Any]:
    """The same detector on a random split of the same rows: what ignoring time would report."""
    order = np.random.default_rng(seed).permutation(len(x))
    shuffled = x.iloc[order].reset_index(drop=True)
    stamps = pd.Series(np.arange(len(x)))
    result = run(shuffled, stamps, make, quantile=quantile, fractions=fractions, seed=seed)
    return evaluate(result, np.asarray(labels)[order])


SCENARIOS = ("stationary", "abrupt", "gradual", "seasonal", "prevalence", "variance", "schema")


def synthetic_series(
    scenario: str, seed: int, *, rows: int = 4000, columns: int = 3, change_at: int = 3600
) -> tuple[pd.DataFrame, pd.Series, np.ndarray, int | None]:
    """A series with a known change at ``change_at`` and spike anomalies throughout."""
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario is one of {SCENARIOS}")
    rng = np.random.default_rng(seed)
    values = rng.normal(size=(rows, columns))
    after = np.arange(rows) >= change_at
    if scenario == "abrupt":
        values[after] += 2.0
    elif scenario == "gradual":
        values += (np.clip((np.arange(rows) - change_at) / 200, 0, 1) * 2.0)[:, None]
    elif scenario == "seasonal":
        values += (after * 2.0 * np.sin(2 * np.pi * np.arange(rows) / 200))[:, None]
    elif scenario == "variance":
        values[after] *= 2.5
    rate = np.full(rows, 0.02)
    if scenario == "prevalence":
        rate[after] = 0.10
    labels = rng.random(rows) < rate
    values[labels, 0] += 8.0
    frame = pd.DataFrame(values, columns=[f"c{i}" for i in range(columns)])
    if scenario == "schema":
        frame.loc[after, f"c{columns - 1}"] = np.nan
    times = pd.Series(pd.date_range("2026-01-01", periods=rows, freq="min"))
    return frame, times, labels, None if scenario == "stationary" else change_at
