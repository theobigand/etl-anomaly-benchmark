"""Detection, fusion, alert budgets and correlation over simulated periods (#356, #359, #360).

Every method scores each run from what has been observed up to that run. Thresholds are set on
healthy validation runs to half the tested budget (``docs/roadmap/AIOPS_PROTOCOL.md``). A model that
can be deployed is a JSON document: rules, a z-score variant or a logistic regression.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

import incident_world as iw
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

BUDGET = 5.0  # false alerts per 1,000 healthy runs
SECONDARY_BUDGET = 20.0
MAX_FLAGGED = 0.05  # share of healthy runs under an alert; a raised alert must clear
GAP = 2  # flagged runs closer than this belong to one alert
RESAMPLES = 2000
LOGGED = tuple(iw.INDEX[n] for n in ("broker.backlog", "marts.freshness_s"))
KINDS = ("metrics", "traces", "logs", "quality", "infrastructure", "jobs")
#: handwritten limits: (signal, limit, +1 when high is bad and -1 when low is bad)
RULES = (
    ("source.rate", 45.0, -1),
    ("source.latency_ms", 60.0, 1),
    ("source.errors", 3.0, 1),
    ("broker.backlog", 500.0, 1),
    ("broker.errors", 3.0, 1),
    ("processor.latency_ms", 130.0, 1),
    ("processor.errors", 3.0, 1),
    ("processor.restarts", 0.5, 1),
    ("warehouse.latency_ms", 100.0, 1),
    ("warehouse.errors", 3.0, 1),
    ("warehouse.lock_wait_ms", 100.0, 1),
    ("marts.freshness_s", 120.0, 1),
    ("marts.bad_fraction", 0.05, 1),
    ("marts.duplicate_fraction", 0.04, 1),
    ("host.cpu_pct", 80.0, 1),
    ("host.mem_pct", 75.0, 1),
)


def transform(values: np.ndarray) -> np.ndarray:
    out = values.copy()
    out[:, LOGGED] = np.log1p(out[:, LOGGED])
    return out


def reference(periods: Sequence[iw.Period]) -> dict[str, list[float]]:
    """Median and spread of each signal on healthy periods of the training data."""
    healthy = [transform(p.observed) for p in periods if not p.incidents]
    x = np.concatenate(healthy)
    median = np.nanmedian(x, axis=0)
    spread = 1.4826 * np.nanmedian(np.abs(x - median), axis=0)
    deviation = np.nanstd(x, axis=0)
    spread = np.where(spread > 1e-9, spread, np.where(deviation > 1e-9, deviation, 1.0))
    return {"median": median.tolist(), "spread": spread.tolist()}


def zscores(observed: np.ndarray, ref: Mapping[str, Any]) -> np.ndarray:
    z = (transform(observed) - np.array(ref["median"])) / np.array(ref["spread"])
    return np.clip(z, -30.0, 30.0)


def rolling(z: np.ndarray, window: int = 60, skip: int = 5) -> np.ndarray:
    """z relative to the recent past, so a slow platform change is not an incident for ever."""
    out = z.copy()
    for t in range(skip + 10, len(z)):
        past = z[max(0, t - window - skip) : t - skip]
        seen = ~np.isnan(past)
        base = np.where(seen.any(0), np.nansum(past, 0) / np.maximum(seen.sum(0), 1), 0.0)
        out[t] = z[t] - base
    return out


def ewma(z: np.ndarray, alpha: float = 0.3) -> np.ndarray:
    out, state = np.zeros_like(z), np.zeros(z.shape[1])
    for t, row in enumerate(z):
        state = np.where(np.isnan(row), state, (1 - alpha) * state + alpha * np.nan_to_num(row))
        out[t] = state
    return out


def cusum(z: np.ndarray, slack: float = 1.5, cap: float = 40.0) -> np.ndarray:
    out, state = np.zeros_like(z), np.zeros(z.shape[1])
    for t, row in enumerate(z):
        step = np.where(np.isnan(row), 0.0, np.abs(np.nan_to_num(row)) - slack)
        state = np.clip(state + step, 0.0, cap)
        out[t] = state
    return out


def features(observed: np.ndarray, ref: Mapping[str, Any]) -> np.ndarray:
    z = zscores(observed, ref)
    return np.hstack([np.nan_to_num(z), ewma(z), np.isnan(z).astype(float)])


def columns_of(kind: str) -> list[int]:
    own = [i for i, s in enumerate(iw.SIGNALS) if s[2] == kind]
    return [i + block * len(iw.SIGNALS) for block in range(3) for i in own]


def labels(period: iw.Period) -> np.ndarray:
    y = np.zeros(len(period.observed), dtype=int)
    for incident in period.incidents:
        y[incident["start"] : incident["end"] + 1] = 1
    return y


def score(model: Mapping[str, Any], observed: np.ndarray) -> np.ndarray:
    """The score of every run of one period under a JSON model."""
    kind = model["kind"]
    if kind == "rules":
        out = np.zeros(len(observed))
        for name, limit, sign in RULES:
            v = observed[:, iw.INDEX[name]]
            ratio = v / limit if sign > 0 else limit / np.maximum(v, 1.0)
            out = np.fmax(out, ratio)
        return out
    z = zscores(observed, model["reference"])
    if kind == "logistic":
        x = features(observed, model["reference"])
        if model["columns"]:
            x = x[:, model["columns"]]
        logit = x @ np.array(model["coef"]) + model["intercept"]
        return 1.0 / (1.0 + np.exp(-logit))
    value = {
        "robust_z": lambda: np.abs(z),
        "rolling_z": lambda: np.abs(rolling(z)),
        "ewma_z": lambda: np.abs(ewma(z)),
        "cusum": lambda: cusum(z),
    }[kind]()
    return np.nan_to_num(value).max(axis=1)


def alerts(flags: np.ndarray) -> list[tuple[int, int]]:
    """Maximal groups of flagged runs, joined over gaps of at most ``GAP``."""
    found: list[tuple[int, int]] = []
    for t in np.flatnonzero(flags):
        if found and t - found[-1][1] <= GAP + 1:
            found[-1] = (found[-1][0], int(t))
        else:
            found.append((int(t), int(t)))
    return found


def outcome(period: iw.Period, flags: np.ndarray) -> dict[str, Any]:
    """What one period contributes to every measure."""
    y = labels(period)
    raised = alerts(flags)
    false = sum(not y[a : b + 1].any() for a, b in raised)
    incidents = []
    for incident in period.incidents:
        a, b = incident["start"], incident["end"]
        hits = [(x, z) for x, z in raised if x <= b and z >= a]
        first = max(hits[0][0], a) if hits else None
        incidents.append({"hit": bool(hits), "delay": None if first is None else first - a})
    return {
        "family": period.family,
        "runs": len(y),
        "healthy": int((y == 0).sum()),
        "flagged_healthy": int((flags & (y == 0)).sum()),
        "alerts": len(raised),
        "false": int(false),
        "incidents": incidents,
    }


def _resampled(n: int, seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).integers(n, size=(RESAMPLES, n))


def totals(outcomes: Sequence[Mapping[str, Any]]) -> dict[str, np.ndarray]:
    """Per-period sums as arrays, the independent unit that intervals resample."""
    return {
        "healthy": np.array([o["healthy"] for o in outcomes], float),
        "false": np.array([o["false"] for o in outcomes], float),
        "found": np.array([sum(i["hit"] for i in o["incidents"]) for o in outcomes], float),
        "incidents": np.array([len(o["incidents"]) for o in outcomes], float),
    }


def rates(t: Mapping[str, np.ndarray], picks: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Recall and false alerts per 1,000 healthy runs of each resample."""
    recall = t["found"][picks].sum(1) / np.maximum(t["incidents"][picks].sum(1), 1)
    false = 1000.0 * t["false"][picks].sum(1) / np.maximum(t["healthy"][picks].sum(1), 1)
    return recall, false


def summary(outcomes: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    t = totals(outcomes)
    recall, false = rates(t, _resampled(len(outcomes)))
    n, healthy = int(t["incidents"].sum()), int(t["healthy"].sum())
    raised = sum(o["alerts"] for o in outcomes)
    delays = [i["delay"] for o in outcomes for i in o["incidents"] if i["hit"]]
    missed: dict[str, int] = {}
    for o in outcomes:
        misses = sum(not i["hit"] for i in o["incidents"])
        if misses:
            missed[o["family"]] = missed.get(o["family"], 0) + misses
    runs = sum(o["runs"] for o in outcomes)
    per_1000 = 1000.0 * t["false"].sum() / max(healthy, 1)
    return {
        "periods": len(outcomes),
        "incidents": n,
        "healthy_runs": healthy,
        "recall": float(t["found"].sum() / max(n, 1)),
        "recall_interval": [float(q) for q in np.quantile(recall, [0.025, 0.975])],
        "false_alerts": int(t["false"].sum()),
        "false_per_1000_healthy_runs": float(per_1000),
        "false_per_1000_upper95": float(np.quantile(false, 0.95)),
        "false_per_healthy_hour": float(per_1000 * 60 / 1000),
        "false_positive_rate": sum(o["flagged_healthy"] for o in outcomes) / max(healthy, 1),
        "alert_precision": (raised - int(t["false"].sum())) / max(raised, 1),
        "alerts_per_hour": 60.0 * raised / max(runs, 1),
        "median_delay_runs": float(np.median(delays)) if delays else None,
        "missed_by_family": dict(sorted(missed.items())),
    }


def paired(first: Sequence[Mapping[str, Any]], second: Sequence[Mapping[str, Any]]) -> dict:
    """Differences second minus first on the same periods, with 95 % intervals."""
    picks = _resampled(len(first))
    a, b = rates(totals(first), picks), rates(totals(second), picks)
    return {
        name: [float(q) for q in np.quantile(b[i] - a[i], [0.025, 0.975])]
        for i, name in enumerate(("recall", "false_per_1000"))
    }


def calibrate(
    scores: Sequence[np.ndarray], periods: Sequence[iw.Period], budget: float = BUDGET
) -> float:
    """The lowest threshold within half of ``budget`` and half of ``MAX_FLAGGED`` on validation.

    Both limits are needed: an alert that never clears counts as one false alert at most.
    """
    pooled = np.concatenate(scores)
    candidates = np.unique(np.quantile(pooled, np.linspace(0.5, 1.0, 400)))
    healthy = sum(int((labels(p) == 0).sum()) for p in periods)
    low, high = 0, len(candidates) - 1
    while low < high:
        middle = (low + high) // 2
        found = [
            outcome(p, s > candidates[middle]) for p, s in zip(periods, scores, strict=True)
        ]
        false, flagged = (sum(o[k] for o in found) for k in ("false", "flagged_healthy"))
        if 1000.0 * false / max(healthy, 1) <= budget / 2 and flagged / max(healthy, 1) <= (
            MAX_FLAGGED / 2
        ):
            high = middle
        else:
            low = middle + 1
    return float(candidates[low])


def evaluate(
    scorer: Any, threshold: float, periods: Sequence[iw.Period]
) -> tuple[list[dict[str, Any]], float]:
    """Outcomes per period and scoring milliseconds per run."""
    started = time.perf_counter()
    scores = [scorer(p.observed) for p in periods]
    elapsed = 1000.0 * (time.perf_counter() - started) / max(1, sum(len(s) for s in scores))
    return [outcome(p, s > threshold) for p, s in zip(periods, scores, strict=True)], elapsed


def fit(
    kind: str,
    train: Sequence[iw.Period],
    validation: Sequence[iw.Period],
    budget: float = BUDGET,
    columns: Sequence[int] = (),
) -> dict[str, Any]:
    """A JSON model: parameters from training periods, threshold from validation periods."""
    model: dict[str, Any] = {"kind": kind, "budget": budget}
    if kind != "rules":
        model["reference"] = reference(train)
    if kind == "logistic":
        x = np.concatenate([features(p.observed, model["reference"]) for p in train])
        if columns:
            x = x[:, list(columns)]
        y = np.concatenate([labels(p) for p in train])
        clf = LogisticRegression(max_iter=300, C=0.1).fit(x, y)
        model |= {
            "columns": list(columns),
            "coef": clf.coef_[0].tolist(),
            "intercept": float(clf.intercept_[0]),
        }
    elif kind not in ("rules", "robust_z", "rolling_z", "ewma_z", "cusum"):
        raise ValueError(f"unknown model kind: {kind}")
    scores = [score(model, p.observed) for p in validation]
    model["threshold"] = calibrate(scores, validation, budget)
    return model


def _fusions(
    train: Sequence[iw.Period], validation: Sequence[iw.Period], ref: Mapping[str, Any]
) -> dict[str, Any]:
    """Three ways to combine one logistic scorer per telemetry kind."""
    single = {
        k: fit("logistic", train, validation, columns=columns_of(k)) | {"reference": dict(ref)}
        for k in KINDS
    }
    y = np.concatenate([labels(p) for p in validation])
    weights, quiet = {}, {}
    healthy = [p for p in validation if not p.incidents]
    for kind, model in single.items():
        s = np.concatenate([score(model, p.observed) for p in validation])
        order = np.argsort(-s, kind="stable")
        precision = np.cumsum(y[order]) / np.arange(1, len(y) + 1)
        weights[kind] = max(0.0, float(precision[y[order] == 1].mean() - y.mean()))
        quiet[kind] = float(
            np.quantile(np.concatenate([score(model, p.observed) for p in healthy]), 0.99)
        )

    def stacked(observed: np.ndarray) -> np.ndarray:
        return np.stack([score(single[k], observed) / max(quiet[k], 1e-6) for k in KINDS])

    def present(observed: np.ndarray) -> np.ndarray:
        return np.stack(
            [
                (~np.isnan(observed[:, [i for i, s in enumerate(iw.SIGNALS) if s[2] == k]])).any(1)
                for k in KINDS
            ]
        ).astype(float)

    w = np.array([weights[k] for k in KINDS])[:, None]
    return {
        "single": single,
        "weights": weights,
        "methods": {
            "fusion_max": lambda o: stacked(o).max(0),
            "fusion_weighted": lambda o: (stacked(o) * w).sum(0) / w.sum(),
            "fusion_available": lambda o: (
                (stacked(o) * w * present(o)).sum(0) / np.maximum((w * present(o)).sum(0), 1e-9)
            ),
        },
    }


def study(
    train: Sequence[iw.Period],
    validation: Sequence[iw.Period],
    pools: Mapping[str, Sequence[iw.Period]],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Every method at both budgets on every test pool; also the JSON models."""
    ref = reference(train)
    models = {
        k: fit(k, train, validation)
        for k in ("rules", "robust_z", "rolling_z", "ewma_z", "cusum", "logistic")
    }
    fused = _fusions(train, validation, ref)
    methods: dict[str, Any] = {k: (lambda o, m=m: score(m, o)) for k, m in models.items()}
    xs = np.concatenate([features(p.observed, ref) for p in train])
    ys = np.concatenate([labels(p) for p in train])
    trees = HistGradientBoostingClassifier(max_iter=80, max_depth=3, random_state=0).fit(xs, ys)
    methods["trees"] = lambda o: trees.predict_proba(features(o, ref))[:, 1]
    methods |= {f"only_{k}": (lambda o, m=m: score(m, o)) for k, m in fused["single"].items()}
    methods |= fused["methods"]
    report: dict[str, Any] = {"fusion_weights": fused["weights"], "methods": {}}
    kept: dict[str, list] = {}
    for name, scorer in methods.items():
        validation_scores = [scorer(p.observed) for p in validation]
        entry: dict[str, Any] = {}
        for label, budget in (("primary", BUDGET), ("secondary", SECONDARY_BUDGET)):
            threshold = calibrate(validation_scores, validation, budget)
            entry[label] = {}
            for pool, periods in pools.items():
                outcomes, ms = evaluate(scorer, threshold, periods)
                entry[label][pool] = summary(outcomes) | {"ms_per_run": ms}
                if label == "primary":
                    kept[f"{name}/{pool}"] = outcomes
        report["methods"][name] = entry
    simple = ("rules", "robust_z", "rolling_z", "ewma_z", "cusum")
    for pool in pools:
        best = max(
            simple, key=lambda m: report["methods"][m]["primary"][pool]["recall"]
        )  # fmt: skip
        for name in methods:
            entry = report["methods"][name]["primary"][pool]
            entry["against_best_simple"] = {
                "method": best,
                **paired(kept[f"{best}/{pool}"], kept[f"{name}/{pool}"]),
            }
    return report, models


def anomalies(observed: np.ndarray, ref: Mapping[str, Any], limit: float = 5.0) -> dict:
    """Per component, the runs where one of its signals is far from healthy (two of three)."""
    z = zscores(observed, ref)
    out = {}
    for component in iw.COMPONENTS:
        own = [i for i, s in enumerate(iw.SIGNALS) if s[0] == component]
        hot = (np.abs(np.nan_to_num(z[:, own])) > limit).any(1).astype(int)
        steady = np.convolve(hot, [1, 1, 1])[: len(hot)] >= 2
        out[component] = steady
    return out


ADJACENT = {frozenset(e) for e in iw.EDGES}


def group(items: Sequence[tuple[str, int, int]], method: str) -> list[list[int]]:
    """Group component alerts (component, first run, last run) into incident records."""
    parent = list(range(len(items)))

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    for i, (a, s, e) in enumerate(items):
        for j, (b, s2, e2) in enumerate(items[:i]):
            close = s <= e2 + 3 and s2 <= e + 3
            if method == "none" or not close:
                continue
            if method == "time" or (
                method == "topology" and (a == b or frozenset((a, b)) in ADJACENT)
            ):
                parent[root(i)] = root(j)
    out: dict[int, list[int]] = {}
    for i in range(len(items)):
        out.setdefault(root(i), []).append(i)
    return list(out.values())


def component_alerts(period: iw.Period, ref: Mapping[str, Any]) -> list[tuple[str, int, int]]:
    found = [
        (component, a, b)
        for component, flags in anomalies(period.observed, ref).items()
        for a, b in alerts(flags)
        if b > a  # one isolated run is noise
    ]
    return sorted(found, key=lambda x: (x[1], x[0]))


def owner(period: iw.Period, item: tuple[str, int, int]) -> int | None:
    """The incident a component alert belongs to, by truth: component affected, windows meet."""
    component, a, b = item
    for i, incident in enumerate(period.incidents):
        if component in incident["affected"] and a <= incident["end"] and b >= incident["start"]:
            return i
    return None


def correlation(periods: Sequence[iw.Period], ref: Mapping[str, Any]) -> dict[str, Any]:
    out = {}
    for method in ("none", "time", "topology"):
        tp = fp = fn = found = single = merged = records = 0
        for period in periods:
            items = component_alerts(period, ref)
            owners = [owner(period, x) for x in items]
            groups = group(items, method)
            where = {i: g for g, members in enumerate(groups) for i in members}
            for i in range(len(items)):
                for j in range(i):
                    same = owners[i] is not None and owners[i] == owners[j]
                    together = where[i] == where[j]
                    tp += same and together
                    fp += together and not same
                    fn += same and not together
            for n in range(len(period.incidents)):
                mine = {where[i] for i in range(len(items)) if owners[i] == n}
                if mine:
                    found += 1
                    single += len(mine) == 1
                    records += len(mine)
            merged += sum(len({owners[i] for i in g} - {None}) > 1 for g in groups)
        out[method] = {
            "pair_precision": tp / (tp + fp) if tp + fp else None,
            "pair_recall": tp / (tp + fn) if tp + fn else None,
            "incidents_with_alerts": found,
            "share_in_one_record": single / max(found, 1),
            "records_per_incident": records / max(found, 1),
            "records_mixing_incidents": int(merged),
        }
    return out
