"""Run a registered study spec: participations x arms x detectors (resumable).


A spec lists the participations (group, category, protocol), the arms (operator, severity and
preprocessing per protocol) and nothing else; every detector of a participation and arm shares one
seed derived from the owner seed, so injected data are identical and detectors are paired.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pilot_analysis as pa
import pilot_runner as pr
import protocol_engine as pe
import unit_executor as ex


def detectors(spec: dict[str, Any], protocol: str) -> tuple[str, ...]:
    """The detectors of a participation: the rule family and the learned family, or the spec's list.

    A spec may name its own ``detectors`` (executor names or the rule baseline); an unknown name is
    refused before anything runs."""
    if "detectors" not in spec:
        return (*pa.RULE_FAMILY[protocol], *pa.ML_FAMILY)
    known = {*ex.dr.executor_table(), ex.RULE_BASELINE}
    unknown = sorted(set(spec["detectors"]) - known)
    if unknown:
        raise ValueError(f"unknown detectors in the spec: {unknown}")
    return tuple(spec["detectors"])


def expand(spec: dict[str, Any]) -> list[dict[str, Any]]:
    seen = set()
    rows = []
    for part in spec["participations"]:
        key = (part["group"], part["protocol"])
        if key in seen:
            raise ValueError(f"duplicate participation {key}")
        seen.add(key)
        arms = [a for a in spec["arms"] if a["protocol"] == part["protocol"]]
        if not arms:
            raise ValueError(f"no arm for {part['protocol']}")
        seed = pr.derive_seed(spec["owner_seed"], part["group"], part["protocol"])
        for arm in arms:
            if arm.get("fit_cap") and arm["fit_cap"] >= part.get("train_rows", float("inf")):
                continue  # the cap does not bind here: the run would equal the uncapped one
            for detector in detectors(spec, part["protocol"]):
                if detector not in arm.get("detectors", (detector,)):
                    continue  # an arm may restrict itself to some of the spec's detectors
                rows.append(
                    {
                        **part,
                        "detector": detector,
                        "seed": seed,
                        "operator": arm["operator"],
                        "severity": float(arm["severity"]),
                        "preprocessing": arm.get("preprocessing", "pooled"),
                        **({"fit_cap": int(arm["fit_cap"])} if arm.get("fit_cap") else {}),
                        **{
                            k: arm[k]
                            for k, default in ex.FACTOR_DEFAULTS
                            if arm.get(k, default) != default
                        },
                        **(
                            {"representation": arm["representation"]}
                            if arm.get("representation", "typed") != "typed"
                            else {}
                        ),
                        **(
                            {"rule_set": arm["rule_set"]}
                            if arm.get("rule_set", "train_constraints") != "train_constraints"
                            else {}
                        ),
                    }
                )
    return rows


#: predefined outcomes of one attempt; a validator rejection is never counted as non-applicability
OUTCOMES = (
    "completed",
    "not_applicable",
    "ineffective_injection",
    "validator_rejected",
    "timeout",
    "detector_failure",
    "error",
)


def outcome_of(status: str, stderr: str = "") -> str:
    """Classify one attempt log entry; ``error`` (operator or engine defect) stays visible."""
    if status in ("completed", "timeout"):
        return status
    if "InapplicableFailure" in stderr:
        return "not_applicable"
    if "injection_effective" in stderr or "contamination_effective" in stderr:
        return "ineffective_injection"
    if "injection_validated" in stderr:
        return "validator_rejected"
    if "DetectorFailure" in stderr:
        return "detector_failure"
    return "error"


def config_for(row: dict[str, Any], spec: dict[str, Any]) -> ex.ExecutionConfig:
    return ex.ExecutionConfig(
        protocol=row["protocol"],
        detector=row["detector"],
        mode="real",
        purpose=spec["purpose"],
        study=spec["study"],
        seed=row["seed"],
        faults=0,
        budget=pe.get_profile(spec.get("profile", "registered")).budget,
        groups=(row["group"],),
        category=row["category"],
        operator=row["operator"],
        severity=row["severity"],
        preprocessing=row["preprocessing"],
        profile=spec.get("profile", "registered"),
        fit_cap=row.get("fit_cap", 0),
        representation=row.get("representation", "typed"),
        rule_set=row.get("rule_set", "train_constraints"),
        **{k: row.get(k, default) for k, default in ex.FACTOR_DEFAULTS},
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=pr.REGISTERED_TIMEOUT)
    parser.add_argument("--limit", type=int, default=0, help="stop after N runs (0 = all)")
    parser.add_argument("--protocols", nargs="*", default=[])
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--log-name", default="attempts.jsonl")
    args = parser.parse_args(argv)
    spec = json.loads(args.spec.read_text())
    rows = [r for r in expand(spec) if not args.protocols or r["protocol"] in args.protocols]
    index, count = (int(x) for x in args.shard.split("/"))
    rows = rows[index::count]
    args.output.mkdir(parents=True, exist_ok=True)
    copy = args.output / "study_spec.json"
    if not copy.exists():
        copy.write_text(json.dumps(spec, indent=1, sort_keys=True) + "\n")
    log = args.output / args.log_name
    counts: dict[str, int] = {}
    for n, row in enumerate(rows):
        if args.limit and n >= args.limit:
            break
        outcome = pr.run_one(
            config_for(row, spec), args.output, args.evidence, args.views, log, args.timeout
        )
        counts[outcome["status"]] = counts.get(outcome["status"], 0) + 1
    print(json.dumps({"scheduled": len(rows), **counts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
