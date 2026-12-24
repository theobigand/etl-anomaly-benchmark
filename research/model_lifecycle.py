"""The deployed incident detector and its lifecycle (#355, #359).

A model is a small JSON document (no pickle) whose version is the digest of its content. It
qualifies only by meeting the operational requirement on every validation condition, and replaces
the champion only through ``gate``, confirmed on a later shadow window. Monitoring can ask for a
retraining when inputs or alerts drift; without outcomes it asks for a person instead. A champion
file that is missing or altered falls back to the previous version, then to the written rules. The
criteria were recorded before the evaluation (``docs/roadmap/AIOPS_PROTOCOL.md``).

Simulated operation only; no benchmark view is read and no benchmark detector is fitted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import incident_detect as idt
import incident_world as iw
import numpy as np
import sklearn

MIN_RECALL = 0.80
UPPER_BUDGET = 1.5 * idt.BUDGET
MAX_MS_PER_RUN = 5.0
MIN_INCIDENTS = 30
MIN_HEALTHY_RUNS = 2000
MARGIN_RECALL = 0.05  # non-inferiority
MARGIN_FALSE = 1.0  # false alerts per 1,000 healthy runs
ROLLBACK_RECALL = 0.02
PSI_LIMIT = 0.25
#: of the scoring code; raise it when a change alters what a stored model would answer
SCHEMA = 2
CANDIDATES = ("cusum", "ewma_z", "robust_z", "rolling_z", "logistic")
STEADY = ("normal", "sudden", "gradual", "recurring")

#: relative difference of a parameter that two trainings on different machines may show: closed
#: forms only round differently; the logistic solver stops at its own tolerance
TOLERANCE = {"logistic": 1e-5}
CLOSED_FORM_TOLERANCE = 1e-12
#: identity of the artifact and of its training bytes, compared apart from the parameters
IDENTITY = ("version", "training_digest")

Periods = Sequence[iw.Period]


def environment() -> dict[str, str]:
    """What a training run depends on besides its code and seeds."""
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scikit-learn": sklearn.__version__,
    }


def _leaves(value: Any, path: str = "") -> dict[str, Any]:
    if isinstance(value, Mapping):
        return {k: v for n, x in value.items() for k, v in _leaves(x, f"{path}.{n}").items()}
    if isinstance(value, list):
        return {k: v for i, x in enumerate(value) for k, v in _leaves(x, f"{path}[{i}]").items()}
    return {path: value}


def equivalence(a: Mapping[str, Any], b: Mapping[str, Any], probe: Periods) -> dict[str, Any]:
    """Four separate questions about two models: same artifact, same training bytes, numerically
    equal parameters within the tolerance of their kind, and the same decisions on ``probe``.

    Exact identity stays the integrity check; equivalence never renames or rewrites a model.
    """
    first, second = (_leaves({k: v for k, v in m.items() if k not in IDENTITY}) for m in (a, b))
    worst, same_shape = 0.0, set(first) == set(second)
    for name in set(first) & set(second):
        x, y = first[name], second[name]
        if isinstance(x, float) and isinstance(y, float):
            worst = max(worst, abs(x - y) / max(abs(x), 1e-9))
        else:
            same_shape &= x == y
    differing = sum(
        int(((idt.score(a, p.observed) > a["threshold"]) != (idt.score(b, p.observed) > b["threshold"])).sum())
        for p in probe
    )  # fmt: skip
    return {
        "identical_artifact": a["version"] == b["version"],
        "identical_training_bytes": a.get("training_digest") == b.get("training_digest"),
        "max_relative_parameter_difference": worst,
        "numerically_equivalent": bool(
            same_shape and worst <= TOLERANCE.get(a["kind"], CLOSED_FORM_TOLERANCE)
        ),
        "differing_decisions": differing,
        "decisions": sum(len(p.observed) for p in probe),
    }



def version_of(model: Mapping[str, Any]) -> str:
    body = {k: v for k, v in model.items() if k != "version"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def train(kind: str, fit: Periods, calibrate: Periods) -> dict[str, Any]:
    model = idt.fit(kind, fit, calibrate) | {"schema": SCHEMA}
    model["training_digest"] = hashlib.sha256(
        b"".join(p.observed.tobytes() for p in fit)
    ).hexdigest()
    model["version"] = version_of(model)
    return model


def assess(model: Mapping[str, Any], periods: Periods) -> dict[str, Any]:
    """One condition: the summary of a model and its per-period outcomes."""
    outcomes, ms = idt.evaluate(lambda o: idt.score(model, o), model["threshold"], periods)
    return {
        "version": model["version"],
        "ms_per_run": ms,
        "outcomes": outcomes,
        **idt.summary(outcomes),
    }


def shown(assessment: Mapping[str, Any]) -> dict[str, Any]:
    """An assessment without the per-period records, for reports and the registry history."""
    return {k: v for k, v in assessment.items() if k != "outcomes"}


def within_budget(assessment: Mapping[str, Any]) -> bool:
    return (
        assessment["false_per_1000_healthy_runs"] <= idt.BUDGET
        and assessment["false_positive_rate"] <= idt.MAX_FLAGGED
    )


def requirement(assessment: Mapping[str, Any]) -> dict[str, bool]:
    return {
        "enough_incidents": assessment["incidents"] >= MIN_INCIDENTS,
        "enough_healthy_runs": assessment["healthy_runs"] >= MIN_HEALTHY_RUNS,
        "false_alerts_within_budget": assessment["false_per_1000_healthy_runs"] <= idt.BUDGET,
        "false_alerts_upper_bound": assessment["false_per_1000_upper95"] <= UPPER_BUDGET,
        "healthy_runs_flagged": assessment["false_positive_rate"] <= idt.MAX_FLAGGED,
        "recall": assessment["recall"] >= MIN_RECALL,
        "latency": assessment["ms_per_run"] <= MAX_MS_PER_RUN,
    }


def qualification(model: Mapping[str, Any], conditions: Mapping[str, Periods]) -> dict[str, Any]:
    found = {name: assess(model, periods) for name, periods in conditions.items()}
    failed = {name: [k for k, ok in requirement(a).items() if not ok] for name, a in found.items()}
    return {
        "version": model["version"],
        "qualified": not any(failed.values()),
        "failed": {k: v for k, v in failed.items() if v},
        "conditions": found,
    }


def compare(champion: Mapping[str, Any], challenger: Mapping[str, Any]) -> dict[str, bool]:
    """Paired on the same periods of one condition."""
    diff = idt.paired(champion["outcomes"], challenger["outcomes"])
    false = challenger["false_per_1000_healthy_runs"] - champion["false_per_1000_healthy_runs"]
    return {
        "recall_not_worse": diff["recall"][0] > -MARGIN_RECALL,
        "false_alerts_not_worse": false <= MARGIN_FALSE,
        "better": diff["recall"][0] > 0 or diff["false_per_1000"][1] < 0,
    }


def gate(
    champion: Mapping[str, Any],
    challenger: Mapping[str, Any],
    conditions: Mapping[str, Periods],
    shadow: Mapping[str, Periods],
) -> dict[str, Any]:
    """Every promotion criterion, on validation conditions and then on unseen shadow ones."""
    new = qualification(challenger, conditions)
    compared = [compare(assess(champion, p), new["conditions"][n]) for n, p in conditions.items()]
    checks = {
        "qualifies": new["qualified"],
        "not_worse_anywhere": all(
            c["recall_not_worse"] and c["false_alerts_not_worse"] for c in compared
        ),
        "better_somewhere": any(c["better"] for c in compared),
    }
    if all(checks.values()):
        checks["confirmed_in_shadow"] = qualification(challenger, shadow)["qualified"]
    return {
        "passed": all(checks.values()) and "confirmed_in_shadow" in checks,
        "checks": checks,
        "failed_requirements": new["failed"],
        "champion": {"version": champion["version"]},
        "challenger": {
            "version": challenger["version"],
            "conditions": {
                name: {
                    k: a[k]
                    for k in ("recall", "false_per_1000_healthy_runs", "false_per_1000_upper95")
                }
                for name, a in new["conditions"].items()
            },
        },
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
        if model.get("schema") != SCHEMA:
            raise ValueError(f"model {version} was written for other scoring code")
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


def _column(periods: Periods, i: int) -> np.ndarray:
    values = np.concatenate([p.observed[:, i] for p in periods])
    return values[~np.isnan(values)]


def monitor(
    model: Mapping[str, Any], reference: Periods, window: Periods, labelled: int = 0
) -> dict[str, Any]:
    """Input and alert drift of a window; quality only from the ``labelled`` first periods."""
    inputs = {
        name: psi(_column(reference, i), _column(window, i)) for i, name in enumerate(iw.NAMES)
    }

    def alert_rate(periods: Periods) -> float:
        flags = [idt.score(model, p.observed) > model["threshold"] for p in periods]
        return float(np.concatenate(flags).mean())

    before, after = alert_rate(reference), alert_rate(window)
    reasons = [f"input drift: {k}" for k, v in sorted(inputs.items()) if v > PSI_LIMIT]
    if after > 1.5 * before:
        reasons.append("alert rate rose by half")
    quality = None
    if labelled:
        quality = assess(model, window[:labelled])
        if not within_budget(quality):
            reasons.append("quality: false alerts above the budget")
        if quality["incidents"] >= MIN_INCIDENTS and quality["recall"] < MIN_RECALL:
            reasons.append("quality: recall below the requirement")
    return {
        "model": model["version"],
        "periods": len(window),
        "labelled_periods": labelled,
        "largest_input_psi": max(inputs.values()),
        "alert_rate_before": before,
        "alert_rate_after": after,
        "quality": None if quality is None else shown(quality),
        "retrain_reasons": reasons,
    }


def adapt(
    registry: Registry,
    report: Mapping[str, Any],
    recent: Periods,
    conditions: Mapping[str, Periods],
    shadow: Mapping[str, Periods],
) -> dict[str, Any]:
    """Retrain on recent labelled periods when asked; promote only through the gate."""
    if not report["retrain_reasons"]:
        return {"action": "none", "reason": "no trigger"}
    if report["quality"] is None:
        return {"action": "investigate", "reason": "inputs drifted and no outcome is known"}
    champion = registry.load(registry.state()["champion"])
    half = len(recent) // 2
    refused = []
    for kind in ("logistic", "cusum", "ewma_z"):
        challenger = train(kind, recent[:half], recent[half:])
        decision = gate(champion, challenger, conditions, shadow)
        if decision["passed"]:
            registry.add(challenger)
            registry.promote(challenger["version"], decision)
            return {"action": "promoted", "kind": kind, "gate": decision}
        refused.append({"kind": kind, "checks": decision["checks"]})
    return {"action": "kept", "reason": "no challenger passed the gate", "refused": refused}


def verify_deployment(registry: Registry, fresh: Periods) -> dict[str, Any]:
    """Go back when the previous champion is measurably better on fresh labelled periods."""
    state = registry.state()
    current = assess(registry.load(state["champion"]), fresh)
    former = assess(registry.load(state["previous"]), fresh)
    gain = idt.paired(current["outcomes"], former["outcomes"])
    reasons = []
    if not within_budget(current) and within_budget(former):
        reasons.append("only the previous version keeps the false-alert budget")
    if former["recall"] - current["recall"] > ROLLBACK_RECALL and gain["recall"][0] > 0:
        reasons.append("the previous version has a measurably higher recall")
    if reasons:
        registry.rollback("; ".join(reasons))
    return {
        "current": shown(current),
        "previous": shown(former),
        "recall_gain_of_previous": gain["recall"],
        "rolled_back": bool(reasons),
        "reasons": reasons,
    }


def drills(root: Path, fallback: Mapping[str, Any], other: Mapping[str, Any]) -> dict[str, Any]:
    """On a scratch registry: a deployment that fails while writing, then a damaged champion."""
    registry = Registry(root)
    registry.add(fallback)
    registry.add(other)
    if registry.state()["champion"] is None:
        registry.promote(fallback["version"], {"reason": "drill"})
    before = registry.state()["champion"]
    decision = {
        "passed": True,
        "champion": {"version": before},
        "challenger": {"version": other["version"]},
    }

    def broken(path: Path, document: Mapping[str, Any]) -> None:
        raise OSError("no space left on device")

    write, registry._write = registry._write, broken
    try:
        registry.promote(other["version"], decision)
        raised = False
    except OSError:
        raised = True
    finally:
        registry._write = write
    unchanged = registry.state()["champion"] == before
    registry.promote(other["version"], decision)
    (root / "versions" / f"{other['version']}.json").write_text("{}")
    served, source = registry.serving(fallback)
    return {
        "failed_deployment_raised": raised,
        "champion_unchanged_by_it": unchanged,
        "damaged_champion_served": {"version": served["version"], "source": source},
    }


def pools(seed: int, periods: int, condition: str = "normal") -> list[iw.Period]:
    return iw.generate("development", seed, periods, condition)


def lifecycle(out: Path, seed: int = 2026, periods: int = 100) -> dict[str, Any]:
    """Qualify, promote, monitor, adapt, verify and drill, on simulated conditions."""
    base = seed * 100
    for scratch in ("drill", *iw.CONDITIONS):  # rehearsals start clean; only "registry" persists
        shutil.rmtree(out / f"registry-{scratch}", ignore_errors=True)
    fit, calibrate = pools(base + 1, 2 * periods), pools(base + 2, 2 * periods)
    validation = {c: pools(base + 3 + i, periods, c) for i, c in enumerate(STEADY)}
    shadow = {c: pools(base + 11 + i, periods, c) for i, c in enumerate(STEADY)}
    registry = Registry(out / "registry")
    rules = train("rules", fit, calibrate)
    registry.add(rules)
    if registry.state()["champion"] is None:
        registry.promote(rules["version"], {"reason": "first champion: the written rules"})
    candidates, promotions, trained = {}, [], {}
    for kind in ("rules", *CANDIDATES):
        model = rules if kind == "rules" else train(kind, fit, calibrate)
        trained[kind] = model
        found = qualification(model, validation)
        candidates[kind] = {
            "version": model["version"],
            "qualified": found["qualified"],
            "failed": found["failed"],
            "conditions": {k: shown(v) for k, v in found["conditions"].items()},
        }
        if kind == "rules" or not found["qualified"]:
            continue
        champion = registry.load(registry.state()["champion"])
        decision = gate(champion, model, validation, shadow)
        promotions.append({"kind": kind, "checks": decision["checks"]})
        if decision["passed"]:
            registry.add(model)
            registry.promote(model["version"], decision)
    champion = registry.load(registry.state()["champion"])
    windows = {}
    for i, name in enumerate(iw.CONDITIONS):
        window = pools(base + 21 + i, periods, name)
        trial = Registry(out / f"registry-{name}")
        if trial.state()["champion"] is None:
            trial.add(champion)
            trial.promote(champion["version"], {"reason": "copy of the deployed champion"})
        seen = monitor(champion, fit, window, labelled=periods)
        entry: dict[str, Any] = {
            "without_outcomes": adapt(trial, monitor(champion, fit, window), window, {}, {}),
            "delayed_outcomes": monitor(champion, fit, window, labelled=periods // 5),
            "monitor": seen,
            "adaptation": adapt(
                trial,
                seen,
                window,
                {name: pools(base + 31 + i, periods, name), "normal": validation["normal"]},
                {name: pools(base + 41 + i, periods, name), "normal": shadow["normal"]},
            ),
        }
        if entry["adaptation"]["action"] == "promoted":
            # the change reverses: the adapted model is checked on the original distribution
            entry["after_reversal"] = verify_deployment(trial, pools(base + 51 + i, periods))
        windows[name] = entry
    served, source = registry.serving(rules)
    qualified = qualification(served, validation)["qualified"]
    other = trained["logistic"] if served["kind"] != "logistic" else rules
    return {
        "evidence_class": "simulated operational scenario",
        "seed": seed,
        "environment": environment(),
        "periods_per_condition": periods,
        "candidates": candidates,
        "promotions": promotions,
        "windows": windows,
        "drills": drills(out / "registry-drill", rules, other),
        "serving": {
            "version": served["version"],
            "kind": served["kind"],
            "source": source,
            "qualified": qualified,
            "mode": "qualified" if qualified else "advisory: a person confirms each alert",
        },
    }


def records(report: Mapping[str, Any]) -> list[dict[str, Any]]:
    """One monitoring log line per replayed window, for the console."""
    lines = []
    for name, window in report["windows"].items():
        seen = window["monitor"]
        lines.append(
            {
                "event": "model.monitored",
                "level": "warning" if seen["retrain_reasons"] else "info",
                "window": name,
                "model_version": seen["model"],
                "largest_input_psi": round(seen["largest_input_psi"], 3),
                "recall": round(seen["quality"]["recall"], 3),
                "false_per_1000": round(seen["quality"]["false_per_1000_healthy_runs"], 2),
                "triggers": "; ".join(seen["retrain_reasons"]) or "none",
                "action": window["adaptation"]["action"],
            }
        )
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--periods", type=int, default=100, help="periods per condition")
    parser.add_argument("--log", type=Path, help="append one monitoring record per window here")
    parser.add_argument(
        "--compare", type=Path, nargs=2, metavar="MODEL", help="are two stored models equivalent?"
    )
    args = parser.parse_args(argv)
    if args.compare:
        a, b = (json.loads(path.read_text()) for path in args.compare)
        result = equivalence(a, b, pools(args.seed * 100 + 99, args.periods))
        print(json.dumps(result, indent=1, sort_keys=True))
        return 0 if result["numerically_equivalent"] and not result["differing_decisions"] else 1
    if args.out is None:
        parser.error("--out is required")
    args.out.mkdir(parents=True, exist_ok=True)
    report = lifecycle(args.out, args.seed, args.periods)
    (args.out / "lifecycle.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    if args.log:
        with args.log.open("a") as handle:
            for line in records(report):
                handle.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({"serving": report["serving"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
