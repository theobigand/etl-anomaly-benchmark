"""Analysis of the exploratory small-source study (E4), as registered before its execution.

Unit of inference: the provenance cluster. Per protocol and arm: cluster-level rule-minus-ML
contrast with the existing routines, Holm over the arms of each protocol, sign agreement with
the E1 plus E3
contrast, size dependence, and the failure table. Results of the ``small_source`` profile are never
pooled with those of the registered profile; the reference is used for the sign only.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import campaign_analysis as ca
import extension_analysis as xa
import numpy as np
from scipy import stats


def failure_reason(entry: dict[str, Any]) -> str:
    """One coarse, evidence-based reason for a run that did not complete."""
    if entry["status"] == "timeout":
        return "timeout"
    text = entry.get("stderr", "")
    if "refused: below_floor" in text:
        return "refused_below_floor"
    if "choose_within" in text or "cannot select" in text:
        return "injection_not_possible"
    return "other_failure"


def latest_attempts(files: list[Path]) -> dict[str, dict[str, Any]]:
    """One entry per run digest over the attempt logs: a completed attempt wins, otherwise the
    last one read. A run completes once (its result file exists); a later failure of the same
    digest is an interrupted duplicate and stays in the log without changing the outcome."""
    latest: dict[str, dict[str, Any]] = {}
    for path in files:
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            held = latest.get(entry["digest"])
            if held is None or held["status"] != "completed":
                latest[entry["digest"]] = entry
    return latest


def attempt_table(directory: Path) -> dict[str, Any]:
    """Latest status per run digest over every attempt log of the study, by protocol and reason."""
    latest = latest_attempts(sorted(directory.glob("attempts*.jsonl")))
    by_protocol: dict[str, Counter[str]] = defaultdict(Counter)
    by_group: dict[str, Counter[str]] = defaultdict(Counter)
    for entry in latest.values():
        protocol = entry["config"]["protocol"]
        label = "completed" if entry["status"] == "completed" else failure_reason(entry)
        by_protocol[protocol][label] += 1
        by_group[entry["config"]["groups"][0]][label] += 1
    return {
        "attempted": len(latest),
        "by_protocol": {k: dict(v) for k, v in sorted(by_protocol.items())},
        "groups_without_completed_run": sorted(
            g for g, c in by_group.items() if not c["completed"]
        ),
    }


def spearman(values: dict[str, float], size: dict[str, float]) -> dict[str, float] | None:
    """Spearman correlation of the per-cluster contrast with test units (descriptive)."""
    keys = sorted(set(values) & set(size))
    if len(keys) < 4:
        return None
    rho, p = stats.spearmanr([values[k] for k in keys], [size[k] for k in keys])
    return {"rho": float(rho), "p": float(p), "n": len(keys)}


def sign_agreement(arms: dict[str, Any], reference: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Per arm present in both: sign of the E4 mean against the E1 plus E3 pooled mean."""
    out: dict[str, dict[str, Any]] = {}
    for arm, body in arms.items():
        ref = reference.get(arm)
        if body["analysis"] is None or ref is None or ref.get("pooled") is None:
            continue
        mean, old = body["analysis"]["mean"], ref["pooled"]["mean"]
        out[arm] = {"mean": mean, "reference_mean": old, "same_sign": bool(mean * old > 0)}
    return out


def test_units_by_cluster(
    runs: list[dict[str, Any]], cluster_of: dict[str, str]
) -> dict[str, float]:
    sizes: dict[str, list[float]] = defaultdict(list)
    for run in runs:
        sizes[cluster_of[run["config"]["groups"][0]]].append(run["partitions"]["test_units"])
    return {c: float(np.mean(v)) for c, v in sizes.items()}


def analyse(
    runs: list[dict[str, Any]],
    cluster_of: dict[str, str],
    curator_of: dict[str, str],
    reference: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    reports = ca.arm_reports(runs, cluster_of, curator_of, seed)
    sizes = test_units_by_cluster(runs, cluster_of)
    arms = {"|".join(map(str, arm)): body for arm, body in reports.items()}
    by_protocol: dict[str, dict[str, Any]] = {}
    for protocol in sorted({a.split("|")[0] for a in arms}):
        members = {a: b for a, b in arms.items() if a.split("|")[0] == protocol}
        entries = {
            a: (b["analysis"]["permutation_p"], b["n_clusters"])
            for a, b in members.items()
            if b["analysis"] is not None
        }
        by_protocol[protocol] = {
            "holm": xa._family(entries) if entries else None,
            "arms": {
                a: {
                    "n_clusters": b["n_clusters"],
                    "analysis": b["analysis"],
                    "size_dependence": spearman(b["differences"], sizes),
                }
                for a, b in members.items()
            },
        }
    return {
        "evidence_class": "exploratory_not_confirmatory",
        "profile": "small_source",
        "completed_runs": len(runs),
        "clusters_with_a_completed_run": len({cluster_of[r["config"]["groups"][0]] for r in runs}),
        "by_protocol": by_protocol,
        "sign_agreement_with_e1_e3": sign_agreement(arms, reference),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True, help="E3 extension report")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    args = parser.parse_args(argv)
    mapping = json.loads(args.mapping.read_text())
    reference = json.loads(args.reference.read_text())["arms"]
    runs = ca.load_runs(args.runs)
    report = analyse(runs, mapping["clusters"], mapping["curators"], reference, args.seed)
    report["attempts"] = attempt_table(args.runs)
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True, default=float) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
