"""Schedule and run the unit-level pilot (verification/pilot_protocol_v1.md).

One run per (group, protocol, detector). Every detector of a participation shares one seed derived
from the owner seed, so injected data are identical and detectors are paired. Each run gets an
authorization bound to its configuration digest and executes in its own subprocess with a timeout
(memory isolation on the 16 GB machine); every attempt is appended to a log, including failures.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pilot_analysis as pa
import protocol_engine as pe
import unit_executor as ex

ML_FAMILY = pa.ML_FAMILY
STUDY = "unit-pilot-2026-12-04"
REGISTERED_TIMEOUT = 900  # pilot_protocol_v1.md section 6
PROTOCOL_CATEGORIES = {
    "P-TAB": ("C1", "C2a", "C2b", "C4"),
    "P-TS": ("C3",),
    "P-SEQ": ("C4",),
    "P-REL": ("C5",),
    "P-NEST": ("C6",),
}
ORDER = ("P-TAB", "P-TS", "P-SEQ", "P-REL", "P-NEST")


def derive_seed(owner_seed: int, group: str, protocol: str) -> int:
    """Participation seed: first 8 hex digits of SHA-256('owner_seed:group:protocol')."""
    if not group or not protocol:
        raise ValueError("group and protocol are required")
    digest = hashlib.sha256(f"{owner_seed}:{group}:{protocol}".encode()).hexdigest()
    return int(digest[:8], 16)


def _category(categories: list[str], protocol: str) -> str:
    for category in PROTOCOL_CATEGORIES[protocol]:
        if category in categories:
            return category
    return sorted(categories)[0]


def schedule(
    groups: list[str], ledger: dict[str, Any], seed: int = 207645263
) -> list[dict[str, Any]]:
    rows = []
    for group in sorted(groups):
        entry = ledger[group]
        for protocol in sorted(entry["protocols"], key=ORDER.index):
            category = _category(entry["categories"], protocol)
            member_seed = derive_seed(seed, group, protocol)
            detectors = (*pa.RULE_FAMILY[protocol], *ML_FAMILY)
            rows += [
                {
                    "group": group,
                    "category": category,
                    "protocol": protocol,
                    "detector": d,
                    "seed": member_seed,
                }
                for d in detectors
            ]
    return sorted(
        rows,
        key=lambda r: (
            ORDER.index(r["protocol"]) > 1,
            r["group"],
            ORDER.index(r["protocol"]),
            r["detector"],
        ),
    )


def select(rows: list[dict[str, Any]], pairs: list[list[str]]) -> list[dict[str, Any]]:
    """Schedule rows of the listed (group, protocol) participations only."""
    wanted = {tuple(pair) for pair in pairs}
    return [r for r in rows if (r["group"], r["protocol"]) in wanted]


def config_for(row: dict[str, Any], study: str = STUDY) -> ex.ExecutionConfig:
    return ex.ExecutionConfig(
        protocol=row["protocol"],
        detector=row["detector"],
        mode="real",
        purpose="pilot",
        study=study,
        seed=row["seed"],
        faults=0,
        budget=ex.REAL_BUDGET,
        groups=(row["group"],),
        category=row["category"],
    )


def write_authorization(directory: Path, config: ex.ExecutionConfig) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    record = {
        "protocol": config.protocol,
        "unit": pe.PROTOCOL_UNITS[config.protocol],
        "groups": list(config.groups),
        "study": config.study,
        "purpose": config.purpose,
        "detectors": [config.detector],
        "config_sha256": config.digest(),
    }
    path = directory / f"{config.digest()[:16]}.json"
    path.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return path


def run_one(
    config: ex.ExecutionConfig,
    output: Path,
    evidence: Path,
    views: Path,
    log: Path,
    timeout: int = REGISTERED_TIMEOUT,
    auth_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute one configuration in a subprocess; always log the attempt."""
    done = output / config.digest()[:16] / "result.json"
    if done.is_file():
        return {"status": "resumed", "digest": config.digest()}
    auth = write_authorization(auth_dir or output / "authorizations", config)
    cmd = [
        sys.executable,
        str(Path(__file__).with_name("unit_executor.py")),
        "--mode", "real", "--purpose", config.purpose, "--study", config.study,
        "--protocol", config.protocol, "--detector", config.detector,
        "--seed", str(config.seed), "--faults", "0", "--budget", str(config.budget),
        "--groups", *config.groups, "--category", config.category,
        "--output", str(output), "--authorization", str(auth),
        "--evidence", str(evidence), "--views", str(views),
    ]  # fmt: skip
    if (config.operator, config.severity, config.preprocessing) != ("registered", 0.0, "pooled"):
        cmd += [
            "--operator", config.operator, "--severity", str(config.severity),
            "--preprocessing", config.preprocessing,
        ]  # fmt: skip
    if config.profile != "registered":
        cmd += ["--profile", config.profile]
    entry: dict[str, Any] = {
        "digest": config.digest(),
        "config": json.loads(json.dumps(config.__dict__)),
    }
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        entry["status"] = "completed" if proc.returncode == 0 else "failed"
        entry["returncode"] = proc.returncode
        entry["stderr"] = proc.stderr.strip()[-400:]
    except subprocess.TimeoutExpired:
        entry["status"] = "timeout"
    with log.open("a") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def write_manifest(output: Path, panel: dict[str, Any], seed: int, commit: str) -> Path:
    """Run manifest: code commit, owner seed and panel digest, written once and never replaced."""
    path = output / "manifest.json"
    if not path.exists():
        record = {
            "commit": commit,
            "owner_seed": seed,
            "panel_sha256": panel["panel_sha256"],
            "study": STUDY,
            "groups": panel["groups"],
        }
        path.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return path


def _head() -> str:
    out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    return out.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=207645263)
    parser.add_argument("--timeout", type=int, default=REGISTERED_TIMEOUT)
    parser.add_argument("--only", type=Path, help="JSON list of [group, protocol] pairs")
    parser.add_argument("--limit", type=int, default=0, help="stop after N runs (0 = all)")
    args = parser.parse_args(argv)
    panel = json.loads(args.panel.read_text())
    ledger = json.loads((args.evidence / "utilization_ledger.json").read_text())["groups"]
    rows = schedule(panel["groups"], ledger, args.seed)
    if args.only:
        rows = select(rows, json.loads(args.only.read_text()))
    args.output.mkdir(parents=True, exist_ok=True)
    write_manifest(args.output, panel, args.seed, _head())
    log = args.output / "attempts.jsonl"
    counts: dict[str, int] = {}
    for n, row in enumerate(rows):
        if args.limit and n >= args.limit:
            break
        outcome = run_one(
            config_for(row), args.output, args.evidence, args.views, log, args.timeout
        )
        counts[outcome["status"]] = counts.get(outcome["status"], 0) + 1
    print(json.dumps({"scheduled": len(rows), **counts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
