"""Operational performance of campaign runs: runtime, peak memory, censoring, cost versus detection.

Reads the attempt log and result artifacts of one or more studies. Only completed runs carry a
measurement; timed-out and failed runs are counted and never assigned a zero. Timeouts are
right-censored at the registered limit, so any statistic that includes them is a lower bound and is
labelled as such. Measurements come from one machine and do not support production-scale claims.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pilot_analysis as pa
from scipy import stats

SIZE_EDGES = (1_000, 10_000, 100_000)
LIMITATIONS = (
    "Measurements come from a single laptop under serial execution; they do not support "
    "production-scale performance claims.",
    "Timeouts are right-censored at the registered limit; statistics that include them are "
    "lower bounds.",
    "Failed runs carry no measurement and are counted separately, never as zero cost.",
    "Cost is the detector run as executed (injection, fitting and scoring together); shared "
    "preparation is not separately instrumented.",
)


def _family(protocol: str, detector: str) -> str:
    return "rule" if detector in pa.RULE_FAMILY.get(protocol, ()) else "ml"


def _size_bucket(units: int | None) -> str | None:
    if units is None:
        return None
    for edge in SIZE_EDGES:
        if units < edge:
            return f"<{edge}"
    return f">={SIZE_EDGES[-1]}"


def _reason(attempt: dict[str, Any]) -> str | None:
    if attempt["status"] == "completed":
        return None
    if attempt["status"] == "timeout":
        return "timeout"
    lines = [x for x in (attempt.get("stderr") or "").splitlines() if x.strip()]
    if lines:
        return lines[-1].strip()[:120]
    code = attempt.get("returncode")
    return f"signal {-code}" if isinstance(code, int) and code < 0 else f"exit {code}"


def _config_key(config: dict[str, Any]) -> str:
    return json.dumps(config, sort_keys=True)


def load_study(directory: Path, study: str) -> list[dict[str, Any]]:
    """One row per digest, taken from the last attempt (a later retry supersedes a crash)."""
    last: dict[str, dict[str, Any]] = {}
    for line in (directory / "attempts.jsonl").read_text().splitlines():
        if line.strip():
            attempt = json.loads(line)
            last[attempt["digest"]] = attempt
    results = {}
    for path in directory.glob("*/result.json"):
        record = json.loads(path.read_text())
        results[_config_key(record["config"])] = record
    rows = []
    for digest, attempt in last.items():
        config = attempt["config"]
        row = {
            "study": study,
            "digest": digest,
            "status": attempt["status"],
            "returncode": attempt.get("returncode"),
            "reason": _reason(attempt),
            "protocol": config["protocol"],
            "detector": config["detector"],
            "family": _family(config["protocol"], config["detector"]),
            "group": config["groups"][0],
            "operator": config["operator"],
            "severity": config["severity"],
            "units_scored": None,
            "recall_at_k": None,
            "seconds": None,
            "peak_rss_mb": None,
        }
        if attempt["status"] == "completed":
            result = results.get(_config_key(config))
            if result is None:
                row["status"] = "missing_artifact"
            else:
                row.update(
                    units_scored=result["units_scored"],
                    recall_at_k=result["recall_at_k"],
                    seconds=result["runtime"]["seconds"],
                    peak_rss_mb=result["runtime"]["peak_rss_mb"],
                )
        row["size_bucket"] = _size_bucket(row["units_scored"])
        rows.append(row)
    return rows


def _distribution(values: list[float]) -> dict[str, float] | None:
    if not values:
        return None
    array = np.asarray(values, dtype=float)
    q25, median, q75 = np.quantile(array, [0.25, 0.5, 0.75])
    return {
        "median": float(median),
        "q25": float(q25),
        "q75": float(q75),
        "iqr": float(q75 - q25),
        "min": float(array.min()),
        "max": float(array.max()),
    }


def summarise(
    rows: list[dict[str, Any]], dims: tuple[str, ...], *, timeout: float
) -> dict[str, Any]:
    cells: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        cells.setdefault("|".join(str(row[d]) for d in dims), []).append(row)
    out = {}
    for key, members in sorted(cells.items()):
        done = [r for r in members if r["status"] == "completed"]
        timeouts = [r for r in members if r["status"] == "timeout"]
        failed = [r for r in members if r["status"] not in ("completed", "timeout")]
        bounded = [r["seconds"] for r in done] + [timeout] * len(timeouts)
        out[key] = {
            "n_attempts": len(members),
            "n_completed": len(done),
            "n_timeout": len(timeouts),
            "n_failed": len(failed),
            "timeout_fraction": len(timeouts) / len(members),
            "success_fraction": len(done) / len(members),
            "seconds": _distribution([r["seconds"] for r in done]),
            "peak_rss_mb": _distribution([r["peak_rss_mb"] for r in done]),
            "seconds_lower_bound": {**_distribution(bounded), "censored_n": len(timeouts)},
            "median_recall": float(np.median([r["recall_at_k"] for r in done])) if done else None,
        }
    return out


def scaling(rows: list[dict[str, Any]]) -> dict[str, Any]:
    done = [r for r in rows if r["status"] == "completed"]
    if len(done) < 3 or len({r["units_scored"] for r in done}) < 2:
        return {"n": len(done), "spearman": None, "p": None}
    result = stats.spearmanr([r["units_scored"] for r in done], [r["seconds"] for r in done])
    return {"n": len(done), "spearman": float(result.statistic), "p": float(result.pvalue)}


def pareto_front(cells: dict[str, dict[str, float]]) -> list[str]:
    """Names not dominated in (lower median seconds, higher median recall), cheapest first."""
    ordered = sorted(
        cells, key=lambda name: (cells[name]["median_seconds"], -cells[name]["median_recall"])
    )
    front: list[str] = []
    best = -np.inf
    for name in ordered:
        recall = cells[name]["median_recall"]
        if recall > best:
            front.append(name)
            best = recall
    return front


def _failure_reasons(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for row in rows:
        if row["reason"]:
            reasons = out.setdefault(row["study"], {})
            reasons[row["reason"]] = reasons.get(row["reason"], 0) + 1
    return out


def report(rows: list[dict[str, Any]], *, timeout: float, environment: str) -> dict[str, Any]:
    by_pd = summarise(rows, ("protocol", "detector"), timeout=timeout)
    fronts = {}
    for protocol in sorted({r["protocol"] for r in rows}):
        cells = {}
        for detector in sorted({r["detector"] for r in rows if r["protocol"] == protocol}):
            cell = by_pd[f"{protocol}|{detector}"]
            if cell["seconds"] is not None:
                cells[detector] = {
                    "median_seconds": cell["seconds"]["median"],
                    "median_recall": cell["median_recall"],
                }
        fronts[protocol] = pareto_front(cells)
    return {
        "environment": environment,
        "timeout_seconds": timeout,
        "limitations": list(LIMITATIONS),
        "attempts": len(rows),
        "by_study": summarise(rows, ("study",), timeout=timeout),
        "by_study_detector": summarise(rows, ("study", "detector"), timeout=timeout),
        "failure_reasons": _failure_reasons(rows),
        "by_detector": summarise(rows, ("detector",), timeout=timeout),
        "by_family": summarise(rows, ("family",), timeout=timeout),
        "by_protocol": summarise(rows, ("protocol",), timeout=timeout),
        "by_protocol_detector": by_pd,
        "by_operator": summarise(rows, ("protocol", "operator"), timeout=timeout),
        "by_severity": summarise(rows, ("protocol", "operator", "severity"), timeout=timeout),
        "by_size": summarise(
            [r for r in rows if r["size_bucket"]], ("size_bucket",), timeout=timeout
        ),
        "scaling_by_detector": {
            d: scaling([r for r in rows if r["detector"] == d])
            for d in sorted({r["detector"] for r in rows})
        },
        "pareto_front_by_protocol": fronts,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", action="append", required=True, metavar="NAME=DIR")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument("--environment", required=True)
    args = parser.parse_args(argv)
    rows = []
    for spec in args.study:
        name, _, directory = spec.partition("=")
        rows += load_study(Path(directory), name)
    args.output.write_text(
        json.dumps(
            report(rows, timeout=args.timeout, environment=args.environment),
            indent=1,
            sort_keys=True,
        )
        + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
