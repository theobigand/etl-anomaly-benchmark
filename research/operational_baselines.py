"""Statistical and classical operational baselines at a fixed alert budget (#178).

Baselines score point-in-time feature rows (``operational_features.snapshot``): a higher score is
more anomalous. ``FailureCount`` is a fixed rule, ``RobustZ`` standardises one feature with the
median and the median absolute deviation of the training rows, and ``Logistic`` is a classical
**supervised** model fitted on training rows labelled by the incident manifest; it is declared
supervised, never described as unsupervised. A row's score never reads the manifest.

The alert threshold is chosen on training runs only, so that at most ``budget`` per 1000 normal runs
raise an alert (``threshold_for_budget``). ``evaluate`` then counts on the test side: incidents
detected (an alert on one of its runs at or after its start), incidents missed, false alerts (an
alerted run that belongs to no incident), the detection delay of each detected incident (missed ones
are ``None``, censored, never dropped) and the number of incidents and normal runs behind each
figure. The unit of analysis is the incident. Synthetic operational scenarios only: nothing here
generalises to real operations. No benchmark view; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import operational_features as of

Row = Mapping[str, Any]
Unit = Mapping[str, Any]


def rows_at(events: Sequence[Mapping[str, Any]], decisions: Sequence[int]) -> list[dict]:
    """Feature rows at every decision time."""
    return [row for decision in decisions for row in of.snapshot(events, decision)]


def decision_times(events: Sequence[Mapping[str, Any]]) -> list[int]:
    """Every distinct event time of an attributed run event: the moments a monitor could look."""
    return sorted({e["timestamp"] for e in events if of.run_key(e)})


class FailureCount:
    """Fixed rule: the number of failed attempts of the run so far."""

    supervised = False

    def fit(self, rows: Sequence[Row], labels: Sequence[int] | None = None) -> FailureCount:
        return self

    def score(self, rows: Sequence[Row]) -> list[float]:
        return [float(r["failures"]) for r in rows]


class RobustZ:
    """Median and MAD of one feature on training rows; undefined values score zero."""

    supervised = False

    def __init__(self, feature: str = "elapsed_s") -> None:
        self.feature = feature
        self.center = self.scale = None

    def fit(self, rows: Sequence[Row], labels: Sequence[int] | None = None) -> RobustZ:
        values = np.array([r[self.feature] for r in rows if r[self.feature] is not None], float)
        if values.size == 0:
            raise ValueError(f"no training row defines {self.feature}")
        self.center = float(np.median(values))
        self.scale = float(np.median(np.abs(values - self.center))) or 1.0
        return self

    def score(self, rows: Sequence[Row]) -> list[float]:
        if self.center is None:
            raise ValueError("the baseline is not fitted")
        return [
            0.0
            if r[self.feature] is None
            else max(0.0, (r[self.feature] - self.center) / self.scale)
            for r in rows
        ]


NUMERIC = ("attempts", "failures", "transient_failures", "window_failures", "window_runs_started")


def _vector(row: Row) -> list[float]:
    elapsed = row["elapsed_s"]
    return [float(row[n]) for n in NUMERIC] + [
        0.0 if elapsed is None else float(elapsed),
        float(elapsed is None),
        float(row["seconds_since_failure"] is None),
        float(bool(row["open"])),
    ]


class Logistic:
    """Classical supervised baseline: logistic regression on the numeric features."""

    supervised = True

    def __init__(self) -> None:
        self.model = None

    def fit(self, rows: Sequence[Row], labels: Sequence[int] | None = None) -> Logistic:
        from sklearn.linear_model import LogisticRegression

        if labels is None or len(set(labels)) < 2:
            raise ValueError("a supervised baseline needs both classes in training")
        self.model = LogisticRegression(max_iter=1000, random_state=0).fit(
            np.array([_vector(r) for r in rows]), np.array(labels)
        )
        return self

    def score(self, rows: Sequence[Row]) -> list[float]:
        if self.model is None:
            raise ValueError("the baseline is not fitted")
        return [
            float(p) for p in self.model.predict_proba(np.array([_vector(r) for r in rows]))[:, 1]
        ]


def run_labels(rows: Sequence[Row], units: Sequence[Unit]) -> list[int]:
    """Evaluation or supervised-training labels: 1 when the row's run belongs to an incident."""
    incident_runs = {r for u in units if u["kind"] != "normal" for r in u["runs"]}
    return [int(r["run_key"] in incident_runs) for r in rows]


def peak_scores(rows: Sequence[Row], scores: Sequence[float]) -> dict[str, float]:
    peak: dict[str, float] = {}
    for row, score in zip(rows, scores, strict=True):
        peak[row["run_key"]] = max(peak.get(row["run_key"], float("-inf")), score)
    return peak


def threshold_for_budget(
    rows: Sequence[Row], scores: Sequence[float], units: Sequence[Unit], budget: float
) -> float:
    """Smallest threshold letting at most ``budget`` per 1000 training normal runs alert."""
    incident_runs = {r for u in units if u["kind"] != "normal" for r in u["runs"]}
    normal = sorted(v for k, v in peak_scores(rows, scores).items() if k not in incident_runs)
    if not normal:
        raise ValueError("no normal training run to set the alert budget on")
    allowed = int(budget * len(normal) / 1000)
    return normal[-allowed - 1] if allowed < len(normal) else normal[0]


def evaluate(
    rows: Sequence[Row], scores: Sequence[float], units: Sequence[Unit], threshold: float
) -> dict[str, Any]:
    """Incident-level detection of the test rows at ``threshold``."""
    alerts: dict[str, list[int]] = {}
    for row, score in zip(rows, scores, strict=True):
        if score > threshold:
            alerts.setdefault(row["run_key"], []).append(row["decision_ns"])
    incidents = [u for u in units if u["kind"] != "normal"]
    detected: dict[str, int] = {}
    for unit in incidents:
        times = [t for r in unit["runs"] for t in alerts.get(r, []) if t >= unit["start_ns"]]
        if times:
            detected[unit["unit_id"]] = min(times) - unit["start_ns"]
    incident_runs = {r for u in incidents for r in u["runs"]}
    normal_runs = {r["run_key"] for r in rows} - incident_runs
    false = sorted(k for k in alerts if k in normal_runs)
    return {
        "incidents": len(incidents),
        "detected": sorted(detected),
        "missed": sorted(u["unit_id"] for u in incidents if u["unit_id"] not in detected),
        "recall": len(detected) / len(incidents) if incidents else None,
        "delay_ns": {u["unit_id"]: detected.get(u["unit_id"]) for u in incidents},
        "normal_runs": len(normal_runs),
        "false_alerts": len(false),
        "false_alert_runs": false,
    }
