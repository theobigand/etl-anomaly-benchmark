"""Measure one run of one detector on one table, stage by stage, in a fresh process.

Used by ``tools/isolated_cost.py``; prints one JSON record. The stages are the ones of
``protocol_engine.evaluate_data`` (partition, injection, featurization, fit, score), timed apart,
with the fit of a tuned detector split into the selection trials and the rest. Nothing here
decides a result: scores are computed only to be timed, and the recall of the run is recorded
beside the cost so a measurement can be matched to its evaluation.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "research"), str(ROOT / "src")]

import phase_memory as pm  # noqa: E402

THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")


def current_rss_mb() -> float:
    out = subprocess.run(
        ["ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True, check=False
    )
    return round(int(out.stdout.strip() or 0) / 1024, 1)


def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024), 1)


LATENCY_CALLS, BATCH_SIZES = 100, (1, 10, 100, 1000)


def serving_profile(score, frame) -> dict:
    """Single-row latency (median and 95th percentile) and rows per second by batch size."""
    clock = time.perf_counter
    out: dict = {"calls": LATENCY_CALLS, "batches": {}}
    for size in BATCH_SIZES:
        if size > len(frame):
            continue
        times = []
        for i in range(LATENCY_CALLS):
            start = (i * size) % (len(frame) - size + 1)
            part = frame.iloc[start : start + size]
            t = clock()
            score(part)
            times.append(clock() - t)
        times.sort()
        median = times[len(times) // 2]
        out["batches"][str(size)] = {
            "median_ms": round(1000 * median, 4),
            "p95_ms": round(1000 * times[int(0.95 * len(times)) - 1], 4),
            "rows_per_second": round(size / median, 1) if median else None,
        }
    return out


def calibration_overhead(args: argparse.Namespace) -> dict:
    """Seconds of each threshold rule on one seeded score stream."""
    import calibration as ca
    import numpy as np

    scores = np.random.default_rng(args.seed).gamma(2.0, size=100_000)
    fixed = scores > np.quantile(scores[:5000], 0.99)
    seconds, phases = {}, pm.Phases()
    for method in ca.METHODS:
        t = time.perf_counter()
        phases.run(method, lambda m=method: ca.calibrate(scores, fixed, 288, m))
        seconds[method] = round(time.perf_counter() - t, 4)
    return {"rows": len(scores), "seconds": seconds, "footprint_mib": phases.found}


def hybrid_overhead(args: argparse.Namespace) -> dict:
    """Seconds per load of profiling, each stage and the combined decision."""
    import hybrid_pipeline as hp
    import pipeline_batch as pb
    import registry_units as ru

    audit = json.loads((ru.EVIDENCE / "batch_eligibility.json").read_text())["groups"]
    table, _ = ru.load_group(args.group, audit[args.group], args.views)
    clean = pb.make_batches(table)
    ref_idx, val_idx, test_idx = pb.split_batches(len(clean))
    ref = pb.Reference([clean[i] for i in ref_idx])
    fitted = pb.fit_learned(ref, args.seed, ("knn", "isolation_forest"))
    val = pb.profile_stream(ref, [clean[i] for i in val_idx], clean[val_idx[0] - 1])
    stages = ("constraint_rules", "distribution_distance", "knn", "isolation_forest")
    checked = {s: pb.detector_scores(s, ref, val, fitted, args.seed) for s in stages}
    seconds: dict[str, list[float]] = {name: [] for name in ("profile", *stages, *hp.HYBRIDS)}
    for i in test_idx:
        t = time.perf_counter()
        raw = pb.profile_stream(ref, [clean[i]], clean[i - 1])
        seconds["profile"].append(time.perf_counter() - t)
        found = {}
        for name in stages:
            t = time.perf_counter()
            found[name] = pb.detector_scores(name, ref, raw, fitted, args.seed)
            seconds[name].append(time.perf_counter() - t)
        for name, parts in hp.HYBRIDS.items():
            t = time.perf_counter()
            hp.conformal_p([checked[p] for p in parts], [found[p] for p in parts])
            seconds[name].append(time.perf_counter() - t)
    return {
        "loads": len(test_idx),
        "validation_loads": len(val_idx),
        "median_ms_per_load": {
            name: round(1000 * sorted(v)[len(v) // 2], 4) for name, v in seconds.items()
        },
    }


def measure(args: argparse.Namespace) -> dict:
    import numpy as np
    import pandas as pd
    import protocol_engine as pe
    import unit_executor as ue

    if args.threads:
        for name in THREAD_VARIABLES:
            os.environ[name] = str(args.threads)
    try:
        import torch

        torch.set_num_threads(args.threads or 1)
    except ImportError:
        pass
    if args.detector == "calibration_overhead":
        return calibration_overhead(args)
    if args.detector == "hybrid_overhead":
        return hybrid_overhead(args)
    clock = time.perf_counter
    stages: dict[str, float] = {}
    phases = pm.Phases()
    baseline = pm.read()
    rss_start = current_rss_mb()
    t = clock()

    def load():
        if args.synthetic:
            rng = np.random.default_rng(args.seed)
            return pd.DataFrame(rng.normal(size=(20000, 8)), columns=[f"c{i}" for i in range(8)])
        return ue.load_real("P-TAB", args.group, args.category, args.evidence, args.views)[0]

    raw = phases.run("load", load)
    stages["load"] = clock() - t
    rss_loaded = current_rss_mb()
    t = clock()
    parts, summary = pe.partition_units("P-TAB", raw)
    stages["partition"] = clock() - t
    budget = pe.get_profile("registered").budget
    faults = pe.registered_positives(summary.test_units, budget)
    t = clock()
    injected, truth = pe._inject_test(
        "P-TAB", parts["test"], faults, args.seed, "", "registered", 0.0
    )
    stages["injection"] = clock() - t
    record: dict = {
        "train_rows": int(summary.train_units),
        "test_rows": int(summary.test_units),
        "columns": int(raw.shape[1]),
        "faults": len(truth),
    }
    if args.detector == "rule_baseline":
        t = clock()
        rule = phases.run("fit", lambda: pe.TabularConstraints().fit(parts["train"]))
        stages["fit"] = clock() - t
        rss_fitted = current_rss_mb()
        t = clock()
        scores = phases.run("score", lambda: rule.score(injected))
        stages["score"] = clock() - t
        rss_scored = current_rss_mb()
        score_rows, scored_frame = rule.score, injected
        stages["preprocessing"] = 0.0
        record["fit_rows"] = int(len(parts["train"]))
    else:
        t = clock()
        train_x, test_x = phases.run(
            "preprocessing",
            lambda: pe._featurize_protocol("P-TAB", parts["train"], injected),
        )
        stages["preprocessing"] = clock() - t
        fit_x = (
            train_x.sample(n=args.fit_cap, random_state=args.seed)
            if 0 < args.fit_cap < len(train_x)
            else train_x
        )
        record["fit_rows"] = int(len(fit_x))
        record["features"] = int(train_x.shape[1])
        if args.detector == "deep_svdd_seeded":
            import engine_tuning

            detector = engine_tuning.SeededDeepSVDD(random_state=args.seed)
        else:
            detector = ue.make_detector(args.detector, args.seed)()
        t = clock()
        phases.run("fit", lambda: detector.fit(fit_x))
        stages["fit"] = clock() - t
        rss_fitted = current_rss_mb()
        t = clock()
        scores = phases.run("score", lambda: detector.score(test_x))
        stages["score"] = clock() - t
        rss_scored = current_rss_mb()
        score_rows, scored_frame = detector.score, test_x
        settings = detector.settings() if hasattr(detector, "settings") else {}
        selection = getattr(detector, "selection", None)
        if selection:
            trials = selection.get("trials", [])
            record["tuning"] = {
                "configurations": len(trials),
                "trial_seconds": round(sum(x.get("seconds", 0.0) for x in trials), 4),
            }
            settings = getattr(getattr(detector, "_detector", None), "settings", lambda: {})()
        record["converged"] = settings.get("converged") if isinstance(settings, dict) else None
        record["iterations"] = settings.get("n_iter") if isinstance(settings, dict) else None
    end = pm.read()
    if baseline and end:
        record["footprint_mib"] = {
            "baseline": baseline["now"],
            "end_to_end_peak": end["lifetime_peak"],
            "end": end["now"],
            "phases": phases.found,
        }
    k = pe.us.alert_count(len(scores), budget)
    alerts = pe.us.select_alerts(scores, k)
    record["recall_at_k"] = pe.us.recall_at_k(alerts, truth)
    record["scored_units"] = int(len(scores))
    record["finite_scores"] = bool(np.isfinite(scores.to_numpy(dtype=float)).all())
    stages["end_to_end"] = sum(
        stages[s] for s in ("partition", "injection", "preprocessing", "fit", "score")
    )
    record["seconds"] = {key: round(value, 4) for key, value in stages.items()}
    record["score_ms_per_1000_units"] = round(
        1000 * stages["score"] / max(len(scores), 1) * 1000, 3
    )
    record["rss_mb"] = {
        "start": rss_start,
        "after_load": rss_loaded,
        "after_fit": rss_fitted,
        "after_score": rss_scored,
        "peak": peak_rss_mb(),
    }
    if args.latency:
        # scoring only: featurization of a single row is not part of this measurement
        record["serving"] = serving_profile(score_rows, scored_frame)
    record["threads"] = {name: os.environ.get(name) for name in THREAD_VARIABLES}
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--group", default="")
    parser.add_argument("--category", default="C1")
    parser.add_argument("--detector", required=True)
    parser.add_argument("--fit-cap", type=int, default=0)
    parser.add_argument("--seed", type=int, default=20261221)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument(
        "--evidence",
        type=Path,
        default=ROOT / "verification/evidence/confirmatory_registry_2026-12-19",
    )
    parser.add_argument(
        "--views", type=Path, default=Path(os.environ.get("ETL_VIEWS", ROOT / "data/experimental"))
    )
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--latency", action="store_true", help="also profile single-row and batch")
    args = parser.parse_args()
    if os.environ.get("ETLB_EVENTS"):
        parser.error("unset ETLB_EVENTS: cost is measured with instrumentation off")
    print(json.dumps(measure(args), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
