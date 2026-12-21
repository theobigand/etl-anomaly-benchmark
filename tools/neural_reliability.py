"""Reproducibility, seed sensitivity and training-length probes of the neural detectors.

One worker fits one detector on one real table (the engine's partition, registered injection and
train-only preprocessing) in a fresh process, ``fits`` times, and stores the test scores of every
fit. The orchestrator runs three probes and compares the stored scores:

- ``repro``: identical configuration repeated, with default threads and with one thread, and for the
  Deep SVDD with every global random generator seeded as well. Separates deterministic
  reproducibility (identical scores) from statistical reproducibility (same ranking, same recall).
- ``seeds``: five detector seeds, one fit each: score, ranking, threshold and recall spread.
- ``sweep``: training length at 0.5, 1, 2 and 4 times the library default for Deep SVDD and AE1SVM.

Nothing here changes a detector or its default: training length and seed are constructor arguments
of the existing classes. Raw scores live in the durable store, summaries in the repository.
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research"), str(ROOT / "src")]

TABLES = (("openml_47059", "C1"), ("openml_45918", "C1"), ("openml_574", "C1"))
DETECTORS = ("deep_svdd", "ae1svm", "lunar", "autoencoder", "vae", "dif")
DEFAULT_EPOCHS = {"deep_svdd": ("epochs", 100), "ae1svm": ("epochs", 50)}
RUN_SEED = 20261229
THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")


def worker(args: argparse.Namespace) -> dict[str, Any]:
    import random

    import pandas as pd
    import protocol_engine as pe
    import unit_executor as ue
    from sklearn.metrics import roc_auc_score

    if args.threads:
        for name in THREAD_VARIABLES:
            os.environ[name] = str(args.threads)
    import torch

    if args.threads:
        torch.set_num_threads(args.threads)
    raw, _ = ue.load_real("P-TAB", args.group, args.category, args.evidence, args.views)
    parts, summary = pe.partition_units("P-TAB", raw)
    budget = pe.get_profile("registered").budget
    faults = pe.registered_positives(summary.test_units, budget)
    injected, truth = pe._inject_test(
        "P-TAB", parts["test"], faults, RUN_SEED, "", "registered", 0.0
    )
    train_x, test_x = pe._featurize_protocol("P-TAB", parts["train"], injected)
    cls = ue.make_detector(args.detector, RUN_SEED)
    kwargs: dict[str, Any] = {}
    if args.detector_seed is not None:
        kwargs["random_state"] = args.detector_seed
    if args.epoch_factor != 1.0:
        name, default = DEFAULT_EPOCHS[args.detector]
        kwargs[name] = max(1, round(default * args.epoch_factor))
    k = pe.us.alert_count(len(test_x), budget)
    truth_set = {str(t) for t in truth}
    labels = np.array([str(i) in truth_set for i in test_x.index], dtype=int)
    scores_all, fits = [], []
    for _ in range(args.fits):
        if args.seed_all:
            random.seed(1)
            np.random.seed(1)
        detector = cls(**kwargs) if kwargs else cls()
        t = time.perf_counter()
        detector.fit(train_x)
        fit_seconds = time.perf_counter() - t
        scores = detector.score(test_x)
        values = scores.to_numpy(dtype=float)
        alerts = pe.us.select_alerts(scores, k)
        settings = detector.settings() if hasattr(detector, "settings") else {}
        scores_all.append(values)
        fits.append(
            {
                "recall_at_k": pe.us.recall_at_k(alerts, truth),
                "auc": float(roc_auc_score(labels, values))
                if 0 < labels.sum() < len(labels)
                else None,
                "threshold": float(np.sort(values)[::-1][k - 1]),
                "fit_seconds": round(fit_seconds, 3),
                "finite": bool(np.isfinite(values).all()),
                "converged": settings.get("converged"),
                "n_iter": settings.get("n_iter"),
            }
        )
    args.scores_out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.scores_out, scores=np.array(scores_all), labels=labels, k=k)
    return {
        "train_rows": int(len(train_x)),
        "test_rows": int(len(test_x)),
        "k": int(k),
        "positives": int(labels.sum()),
        "fits": fits,
        "thread_environment": {n: os.environ.get(n) for n in THREAD_VARIABLES},
        "pandas": pd.__version__,
    }


def tasks() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for (group, category), detector in itertools.product(TABLES, DETECTORS):
        base = {"group": group, "category": category, "detector": detector}
        for threads, replicate in itertools.product((0, 1), (0, 1)):
            out.append(
                {**base, "probe": "repro", "threads": threads, "replicate": replicate, "fits": 2}
            )
        if detector == "deep_svdd":
            for threads, replicate in itertools.product((0, 1), (0, 1)):
                out.append(
                    {**base, "probe": "repro", "threads": threads, "replicate": replicate,
                     "fits": 2, "seed_all": True}
                )  # fmt: skip
        if detector in ("deep_svdd", "ae1svm", "lunar", "autoencoder"):
            for seed in range(5):
                out.append(
                    {**base, "probe": "seeds", "threads": 1, "detector_seed": seed, "fits": 1}
                )
        if detector in DEFAULT_EPOCHS:
            for factor in (0.5, 1.0, 2.0, 4.0):
                out.append(
                    {**base, "probe": "sweep", "threads": 1, "epoch_factor": factor, "fits": 1}
                )
    return out


def task_id(task: dict[str, Any]) -> str:
    parts = [task["probe"], task["detector"], task["group"], f"t{task['threads']}"]
    for key in ("replicate", "detector_seed", "epoch_factor"):
        if key in task:
            parts.append(f"{key[0]}{task[key]}")
    if task.get("seed_all"):
        parts.append("seeded")
    return "_".join(parts)


def run(output: Path, evidence: Path, views: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    log = output / "runs.jsonl"
    done = (
        {json.loads(line)["id"] for line in log.read_text().splitlines()}
        if log.is_file()
        else set()
    )
    for task in tasks():
        ident = task_id(task)
        if ident in done:
            continue
        cmd = [
            sys.executable, __file__, "--worker", "--detector", task["detector"],
            "--group", task["group"], "--category", task["category"],
            "--threads", str(task["threads"]), "--fits", str(task["fits"]),
            "--epoch-factor", str(task.get("epoch_factor", 1.0)),
            "--scores-out", str(output / "scores" / f"{ident}.npz"),
            "--evidence", str(evidence), "--views", str(views),
        ]  # fmt: skip
        if "detector_seed" in task:
            cmd += ["--detector-seed", str(task["detector_seed"])]
        if task.get("seed_all"):
            cmd.append("--seed-all")
        t = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, check=False)
        record: dict[str, Any] = {
            "id": ident,
            **task,
            "wall_seconds": round(time.perf_counter() - t, 2),
        }
        if proc.returncode == 0:
            record |= {"status": "ok", **json.loads(proc.stdout.strip().splitlines()[-1])}
        else:
            record |= {"status": "failed", "error": proc.stderr.strip().splitlines()[-1:]}
        with log.open("a") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return 0


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    from scipy.stats import spearmanr

    return float(spearmanr(a, b).statistic)


def compare(a: np.ndarray, b: np.ndarray, k: int) -> dict[str, float]:
    top_a, top_b = set(np.argsort(-a)[:k]), set(np.argsort(-b)[:k])
    return {
        "identical": bool(np.array_equal(a, b)),
        "max_abs_diff": float(np.max(np.abs(a - b))),
        "spearman": spearman(a, b),
        "top_k_overlap": len(top_a & top_b) / k,
        "threshold_diff": float(abs(np.sort(a)[::-1][k - 1] - np.sort(b)[::-1][k - 1])),
    }


def load_runs(directory: Path) -> list[dict[str, Any]]:
    """The run log; the thread setting is read from the task id (a worker field of the same name
    overwrote the task's value in the first log format, so the id is the reliable source)."""
    runs = [json.loads(x) for x in (directory / "runs.jsonl").read_text().splitlines()]
    for r in runs:
        r["threads"] = int(re.search(r"_t(\d+)(?:_|$)", r["id"]).group(1))
    return runs


def vectors(directory: Path, records: list[dict[str, Any]]) -> list[tuple[dict, np.ndarray]]:
    out = []
    for r in records:
        z = np.load(directory / "scores" / f"{r['id']}.npz")
        out += [(r, s) for s in z["scores"]]
    return out


def cross_config(directory: Path, runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Default threads against one thread, same seed: do scores, ranking and recall carry over?"""
    out: dict[str, Any] = {}
    firsts = {
        (r["detector"], r["group"], r["threads"]): r
        for r in runs
        if r["probe"] == "repro" and not r.get("seed_all") and r["replicate"] == 0
    }
    for (detector, group, threads), many in sorted(firsts.items()):
        if threads != 0 or (detector, group, 1) not in firsts:
            continue
        one = firsts[(detector, group, 1)]
        a = np.load(directory / "scores" / f"{many['id']}.npz")["scores"][0]
        b = np.load(directory / "scores" / f"{one['id']}.npz")["scores"][0]
        out[f"{detector}|{group}"] = {
            **compare(a, b, many["k"]),
            "recall_default_threads": many["fits"][0]["recall_at_k"],
            "recall_one_thread": one["fits"][0]["recall_at_k"],
        }
    return out


def analyse(directory: Path) -> dict[str, Any]:
    runs = [r for r in load_runs(directory) if r["status"] == "ok"]
    report: dict[str, Any] = {"runs": len(runs), "failed": 0}
    report["failed"] = sum(r["status"] != "ok" for r in load_runs(directory))
    repro: dict[str, Any] = {}
    cells = sorted(
        {
            (r["detector"], r["group"], r["threads"], bool(r.get("seed_all")))
            for r in runs
            if r["probe"] == "repro"
        }
    )
    for detector, group, threads, seeded in cells:
        mine = [
            r
            for r in runs
            if r["probe"] == "repro"
            and (r["detector"], r["group"], r["threads"], bool(r.get("seed_all")))
            == (detector, group, threads, seeded)
        ]
        vecs = vectors(directory, mine)
        k = mine[0]["k"]
        pairs = [compare(a[1], b[1], k) for a, b in itertools.combinations(vecs, 2)]
        mode = (
            "threads1" if threads else "default_threads",
            "seeded_all" if seeded else "library_seed",
        )
        key = f"{detector}|{mode[0]}|{mode[1]}"
        entry = repro.setdefault(
            key, {"pairs": 0, "identical_pairs": 0, "tables": {}, "_recalls": []}
        )
        entry["pairs"] += len(pairs)
        entry["identical_pairs"] += sum(p["identical"] for p in pairs)
        entry["tables"][group] = {
            "identical_pairs": sum(p["identical"] for p in pairs),
            "pairs": len(pairs),
            "max_abs_diff_max": max(p["max_abs_diff"] for p in pairs),
            "spearman_min": min(p["spearman"] for p in pairs),
            "top_k_overlap_min": min(p["top_k_overlap"] for p in pairs),
            "threshold_diff_max": max(p["threshold_diff"] for p in pairs),
            "recall_range": [
                min(f["recall_at_k"] for r in mine for f in r["fits"]),
                max(f["recall_at_k"] for r in mine for f in r["fits"]),
            ],
        }
    report["repro"] = repro
    report["cross_config"] = cross_config(directory, runs)
    seeds: dict[str, Any] = {}
    for detector, group in sorted(
        {(r["detector"], r["group"]) for r in runs if r["probe"] == "seeds"}
    ):
        mine = [
            r
            for r in runs
            if r["probe"] == "seeds" and (r["detector"], r["group"]) == (detector, group)
        ]
        vecs = vectors(directory, mine)
        k = mine[0]["k"]
        pairs = [compare(a[1], b[1], k) for a, b in itertools.combinations(vecs, 2)]
        fits = [f for r in mine for f in r["fits"]]
        seeds[f"{detector}|{group}"] = {
            "seeds": len(mine),
            "recall": [round(f["recall_at_k"], 4) for f in fits],
            "auc": [round(f["auc"], 4) if f["auc"] is not None else None for f in fits],
            "median_pairwise_spearman": float(np.median([p["spearman"] for p in pairs])),
            "median_top_k_overlap": float(np.median([p["top_k_overlap"] for p in pairs])),
            "max_threshold_diff": max(p["threshold_diff"] for p in pairs),
        }
    report["seeds"] = seeds
    sweep: dict[str, Any] = {}
    for detector, group in sorted(
        {(r["detector"], r["group"]) for r in runs if r["probe"] == "sweep"}
    ):
        mine = sorted(
            (
                r
                for r in runs
                if r["probe"] == "sweep" and (r["detector"], r["group"]) == (detector, group)
            ),
            key=lambda r: r["epoch_factor"],
        )
        vecs = dict(
            zip(
                [r["epoch_factor"] for r in mine],
                [v for _, v in vectors(directory, mine)],
                strict=True,
            )
        )
        base = vecs.get(1.0)
        sweep[f"{detector}|{group}"] = {
            str(r["epoch_factor"]): {
                "recall": round(r["fits"][0]["recall_at_k"], 4),
                "auc": round(r["fits"][0]["auc"], 4) if r["fits"][0]["auc"] is not None else None,
                "fit_seconds": r["fits"][0]["fit_seconds"],
                "spearman_to_default": round(spearman(vecs[r["epoch_factor"]], base), 4)
                if base is not None
                else None,
            }
            for r in mine
        }
    report["sweep"] = sweep
    return report


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--worker", action="store_true")
    p.add_argument("--run", type=Path, help="output directory: run every probe task (resumable)")
    p.add_argument("--analyse", type=Path, help="run directory to summarise")
    p.add_argument("--output", type=Path)
    p.add_argument("--detector", default="")
    p.add_argument("--group", default="")
    p.add_argument("--category", default="C1")
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--fits", type=int, default=1)
    p.add_argument("--detector-seed", type=int)
    p.add_argument("--epoch-factor", type=float, default=1.0)
    p.add_argument("--seed-all", action="store_true")
    p.add_argument("--scores-out", type=Path)
    p.add_argument(
        "--evidence",
        type=Path,
        default=ROOT / "verification/evidence/confirmatory_registry_2026-12-19",
    )
    p.add_argument(
        "--views", type=Path, default=Path(os.environ.get("ETL_VIEWS", ROOT / "data/experimental"))
    )
    args = p.parse_args(argv)
    if args.worker:
        print(json.dumps(worker(args), sort_keys=True))
        return 0
    if args.run:
        return run(args.run, args.evidence, args.views)
    if args.analyse:
        report = analyse(args.analyse)
        text = json.dumps(report, indent=1, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text)
        print(text[:2000])
        return 0
    p.error("choose --worker, --run or --analyse")


if __name__ == "__main__":
    raise SystemExit(main())
