"""Per-detector summary of the neural exploratory study (registration, item 5).

Recall by arm, convergence flags, non-finite scores, run time and attempts that did not complete.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from typing import Any


def arm_of(config: dict[str, Any]) -> str:
    return f"{config['operator']}:{float(config['severity'])}"


def summarise(directory: Path) -> dict[str, Any]:
    recall: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    seconds: dict[str, list[float]] = defaultdict(list)
    flags: dict[str, list[bool]] = defaultdict(list)
    non_finite: dict[str, int] = defaultdict(int)
    for result in sorted(directory.glob("*/result.json")):
        run = json.loads(result.read_text())
        name = run["config"]["detector"]
        recall[name][arm_of(run["config"])].append(float(run["recall_at_k"]))
        seconds[name].append(run["runtime"]["seconds"])
        audit = run.get("detector_audit") or {}
        non_finite[name] += int(audit.get("non_finite_scores", 0))
        if "converged" in (audit.get("settings") or {}):
            flags[name].append(bool(audit["settings"]["converged"]))
    last: dict[str, str] = {}
    for log in sorted(directory.glob("attempts*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            last[entry["digest"]] = entry["status"]
    missing = defaultdict(int)
    for status in last.values():
        if status != "completed":
            missing[status] += 1
    return {
        "recall_mean_by_detector_and_arm": {
            d: {a: [round(mean(v), 4), len(v)] for a, v in sorted(arms.items())}
            for d, arms in sorted(recall.items())
        },
        "median_seconds": {d: round(median(v), 2) for d, v in sorted(seconds.items())},
        "max_seconds": {d: round(max(v), 2) for d, v in sorted(seconds.items())},
        "convergence_flag": {d: [sum(v), len(v)] for d, v in sorted(flags.items())},
        "non_finite_scores": dict(sorted(non_finite.items())),
        "not_completed_attempts": dict(missing),
        "attempts_in_logs": sum(
            len(log.read_text().splitlines()) for log in directory.glob("attempts*.jsonl")
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--neural", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = summarise(args.neural)
    args.output.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["not_completed_attempts"]), result["attempts_in_logs"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
