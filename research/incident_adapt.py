"""Detectors meant to survive a workload change, compared once under a recorded plan (#491).

Candidates, search space, selection and stopping rule were written before this ran, in
``docs/roadmap/AIOPS_RELIABILITY_PLAN.md``. Every score at a run uses that run and earlier ones
only. Simulated development
families only; no benchmark view is read and no result is a scientific claim.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
import warnings
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import incident_detect as idt
import incident_world as iw
import model_lifecycle as ml
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

Scorer = Callable[[np.ndarray], np.ndarray]
Periods = Sequence[iw.Period]
BASELINES = ("rules", "logistic", "trees")
GUARD = 5  # runs between a rolling baseline and the run it judges
SEEN = 10  # past values a rolling baseline needs before it replaces the fitting reference
QUIET_Z = 4.0
RATE, LATENCY, WAREHOUSE = (
    iw.INDEX[n] for n in ("source.rate", "processor.latency_ms", "warehouse.latency_ms")
)
PROCESSED = iw.INDEX["processor.rate"]


def late_start(periods: Periods) -> list[iw.Period]:
    """Cut the healthy lead of each faulty period: its first incident starts two runs in."""
    out = []
    for p in periods:
        cut = max(0, min((i["start"] for i in p.incidents), default=0) - 2)
        moved = [i | {"start": i["start"] - cut, "end": i["end"] - cut} for i in p.incidents]
        out.append(iw.Period(p.pid, p.family, p.observed[cut:], moved))
    return out


def rolled(z: np.ndarray, window: int) -> np.ndarray:
    """z minus the median of its own past ``window`` runs; the fitting reference until enough."""
    lead = np.full((window + GUARD, z.shape[1]), np.nan)
    past = sliding_window_view(np.vstack([lead, z]), window, axis=0)[: len(z)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        base = np.nanmedian(past, axis=2)
    enough = (~np.isnan(past)).sum(axis=2) >= SEEN
    return z - np.where(enough, base, 0.0)


def adapted(z: np.ndarray, warm: int, half_life: int) -> np.ndarray:
    """Silent for ``warm`` runs, then a forgetting baseline that only quiet values move."""
    out = np.zeros_like(z)
    if len(z) <= warm:
        return out
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        base = np.nan_to_num(np.nanmedian(z[:warm], axis=0))
    step = 1.0 - 0.5 ** (1.0 / half_life)
    for t in range(warm, len(z)):
        d = z[t] - base
        out[t] = d
        base = np.where(np.abs(d) < QUIET_Z, base + step * np.nan_to_num(d), base)
    return out


def residual(observed: np.ndarray, usual_rate: float) -> np.ndarray:
    """Remove what a workload change moves together: processor against warehouse latency,
    processed against delivered events, and only a fall of the delivered rate."""
    out = observed.copy()
    out[:, LATENCY] = np.log(np.maximum(observed[:, LATENCY], 1.0)) - np.log(
        np.maximum(observed[:, WAREHOUSE], 1.0)
    )
    out[:, WAREHOUSE] = np.nan
    out[:, PROCESSED] = np.log1p(observed[:, PROCESSED]) - np.log1p(observed[:, RATE])
    out[:, RATE] = np.minimum(observed[:, RATE], usual_rate)
    return out


def load_ratio(observed: np.ndarray, usual_rate: float) -> np.ndarray:
    """Recent delivered rate over the usual one, never below one."""
    rate, out = usual_rate, np.ones(len(observed))
    for t, value in enumerate(observed[:, RATE]):
        if not np.isnan(value):
            rate = 0.9 * rate + 0.1 * value
        out[t] = max(1.0, rate / usual_rate)
    return out


def quiet_level(scores: np.ndarray, window: int, usual: float, limit: float) -> np.ndarray:
    """The score divided by how high quiet scores have recently been, never amplified."""
    out = scores.copy()
    for t in range(SEEN, len(scores)):
        past = scores[max(0, t - window - GUARD) : max(0, t - GUARD)]
        past = past[past <= limit]
        if len(past) >= SEEN:
            out[t] = scores[t] / max(1.0, float(np.quantile(past, 0.9)) / usual)
    return out


def _peak(z: np.ndarray, smoothing: float) -> np.ndarray:
    return np.abs(idt.ewma(np.nan_to_num(z), smoothing)).max(axis=1)


def _stack(z: np.ndarray) -> np.ndarray:
    return np.hstack([np.nan_to_num(z), idt.ewma(z), np.isnan(z).astype(float)])


def _classifier(clf: Any, train: Periods, features: Callable[[np.ndarray], np.ndarray]) -> Scorer:
    x = np.concatenate([features(p.observed) for p in train])
    clf.fit(x, np.concatenate([idt.labels(p) for p in train]))
    return lambda o: clf.predict_proba(features(o))[:, 1]


def candidates(train: Periods) -> dict[str, tuple[str, Scorer]]:
    """Every configuration of the plan, fitted on ``train`` only: name to (family, scorer)."""
    ref = idt.reference(train)
    healthy = [p for p in train if not p.incidents]
    usual = float(np.nanmedian(np.concatenate([p.observed[:, RATE] for p in healthy])))
    res_train = [dataclasses.replace(p, observed=residual(p.observed, usual)) for p in train]
    res_ref = idt.reference(res_train)

    def z(o: np.ndarray) -> np.ndarray:
        return idt.zscores(o, ref)

    def rz(o: np.ndarray) -> np.ndarray:
        return idt.zscores(residual(o, usual), res_ref)

    def logistic() -> Any:
        return LogisticRegression(max_iter=300, C=0.1)

    def trees() -> Any:
        return HistGradientBoostingClassifier(max_iter=80, max_depth=3, random_state=0)

    def rules(o: np.ndarray) -> np.ndarray:
        return idt.score({"kind": "rules"}, o)

    out: dict[str, tuple[str, Scorer]] = {
        "rules": ("rules", rules),
        "logistic": ("logistic", _classifier(logistic(), train, lambda o: _stack(z(o)))),
        "trees": ("trees", _classifier(trees(), train, lambda o: _stack(z(o)))),
    }
    for a in (0.1, 0.3, 0.6):
        out[f"ewma a={a}"] = ("ewma", lambda o, a=a: _peak(z(o), a))
    for w in (30, 60, 120):
        for a in (1.0, 0.5):
            out[f"rolling w={w} a={a}"] = ("rolling", lambda o, w=w, a=a: _peak(rolled(z(o), w), a))
    for warm in (20, 40):
        for half in (30, 90):
            out[f"adaptive warm={warm} half={half}"] = (
                "adaptive",
                lambda o, w=warm, h=half: _peak(adapted(z(o), w, h), 0.5),
            )
    for k in (1, 2):
        out[f"load rules k={k}"] = (
            "load",
            lambda o, k=k: rules(o) / load_ratio(o, usual) ** k,
        )
        out[f"load ewma k={k}"] = (
            "load",
            lambda o, k=k: _peak(z(o), 0.3) / load_ratio(o, usual) ** k,
        )
    for a in (1.0, 0.5):
        out[f"residual a={a}"] = ("residual", lambda o, a=a: _peak(rz(o), a))
    for name, base in (
        ("ewma", lambda o: _peak(z(o), 0.3)),
        ("residual", lambda o: _peak(rz(o), 0.5)),
    ):
        calm = np.concatenate([base(p.observed) for p in healthy])
        level, limit = float(np.quantile(calm, 0.9)), float(np.quantile(calm, 0.99))
        for w in (60, 120):
            out[f"drift {name} w={w}"] = (
                "drift",
                lambda o, b=base, w=w, u=level, m=limit: quiet_level(b(o), w, u, m),
            )
    for w in (60, 120):
        scorer = _classifier(logistic(), train, lambda o, w=w: _stack(rolled(z(o), w)))
        out[f"logistic rolling w={w}"] = ("logistic rolling", scorer)
    out["logistic residual"] = (
        "logistic residual",
        _classifier(logistic(), train, lambda o: _stack(rz(o))),
    )
    out["trees residual"] = ("trees residual", _classifier(trees(), train, lambda o: _stack(rz(o))))
    return out


def scored(scorer: Scorer, periods: Periods) -> tuple[list[np.ndarray], float]:
    started = time.perf_counter()
    scores = [scorer(p.observed) for p in periods]
    runs = sum(len(s) for s in scores)
    return scores, 1000.0 * (time.perf_counter() - started) / max(1, runs)


def measured(
    scores: Sequence[np.ndarray], threshold: float, periods: Periods, ms: float
) -> dict[str, Any]:
    """The summary of one condition and the requirements it fails."""
    found = [idt.outcome(p, s > threshold) for p, s in zip(periods, scores, strict=True)]
    summary = idt.summary(found) | {"ms_per_run": ms}
    return summary | {"failed": [k for k, ok in ml.requirement(summary).items() if not ok]}


def brief(by_view: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Worst case of one configuration over every condition and view."""
    every = list(by_view.values())
    return {
        "eligible": not any(v["failed"] for v in every),
        "within_alert_limits": all(
            v["false_per_1000_healthy_runs"] <= idt.BUDGET
            and v["false_positive_rate"] <= idt.MAX_FLAGGED
            for v in every
        ),
        "failed_requirements": sum(len(v["failed"]) for v in every),
        "min_recall": min(v["recall"] for v in every),
        "max_false_per_1000": max(v["false_per_1000_healthy_runs"] for v in every),
        "max_flagged": max(v["false_positive_rate"] for v in every),
    }


def select(table: Mapping[str, Mapping[str, Any]]) -> str:
    """The plan's order: eligible, else within both limits, else fewest failed requirements."""

    def key(name: str) -> tuple:
        row = table[name]
        level = 2 if row["eligible"] else 1 if row["within_alert_limits"] else 0
        failed = 0 if level else row["failed_requirements"]
        return (-level, failed, -row["min_recall"], row["max_false_per_1000"], name)

    return min(table, key=key)


def study(seed: int = 7001, scale: float = 1.0) -> dict[str, Any]:
    base = seed * 1000
    count = lambda n: max(10, round(n * scale))  # noqa: E731
    train = iw.generate("development", base + 1, count(200))
    calibration = {
        "normal": iw.generate("development", base + 2, count(200)),
        "all": [
            p
            for i, c in enumerate(iw.CONDITIONS)
            for p in iw.generate("development", base + 3 + i, count(40), c)
        ],
    }

    def views(first: int, pool: str, size: int) -> dict[str, list[iw.Period]]:
        out = {}
        for i, condition in enumerate(iw.CONDITIONS):
            periods = iw.generate(pool, base + first + i, count(size), condition)
            out[f"{condition}/full"], out[f"{condition}/late"] = periods, late_start(periods)
        return out

    selection = views(11, "development", 100)
    methods = candidates(train)
    thresholds, table = {}, {}
    for name, (family, scorer) in methods.items():
        on_calibration = {m: scored(scorer, p)[0] for m, p in calibration.items()}
        on_selection = {v: scored(scorer, p) for v, p in selection.items()}
        for mode, periods in calibration.items():
            key = f"{name} | {mode}"
            thresholds[key] = idt.calibrate(on_calibration[mode], periods)
            found = {
                v: measured(on_selection[v][0], thresholds[key], p, on_selection[v][1])
                for v, p in selection.items()
            }
            table[key] = {"family": family, "method": name, "calibration": mode, **brief(found)}
    chosen = select(table)
    wanted = {chosen} | {f"{b} | normal" for b in BASELINES}
    for family in {r["family"] for r in table.values()}:
        wanted.add(select({k: r for k, r in table.items() if r["family"] == family}))
    evaluation = views(21, "development", 300)
    transfer = views(31, "transfer", 200)
    results = {}
    for key in sorted(wanted):
        scorer = methods[table[key]["method"]][1]
        entry: dict[str, Any] = {}
        for label, pools in (("evaluation", evaluation), ("transfer", transfer)):
            entry[label] = {}
            for view, periods in pools.items():
                scores, ms = scored(scorer, periods)
                entry[label][view] = measured(scores, thresholds[key], periods, ms)
        entry["worst"] = brief(entry["evaluation"])
        results[key] = entry
    return {
        "evidence_class": "simulated operational scenario",
        "plan": "docs/roadmap/AIOPS_RELIABILITY_PLAN.md",
        "seed": seed,
        "scale": scale,
        "configurations": len(table),
        "eligible_on_selection": sorted(k for k, r in table.items() if r["eligible"]),
        "selected": chosen,
        "qualified": table[chosen]["eligible"] and results[chosen]["worst"]["eligible"],
        "selection": table,
        "thresholds": thresholds,
        "results": results,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0, help="share of the planned periods")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    report = study(scale=args.scale)
    (args.out / "adaptation.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: report[k] for k in ("selected", "qualified", "eligible_on_selection")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
