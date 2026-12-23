"""The deployed run-incident model of the reference scenario and its lifecycle (#355, #359).

Requirement: decide, from the telemetry and data-quality observations of one pipeline run, whether
an incident should be raised. The decision is consumed by ``incident_diagnosis`` and the console.

A model is a small JSON document (no pickle) whose version is the digest of its content. The
champion starts as a hand-written rule score; a logistic challenger replaces it only through
``gate``. Monitoring compares a window of new runs with the training reference and can ask for a
retraining, which goes through the same gate; a drift signal alone never promotes anything. A
champion file that is missing or altered falls back to the previous version, then to the rules.

Synthetic operational scenarios only; no benchmark view is read and no benchmark detector is fitted.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import multimodal_fusion as mf
import numpy as np
import operational_corpus as oc
import operational_features as of
from sklearn.linear_model import LogisticRegression

FEATURES = tuple(
    (group, name)
    for group, names in (
        ("data_quality", ("null_fraction", "duplicate_fraction", "schema_drift_columns")),
        ("data_quality", ("constraint_fail_rate", "freshness_lag_s", "psi_numeric_shift")),
        ("metrics", ("duration_s", "mem_pct", "cpu_pct", "retries", "exporter_drops")),
        ("traces", ("span_duration_s", "span_error")),
        ("logs_structured", ("error_events", "warning_events", "retries_logged")),
    )
    for name in names
)
BUDGET = 0.05  # false alerts among normal validation runs
MAX_MS_PER_RUN = 5.0
MIN_INCIDENTS = 30
PSI_LIMIT = 0.25
RECALL_DROP = 0.1

Rows = Sequence[Mapping[str, Any]]
Labels = Mapping[str, Mapping[str, Any]]


def matrix(rows: Rows) -> np.ndarray:
    values = [[float(r[g][n]) for g, n in FEATURES] for r in rows]
    return np.array(values, dtype=float).reshape(-1, len(FEATURES))


def truth(rows: Rows, labels: Labels) -> np.ndarray:
    return np.array([int(labels[r["episode_id"]]["is_incident"]) for r in rows])


def version_of(model: Mapping[str, Any]) -> str:
    body = {k: v for k, v in model.items() if k != "version"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def score(model: Mapping[str, Any], rows: Rows) -> np.ndarray:
    if model["kind"] == "rules":
        return np.array([mf._dq_score(r)[0] + mf._metrics_traces_score(r)[0] for r in rows])
    z = (matrix(rows) - np.array(model["mean"])) / np.array(model["std"])
    return 1.0 / (1.0 + np.exp(-(z @ np.array(model["coef"]) + model["intercept"])))


def train(kind: str, fit: Rows, calibrate: Rows, labels: Labels) -> dict[str, Any]:
    """Fit on ``fit``; set the alert threshold on the normal runs of ``calibrate``."""
    model: dict[str, Any] = {"kind": kind, "features": [f"{g}.{n}" for g, n in FEATURES]}
    x = matrix(fit)
    model["mean"] = x.mean(axis=0).tolist()
    model["std"] = np.where(x.std(axis=0) > 1e-9, x.std(axis=0), 1.0).tolist()
    model["training_digest"] = hashlib.sha256(
        "".join(sorted(r["payload_digest"] for r in fit)).encode()
    ).hexdigest()
    if kind == "logistic":
        z = (x - x.mean(axis=0)) / np.array(model["std"])
        clf = LogisticRegression(max_iter=1000).fit(z, truth(fit, labels))
        model["coef"] = clf.coef_[0].tolist()
        model["intercept"] = float(clf.intercept_[0])
    elif kind != "rules":
        raise ValueError(f"unknown model kind: {kind}")
    normal = score(model, calibrate)[truth(calibrate, labels) == 0]
    if not len(normal):
        raise ValueError("no normal run to set the threshold on")
    model["threshold"] = float(np.quantile(normal, 1.0 - BUDGET, method="higher"))
    model["version"] = version_of(model)
    return model


def evaluate(model: Mapping[str, Any], rows: Rows, labels: Labels) -> dict[str, Any]:
    started = time.perf_counter()
    flagged = score(model, rows) > model["threshold"]
    elapsed = time.perf_counter() - started
    y = truth(rows, labels)
    incidents, normal = int((y == 1).sum()), int((y == 0).sum())
    return {
        "version": model["version"],
        "incidents": incidents,
        "normal": normal,
        "recall": float(flagged[y == 1].mean()) if incidents else 0.0,
        "false_alert_rate": float(flagged[y == 0].mean()) if normal else 0.0,
        "ms_per_run": 1000.0 * elapsed / max(1, len(rows)),
    }


def gate(champion: Mapping[str, Any], challenger: Mapping[str, Any]) -> dict[str, Any]:
    """Explicit promotion criteria, on two evaluations of the same validation runs."""
    checks = {
        "enough_incidents": challenger["incidents"] >= MIN_INCIDENTS,
        "false_alerts_within_budget": challenger["false_alert_rate"] <= 2 * BUDGET,
        "latency_within_limit": challenger["ms_per_run"] <= MAX_MS_PER_RUN,
        "not_worse": challenger["recall"] >= champion["recall"],
        "better": challenger["recall"] > champion["recall"]
        or challenger["false_alert_rate"] < champion["false_alert_rate"],
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "champion": dict(champion),
        "challenger": dict(challenger),
    }


class Registry:
    """Versions on disk, one champion and the one before it; every change is appended to history."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "versions").mkdir(parents=True, exist_ok=True)
        self.index = root / "registry.json"

    def state(self) -> dict[str, Any]:
        if not self.index.is_file():
            return {"champion": None, "previous": None, "history": []}
        return json.loads(self.index.read_text())

    def _write(self, path: Path, document: Mapping[str, Any]) -> None:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(document, indent=1, sort_keys=True) + "\n")
        os.replace(temporary, path)

    def add(self, model: Mapping[str, Any]) -> str:
        if model["version"] != version_of(model):
            raise ValueError("the version does not match the model content")
        self._write(self.root / "versions" / f"{model['version']}.json", model)
        return str(model["version"])

    def load(self, version: str) -> dict[str, Any]:
        model = json.loads((self.root / "versions" / f"{version}.json").read_text())
        if version_of(model) != version or model["version"] != version:
            raise ValueError(f"model {version} was altered")
        return model

    def _move(self, state: dict[str, Any], champion: str, event: Mapping[str, Any]) -> None:
        state["previous"], state["champion"] = state["champion"], champion
        state["history"].append({**event, "champion": champion, "at": time.time()})
        self._write(self.index, state)

    def promote(self, version: str, evidence: Mapping[str, Any]) -> None:
        """The first champion needs no comparison; every later one needs a passed gate."""
        state = self.state()
        self.load(version)
        if state["champion"] is not None and not (
            evidence.get("passed")
            and evidence["challenger"]["version"] == version
            and evidence["champion"]["version"] == state["champion"]
        ):
            raise ValueError("promotion needs a passed gate against the current champion")
        self._move(state, version, {"action": "promote", "evidence": dict(evidence)})

    def rollback(self, reason: str) -> str:
        state = self.state()
        if state["previous"] is None:
            raise ValueError("there is no previous champion to return to")
        self.load(state["previous"])
        self._move(state, state["previous"], {"action": "rollback", "reason": reason})
        return str(self.state()["champion"])

    def serving(self, fallback: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
        """The model to serve and where it came from: champion, previous or the fallback."""
        state = self.state()
        for source in ("champion", "previous"):
            if state[source] is None:
                continue
            try:
                return self.load(state[source]), source
            except (OSError, ValueError, KeyError):
                continue
        return dict(fallback), "fallback"


def psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    """Population stability index over the reference quantile bins (0 means same shape)."""
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)[1:-1]))
    size = len(edges) + 1
    p = np.bincount(np.searchsorted(edges, reference), minlength=size) / len(reference)
    q = np.bincount(np.searchsorted(edges, current), minlength=size) / len(current)
    p, q = np.maximum(p, 1e-4), np.maximum(q, 1e-4)
    return float(((q - p) * np.log(q / p)).sum())


def monitor(
    model: Mapping[str, Any],
    reference: Rows,
    window: Rows,
    labels: Labels | None = None,
    baseline: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Input, prediction and, where outcomes are known, quality drift of a window of new runs."""
    before, after = matrix(reference), matrix(window)
    inputs = {f"{g}.{n}": psi(before[:, i], after[:, i]) for i, (g, n) in enumerate(FEATURES)}
    old, new = score(model, reference), score(model, window)
    report: dict[str, Any] = {
        "model": model["version"],
        "runs": len(window),
        "input_psi": inputs,
        "prediction_psi": psi(old, new),
        "alert_rate": float((new > model["threshold"]).mean()),
        "quality": None,
    }
    reasons = [f"input drift: {k}" for k, v in sorted(inputs.items()) if v > PSI_LIMIT]
    if report["prediction_psi"] > PSI_LIMIT:
        reasons.append("prediction drift")
    if labels is not None:
        report["quality"] = evaluate(model, window, labels)
        report["ms_per_run"] = report["quality"]["ms_per_run"]
        if baseline and baseline["recall"] - report["quality"]["recall"] > RECALL_DROP:
            reasons.append("quality: recall fell")
        if report["quality"]["false_alert_rate"] > 2 * BUDGET:
            reasons.append("quality: false alerts above twice the budget")
    report["retrain_reasons"] = reasons
    return report


def adapt(
    registry: Registry, recent: Rows, labels: Labels, report: Mapping[str, Any]
) -> dict[str, Any]:
    """Retrain on recent labelled runs when the monitor asks; promote only through the gate."""
    if not report["retrain_reasons"]:
        return {"action": "none", "reason": "no trigger"}
    champion = registry.load(registry.state()["champion"])
    fit = [r for i, r in enumerate(recent) if i % 3]
    check = [r for i, r in enumerate(recent) if not i % 3]
    challenger = train("logistic", fit, fit, labels)
    decision = gate(evaluate(champion, check, labels), evaluate(challenger, check, labels))
    if not decision["passed"]:
        return {"action": "kept", "reason": "gate failed", "gate": decision}
    registry.add(challenger)
    registry.promote(challenger["version"], decision)
    return {"action": "promoted", "version": challenger["version"], "gate": decision}


def verify_deployment(registry: Registry, fresh: Rows, labels: Labels) -> dict[str, Any]:
    """Fail-safe after a promotion: go back when the previous champion does better on fresh runs."""
    state = registry.state()
    current = evaluate(registry.load(state["champion"]), fresh, labels)
    former = evaluate(registry.load(state["previous"]), fresh, labels)
    worse = former["recall"] - current["recall"] > RECALL_DROP or (
        current["false_alert_rate"] > max(2 * BUDGET, former["false_alert_rate"])
    )
    if worse:
        registry.rollback("the previous champion does better on fresh runs")
    return {"current": current, "previous": former, "rolled_back": worse}


def drifted(rows: Rows, kind: str) -> list[dict[str, Any]]:
    """Seeded changes of replayed runs: a slower platform, or failures that leave no error span."""
    out = copy.deepcopy(list(rows))
    for row in out:
        if kind == "slower_platform":
            row["metrics"]["duration_s"] *= 3.0
            row["traces"]["span_duration_s"] *= 3.0
        elif kind == "silent_failures":
            row["traces"]["span_error"] = 0.0
            row["logs_structured"]["error_events"] = 0.0
        else:
            raise ValueError(f"unknown drift: {kind}")
    return out


def corpus(root: Path, seed: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Feature rows and labels of one generated corpus."""
    directory = root / f"corpus-{seed}"
    if not directory.is_dir():
        oc.generate(seed, directory, scale=4)
    labels = {e["episode_id"]: e for e in oc.evaluation_labels(directory)["episodes"]}
    return of.extract_multimodal_features(directory), labels


def lifecycle(out: Path, seed: int = 2026) -> dict[str, Any]:
    """Train, validate, promote, monitor, adapt and roll back, on generated corpora."""
    rows, labels = corpus(out, seed)
    part = {s: [r for r in rows if r["split"] == s] for s in ("train", "val", "test")}
    registry = Registry(out / "registry")
    rules = train("rules", part["train"], part["val"], labels)
    logistic = train("logistic", part["train"], part["val"], labels)
    registry.add(rules)
    registry.add(logistic)
    if registry.state()["champion"] is None:
        registry.promote(rules["version"], {"reason": "first champion: the written rules"})
    champion = registry.load(registry.state()["champion"])
    decision = gate(
        evaluate(champion, part["val"], labels), evaluate(logistic, part["val"], labels)
    )
    if decision["passed"]:
        registry.promote(logistic["version"], decision)
    champion = registry.load(registry.state()["champion"])
    baseline = evaluate(champion, part["val"], labels)
    report: dict[str, Any] = {
        "evidence_class": "synthetic operational scenario",
        "seed": seed,
        "rules": rules["version"],
        "logistic": logistic["version"],
        "first_gate": decision,
        "test": {
            "rules": evaluate(rules, part["test"], labels),
            "logistic": evaluate(logistic, part["test"], labels),
        },
        "windows": {},
    }
    later, later_labels = corpus(out, seed + 1)
    for name in ("no_change", "slower_platform", "silent_failures"):
        window = later if name == "no_change" else drifted(later, name)
        seen = monitor(champion, part["train"], window, later_labels, baseline)
        trial = Registry(out / f"registry-{name}")
        trial.add(champion)
        if trial.state()["champion"] is None:
            trial.promote(champion["version"], {"reason": "copy of the deployed champion"})
        action = adapt(trial, window, later_labels, seen)
        entry = {"monitor": seen, "adaptation": action}
        if action["action"] == "promoted":
            # the change is withdrawn again: the adapted model must not be worse on unchanged runs
            entry["after_withdrawal"] = verify_deployment(trial, later, later_labels)
            if not entry["after_withdrawal"]["rolled_back"]:
                trial.rollback("rollback drill")
            (trial.root / "versions" / f"{trial.state()['champion']}.json").write_text("{}")
            restored, source = trial.serving(rules)
            entry["damaged_champion"] = {"served": restored["version"], "source": source}
        report["windows"][name] = entry
    report["serving"] = registry.serving(rules)[0]["version"]
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--log", type=Path, help="append one monitoring record per window here")
    args = parser.parse_args(argv)
    report = lifecycle(args.out, args.seed)
    (args.out / "lifecycle.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    if args.log:
        with args.log.open("a") as handle:
            for name, window in report["windows"].items():
                seen = window["monitor"]
                line = {
                    "event": "model.monitored",
                    "level": "warning" if seen["retrain_reasons"] else "info",
                    "window": name,
                    "model_version": seen["model"],
                    "prediction_psi": round(seen["prediction_psi"], 3),
                    "recall": round(seen["quality"]["recall"], 3),
                    "false_alert_rate": round(seen["quality"]["false_alert_rate"], 3),
                    "triggers": "; ".join(seen["retrain_reasons"]) or "none",
                    "action": window["adaptation"]["action"],
                }
                handle.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({k: report[k] for k in ("serving", "test")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
