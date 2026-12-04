"""Exploratory campaign analysis: contrasts per arm, severity curves, rule/ML complementarity.

The unit of inference is the provenance cluster. Arms (protocol, operator, severity, preprocessing)
are analysed separately; nothing is pooled across operators.
"""

from __future__ import annotations

import argparse
import itertools
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pilot_analysis as pa

ArmKey = tuple[str, str, float, str]


def arm_of(run: dict[str, Any]) -> ArmKey:
    c = run["config"]
    return (
        c["protocol"],
        c.get("operator", "registered"),
        float(c.get("severity", 0.0)),
        c.get("preprocessing", "pooled"),
    )


def _by_arm(runs: list[dict[str, Any]]) -> dict[ArmKey, list[dict[str, Any]]]:
    grouped: dict[ArmKey, list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[arm_of(run)].append(run)
    return grouped


def arm_reports(
    runs: list[dict[str, Any]],
    cluster_of: dict[str, str],
    curator_of: dict[str, str],
    seed: int,
) -> dict[ArmKey, dict[str, Any]]:
    """Per arm: cluster differences (rule - ML), the registered inference and a fixed-ML-membership check."""
    out: dict[ArmKey, dict[str, Any]] = {}
    for arm, members in sorted(_by_arm(runs).items()):
        parts = pa.participations(members)
        diffs = pa.cluster_differences(parts, cluster_of, protocols=(arm[0],))
        fixed = pa.fixed_membership_differences(members, parts, cluster_of, protocols=(arm[0],))
        enough = len(diffs) >= 3
        out[arm] = {
            "n_clusters": len(diffs),
            "differences": diffs,
            "analysis": pa.analyse(diffs, curator_of, seed) if enough else None,
            "fixed_members": fixed["members"],
            "fixed_differences": fixed["differences"],
        }
    return out


Curve = dict[tuple[str, str, str], dict[str, dict[float, float]]]


def severity_curve(runs: list[dict[str, Any]]) -> Curve:
    """Mean recall of each detector per severity, within (protocol, operator, preprocessing)."""
    cells: dict[tuple[str, str, str], dict[str, dict[float, list[float]]]] = {}
    for run in runs:
        protocol, operator, severity, pre = arm_of(run)
        detector = run["config"]["detector"]
        cells.setdefault((protocol, operator, pre), {}).setdefault(detector, {}).setdefault(
            severity, []
        ).append(run["recall_at_k"])
    return {
        key: {
            d: {s: float(np.mean(v)) for s, v in sorted(by.items())}
            for d, by in sorted(det.items())
        }
        for key, det in cells.items()
    }


def complementarity(runs: list[dict[str, Any]]) -> dict[tuple[Any, ...], dict[str, float]]:
    """Share of positives found by rules only, ML only, both or neither, over all rule x ML pairs.

    Computed per participation and arm from the alert sets (equal budget k for every detector).
    """
    cells: dict[tuple[Any, ...], dict[str, set[str]]] = defaultdict(dict)
    truth: dict[tuple[Any, ...], set[str]] = {}
    for run in runs:
        c = run["config"]
        key = (c["groups"][0], *arm_of(run))
        cells[key][c["detector"]] = set(run["alerts"]) & set(run["truth"])
        truth[key] = set(run["truth"])
    out = {}
    for key, found in cells.items():
        rules = [d for d in pa.RULE_FAMILY[key[1]] if d in found]
        mls = [d for d in pa.ML_FAMILY if d in found]
        if not rules or not mls or not truth[key]:
            continue
        positives = len(truth[key])
        tally = dict.fromkeys(("rule_only", "ml_only", "both", "neither"), 0.0)
        for r, m in itertools.product(rules, mls):
            both = len(found[r] & found[m])
            tally["both"] += both
            tally["rule_only"] += len(found[r] - found[m])
            tally["ml_only"] += len(found[m] - found[r])
            tally["neither"] += positives - len(found[r] | found[m])
        pairs = len(rules) * len(mls)
        out[key] = {name: value / (pairs * positives) for name, value in tally.items()}
    return out


def load_runs(directory: Path) -> list[dict[str, Any]]:
    runs = []
    for result in sorted(directory.glob("*/result.json")):
        record = json.loads(result.read_text())
        if record.get("status") != "completed":
            continue
        detail = json.loads((result.parent / "ground_truth.json").read_text())
        record["alerts"], record["truth"] = detail["alerts"], detail["truth"]
        runs.append(record)
    return runs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    args = parser.parse_args(argv)
    mapping = json.loads(args.mapping.read_text())
    runs = load_runs(args.runs)
    arms = arm_reports(runs, mapping["clusters"], mapping["curators"], args.seed)
    comp = complementarity(runs)
    by_arm: dict[ArmKey, list[dict[str, float]]] = defaultdict(list)
    for key, shares in comp.items():
        by_arm[key[1:]].append(shares)
    report = {
        "evidence_class": "exploratory_not_confirmatory",
        "completed_runs": len(runs),
        "arms": {
            "|".join(map(str, arm)): {k: v for k, v in body.items()} for arm, body in arms.items()
        },
        "severity_curve": {"|".join(key): by for key, by in severity_curve(runs).items()},
        "complementarity_mean_by_arm": {
            "|".join(map(str, arm)): {
                name: float(np.mean([s[name] for s in shares])) for name in shares[0]
            }
            for arm, shares in by_arm.items()
        },
    }
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True, default=float) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
