"""The per-detector summary of the neural study on a constructed result folder."""

from __future__ import annotations

import json

from tools import neural_study_summary as ns


def write(folder, name, detector, recall, converged=None, status="completed"):
    config = {"detector": detector, "operator": "shift", "severity": 2}
    attempt = {"digest": name, "status": status, "config": config}
    (folder / "attempts.jsonl").open("a").write(json.dumps(attempt) + "\n")
    if status != "completed":
        return
    settings = {} if converged is None else {"converged": converged}
    run = {
        "config": config, "recall_at_k": recall, "runtime": {"seconds": recall * 10},
        "detector_audit": {"non_finite_scores": 1, "settings": settings},
    }  # fmt: skip
    (folder / name).mkdir()
    (folder / name / "result.json").write_text(json.dumps(run))


def test_summary_counts_recall_flags_and_incomplete_attempts(tmp_path):
    write(tmp_path, "a", "vae", 0.2)
    write(tmp_path, "b", "vae", 0.4)
    write(tmp_path, "c", "autoencoder", 0.5, converged=True)
    write(tmp_path, "d", "autoencoder", 0.1, converged=False)
    write(tmp_path, "e", "lunar", 0.0, status="timeout")
    out = ns.summarise(tmp_path)
    assert out["recall_mean_by_detector_and_arm"]["vae"] == {"shift:2.0": [0.3, 2]}
    assert out["convergence_flag"] == {"autoencoder": [1, 2]}
    assert out["not_completed_attempts"] == {"timeout": 1} and out["attempts_in_logs"] == 5
    assert out["median_seconds"]["vae"] == 3.0 and out["max_seconds"]["vae"] == 4.0
    assert out["non_finite_scores"] == {"autoencoder": 2, "vae": 2}
