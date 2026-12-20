"""Synthetic validation pilot of the proposed event-window unit (no real data, no registry change).

Unit under test: consecutive events of a log cut into windows of a fixed number of events,
replayed in time order as successive loads. Each window is profiled against the first 40 percent
of windows (reference). Four load faults of the temporal-batch family carry over to a log and are
injected into 30 percent of the test windows:

* partial_load: only a share of the window's events arrive (kept 0.7, 0.4, 0.1)
* duplicate_load: a share of events is delivered twice (0.2, 0.5, 1.0)
* stale_batch: the window is replaced by the clean window 1, 3 or 10 windows earlier
* schema_drop: the resource column is absent, or the activity column at the highest level

The profile is: event count, duplicate share, distinct cases, mean log inter-event gap, share of
missing resource values, and the share of each reference activity plus an unseen-activity share.
Detectors: volume and freshness rule (count outside the reference range, window identical to the
previous one), distribution distance (L1 between activity shares and the reference mean),
k-nearest-neighbour distance and isolation forest on the standardized profile. The alert threshold
of every detector is the 0.95 quantile of its clean validation scores, as for temporal batches;
the report gives recall per mechanism and level and the clean false-alert rate on the test
windows.

The logs are simulated: a Markov process with a Dirichlet transition matrix over 8 or 25
activities, Poisson case arrivals and exponential gaps. This validates the unit's mechanics and
the calibration, not detector quality on real logs: real logs are run only after the freeze lift
and an authorization record.

    python -m tools.event_window_pilot --out <file> [--seeds 5] [--mode events|time]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import NearestNeighbors

WINDOW, N_WINDOWS = 200, 100
REFERENCE, VALIDATION = 0.4, 0.2
FAULT_SHARE, QUANTILE = 0.3, 0.95
MECHANISMS = ("partial_load", "duplicate_load", "stale_batch", "schema_drop")
SEVERITY = {
    "partial_load": (0.7, 0.4, 0.1),
    "duplicate_load": (0.2, 0.5, 1.0),
    "stale_batch": (1, 3, 10),
    "schema_drop": ("resource", "resource", "activity"),
}
DETECTORS = ("volume_freshness", "distribution_distance", "knn", "isolation_forest")
SHAPES = {"small_vocabulary": 8, "large_vocabulary": 25}


def simulate_log(seed: int, vocabulary: int, windows: int = N_WINDOWS) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = WINDOW * windows
    transition = rng.dirichlet(np.full(vocabulary, 0.3), size=vocabulary)
    rate = rng.uniform(0.5, 3.0, vocabulary)
    cases, activity, time, resource = [], [], [], []
    now, case = 0.0, 0
    while len(cases) < n:
        case += 1
        now += rng.exponential(0.5)
        state, t = int(rng.integers(vocabulary)), now
        for _ in range(int(rng.integers(3, 12))):
            cases.append(case)
            activity.append(state)
            time.append(t)
            resource.append(int(rng.integers(20)))
            t += rng.exponential(1 / rate[state])
            state = int(rng.choice(vocabulary, p=transition[state]))
    log = pd.DataFrame({"case": cases, "activity": activity, "time": time, "resource": resource})
    return log.sort_values("time", kind="stable").head(n).reset_index(drop=True)


def cut(log: pd.DataFrame, mode: str = "events") -> list[pd.DataFrame]:
    """Windows of ``WINDOW`` consecutive events, or of equal time spans (the count then varies)."""
    count = len(log) // WINDOW
    if mode == "events":
        return [
            log.iloc[i * WINDOW : (i + 1) * WINDOW].reset_index(drop=True) for i in range(count)
        ]
    span = log["time"].iloc[-1] / count
    index = np.minimum((log["time"] // span).astype(int), count - 1)
    return [g.reset_index(drop=True) for _, g in log.groupby(index, sort=True)]


def inject(
    window: pd.DataFrame, mechanism: str, level: int, rng: np.random.Generator, history: list
) -> pd.DataFrame:
    value = SEVERITY[mechanism][level]
    n = len(window)
    if mechanism == "partial_load":
        keep = max(2, round(n * value))
        return window.iloc[np.sort(rng.choice(n, keep, replace=False))].reset_index(drop=True)
    if mechanism == "duplicate_load":
        extra = window.iloc[rng.choice(n, max(1, round(n * value)), replace=value > 1)]
        return pd.concat([window, extra], ignore_index=True)
    if mechanism == "stale_batch":
        return history[-min(int(value), len(history))].copy()
    out = window.copy()
    out[value] = np.nan
    return out


def profile(window: pd.DataFrame, vocabulary: list[int]) -> dict[str, float]:
    activity = window["activity"]
    shares = {f"share_{a}": float((activity == a).mean()) for a in vocabulary}
    gaps = np.diff(window["time"].to_numpy())
    return {
        "rows": float(len(window)),
        "dup_share": float(window.duplicated().mean()) if len(window) else 0.0,
        "cases": float(window["case"].nunique()),
        "gap": float(gaps.mean()) if len(gaps) else 0.0,
        "resource_missing": float(window["resource"].isna().mean()) if len(window) else 1.0,
        "activity_missing": float(activity.isna().mean()) if len(window) else 1.0,
        "unseen": float((~activity.isin(vocabulary) & activity.notna()).mean())
        if len(window)
        else 0.0,
        **shares,
    }


def run_one(seed: int, vocabulary: int, mode: str = "events") -> dict:
    rng = np.random.default_rng(seed + 1000)
    windows = cut(simulate_log(seed, vocabulary), mode)
    n = len(windows)
    a, b = int(n * REFERENCE), int(n * (REFERENCE + VALIDATION))
    vocab = sorted(set(pd.concat(windows[:a])["activity"]))
    # test windows: a fixed share carries one fault; the others stay clean
    faulted = {
        i: (MECHANISMS[k % 4], int(rng.integers(3)))
        for k, i in enumerate(
            sorted(rng.choice(range(b, n), int(FAULT_SHARE * (n - b)), replace=False))
        )
    }
    delivered, truth = [], []
    for i, w in enumerate(windows):
        if i in faulted:
            delivered.append(inject(w, *faulted[i], rng, windows[:i]))
            truth.append(faulted[i])
        else:
            delivered.append(w)
            truth.append(None)
    table = pd.DataFrame([profile(w, vocab) for w in delivered])
    return detect(
        table, delivered, truth, a, b, MECHANISMS, ["resource_missing", "activity_missing"]
    )


def detect(
    table: pd.DataFrame,
    delivered: list[pd.DataFrame],
    truth: list,
    a: int,
    b: int,
    mechanisms: tuple[str, ...],
    completeness: list[str],
) -> dict:
    """Score profiled windows with the four detectors, thresholded on the clean validation part.

    ``table`` has one profile row per window with a ``rows`` column and ``share_*`` columns;
    ``truth`` holds ``None`` or ``(mechanism, level)`` per window; windows ``[:a]`` are the
    reference,
    ``[a:b]`` the clean validation and ``[b:]`` the test.
    """
    ref, val, test = table.iloc[:a], table.iloc[a:b], table.iloc[b:]
    mean, sd = ref.mean(), ref.std(ddof=0).replace(0, 1.0)
    z = lambda frame: ((frame - mean) / sd).fillna(0.0)  # noqa: E731
    shares = [c for c in table if c.startswith("share_")]
    keys = [pd.util.hash_pandas_object(w, index=False).sum() if len(w) else 0 for w in delivered]
    n = len(delivered)
    repeated = np.array([keys[i] in set(keys[:i]) and len(delivered[i]) > 0 for i in range(n)])
    lo, hi = ref["rows"].min(), ref["rows"].max()
    missing_max = ref[completeness].max()

    def volume(frame, offset):
        outside = ((frame["rows"] < lo) | (frame["rows"] > hi)).to_numpy()
        incomplete = (frame[completeness] > missing_max).any(axis=1)
        return (outside | repeated[offset : offset + len(frame)] | incomplete.to_numpy()).astype(
            float
        )

    def distance(frame, _):
        return np.abs(frame[shares] - ref[shares].mean()).sum(axis=1).to_numpy()

    knn = NearestNeighbors(n_neighbors=5).fit(z(ref))
    forest = IsolationForest(random_state=0, n_estimators=100).fit(z(ref))
    scorers = {
        "volume_freshness": volume,
        "distribution_distance": distance,
        "knn": lambda f, _: knn.kneighbors(z(f))[0].mean(axis=1),
        "isolation_forest": lambda f, _: -forest.score_samples(z(f)),
    }
    out = {}
    for name in DETECTORS:
        # a rule alerts when violated: a binary score has no quantile to calibrate, and the quantile
        # of such scores becomes 1 (no alert possible) once two validation windows violate it
        threshold = (
            0.5 if name == "volume_freshness" else np.quantile(scorers[name](val, a), QUANTILE)
        )
        alerts = scorers[name](test, b) > threshold
        labels = truth[b:]
        clean = [not alerts[j] for j, t in enumerate(labels) if t is None]
        cell: dict = {"false_alert_rate": float(1 - np.mean(clean))}
        for mech in mechanisms:
            for level in range(3):
                hit = [alerts[j] for j, t in enumerate(labels) if t == (mech, level)]
                cell[f"{mech}_{level}"] = (float(np.mean(hit)), len(hit)) if hit else None
        out[name] = cell
    return out


def study(seeds: int, mode: str = "events") -> dict:
    rows = []
    for shape, vocabulary in SHAPES.items():
        for seed in range(seeds):
            for detector, cell in run_one(seed, vocabulary, mode).items():
                rows.append({"shape": shape, "seed": seed, "detector": detector, **cell})
    summary = {}
    for detector in DETECTORS:
        mine = [r for r in rows if r["detector"] == detector]
        entry = {"false_alert_rate": float(np.mean([r["false_alert_rate"] for r in mine]))}
        for mech in MECHANISMS:
            for level in range(3):
                hits = sum(
                    r[f"{mech}_{level}"][0] * r[f"{mech}_{level}"][1]
                    for r in mine
                    if r[f"{mech}_{level}"]
                )
                total = sum(r[f"{mech}_{level}"][1] for r in mine if r[f"{mech}_{level}"])
                entry[f"{mech}_{level}"] = {
                    "recall": hits / total if total else None,
                    "windows": total,
                }
        summary[detector] = entry
    return {
        "seeds": seeds,
        "shapes": SHAPES,
        "window_events": WINDOW,
        "summary": summary,
        "runs": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--mode", choices=("events", "time"), default="events")
    args = parser.parse_args()
    result = study(args.seeds, args.mode)
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    for detector, entry in result["summary"].items():
        print(detector, round(entry["false_alert_rate"], 3))


if __name__ == "__main__":
    main()
