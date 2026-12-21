"""Comparison and summary functions of the neural reliability probes (no model is trained)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import neural_reliability as nr  # noqa: E402


def test_identical_and_shifted_scores_are_told_apart():
    a = np.arange(100, dtype=float)
    same = nr.compare(a, a.copy(), 10)
    assert same["identical"] and same["max_abs_diff"] == 0 and same["top_k_overlap"] == 1.0
    noisy = nr.compare(a, a + np.where(np.arange(100) % 2, 1e-6, -1e-6), 10)
    assert not noisy["identical"] and 0 < noisy["max_abs_diff"] < 1e-5 and noisy["spearman"] > 0.99
    reversed_ = nr.compare(a, -a, 10)
    assert reversed_["top_k_overlap"] == 0.0 and reversed_["spearman"] < -0.999


def test_every_task_has_a_unique_identifier_and_the_planned_size():
    tasks = nr.tasks()
    assert len({nr.task_id(t) for t in tasks}) == len(tasks)
    probes = {p: sum(t["probe"] == p for t in tasks) for p in ("repro", "seeds", "sweep")}
    assert probes == {"repro": 6 * 3 * 4 + 3 * 4, "seeds": 4 * 3 * 5, "sweep": 2 * 3 * 4}


def test_analyse_summarises_a_run_directory(tmp_path):
    rng = np.random.default_rng(0)
    base = rng.normal(size=60)
    runs = []
    for i, scores in enumerate([base, base, base + 1e-7 * rng.normal(size=60)]):
        ident = f"repro_deep_svdd_g_t1_r{i}"
        (tmp_path / "scores").mkdir(exist_ok=True)
        np.savez(
            tmp_path / "scores" / f"{ident}.npz",
            scores=np.array([scores]),
            labels=np.zeros(60),
            k=6,
        )
        fit = {"recall_at_k": 0.5, "auc": 0.9, "threshold": 1.0, "fit_seconds": 1.0}
        runs.append({"id": ident, "probe": "repro", "detector": "deep_svdd", "group": "g",
                     "threads": 1,
                "replicate": i, "status": "ok", "k": 6, "fits": [fit]})  # fmt: skip
    (tmp_path / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs))
    out = nr.analyse(tmp_path)
    entry = out["repro"]["deep_svdd|threads1|library_seed"]
    assert entry["pairs"] == 3 and entry["identical_pairs"] == 1 and out["failed"] == 0
    assert entry["tables"]["g"]["max_abs_diff_max"] < 1e-5
