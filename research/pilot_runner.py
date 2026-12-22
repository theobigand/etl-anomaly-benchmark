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
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:  # tools/ and contracts/ live at the repository root
    sys.path.insert(0, str(_ROOT))

import pilot_analysis as pa  # noqa: E402
import protocol_engine as pe  # noqa: E402
import unit_executor as ex  # noqa: E402

from contracts.resources import GIB, ResourceBudget  # noqa: E402
from tools import resource_guard, scratch  # noqa: E402
from tools.settings import load  # noqa: E402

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
_LOG_LOCK = threading.Lock()


@dataclass(frozen=True)
class Limits:
    """Resource controls of a run: admission budget, scratch base and scratch retention."""

    budget: ResourceBudget
    scratch_base: Path | None = None
    keep_on_success: bool = False
    keep_on_failure: bool = True


def default_limits(root: Path = _ROOT, env: str | None = None) -> Limits:
    """The layered settings of ``config/`` (defaults, environment file, process environment)."""
    settings = load(root, env)
    return Limits(
        settings.resources,
        Path(settings.scratch_dir) if settings.scratch_dir else None,
        settings.keep_scratch_on_success,
        settings.keep_scratch_on_failure,
    )


def worker_count(spec: str, budget: ResourceBudget, ram: int | None, cpus: int) -> int:
    """Workers for ``--workers``: a fixed positive number, or ``auto`` from the resource budget."""
    if spec == "auto":
        workers = budget.workers_for(ram, cpus)
        if workers == 0:
            raise RuntimeError("not enough available memory to start a worker; nothing was run")
        return workers
    if not spec.isdigit() or int(spec) < 1:
        raise ValueError(f"--workers must be 'auto' or a positive number, got {spec!r}")
    return int(spec)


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
    limits: Limits | None = None,
) -> dict[str, Any]:
    """Execute one configuration in a bounded subprocess; always log the attempt.

    The subprocess gets its own scratch directory as ``TMPDIR`` and is stopped with its process
    group past the timeout or the scratch budget. A run the host cannot admit (free disk or
    memory below the budget) is returned as ``deferred`` and is not an attempt: nothing is logged,
    so a later call runs it.
    """
    done = output / config.digest()[:16] / "result.json"
    if done.is_file():
        return {"status": "resumed", "digest": config.digest()}
    limits = limits or default_limits()
    budget = limits.budget
    output.mkdir(parents=True, exist_ok=True)
    verdict = resource_guard.evaluate(
        shutil.disk_usage(output).free,
        resource_guard.available_ram(),
        budget.min_free_disk_gb,
        budget.min_available_ram_gb,
    )
    if not verdict.ok:
        return {"status": "deferred", "digest": config.digest(), "reasons": verdict.reasons}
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
    if config.fit_cap:
        cmd += ["--fit-cap", str(config.fit_cap)]
    if config.representation != "typed":
        cmd += ["--representation", config.representation]
    if config.rule_set != "train_constraints":
        cmd += ["--rule-set", config.rule_set]
    for name, default in ex.FACTOR_DEFAULTS:
        if getattr(config, name) != default:
            cmd += [f"--{name.replace('_', '-')}", str(getattr(config, name))]
    entry: dict[str, Any] = {
        "digest": config.digest(),
        "config": json.loads(json.dumps(config.__dict__)),
    }
    area = scratch.create(limits.scratch_base, config.digest()[:16])
    with tempfile.TemporaryFile("w+") as errors:
        outcome = scratch.run_bounded(
            cmd,
            area,
            int(budget.scratch_budget_gb * GIB),
            limits.keep_on_success,
            limits.keep_on_failure,
            stdout=subprocess.DEVNULL,
            stderr=errors,
            timeout_seconds=timeout,
            stop_on_interrupt=True,
        )
        errors.seek(0)
        stderr = errors.read()
    if outcome.timed_out:
        entry["status"] = "timeout"
    else:
        entry["status"] = "completed" if outcome.returncode == 0 else "failed"
        entry["returncode"] = outcome.returncode
        entry["stderr"] = stderr.strip()[-400:]
    if outcome.over_budget:
        entry["resource"] = "scratch_over_budget"
    entry["peak_scratch_bytes"] = outcome.peak_bytes
    if outcome.kept:
        entry["scratch_kept"] = str(outcome.scratch)
    with _LOG_LOCK, log.open("a") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


def run_rows(
    rows: list[dict[str, Any]], run: Callable[[dict[str, Any]], dict[str, Any]], workers: int
) -> Counter[str]:
    """Run the schedule rows with bounded concurrency; return the count of each status.

    An interrupt or an error stops submitting new runs, lets the running ones finish and re-raises.
    """
    counts: Counter[str] = Counter()
    pool = ThreadPoolExecutor(max_workers=workers)
    futures = [pool.submit(run, row) for row in rows]
    try:
        for future in futures:
            counts[future.result()["status"]] += 1
    except BaseException:
        for future in futures:
            future.cancel()
        raise
    finally:
        pool.shutdown(wait=True)
    return counts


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
    parser.add_argument("--workers", default="1", help="parallel runs: a number or 'auto'")
    parser.add_argument("--env", help="settings environment (config/environments)")
    args = parser.parse_args(argv)
    panel = json.loads(args.panel.read_text())
    ledger = json.loads((args.evidence / "utilization_ledger.json").read_text())["groups"]
    rows = schedule(panel["groups"], ledger, args.seed)
    if args.only:
        rows = select(rows, json.loads(args.only.read_text()))
    limits = default_limits(env=args.env)
    workers = worker_count(
        args.workers, limits.budget, resource_guard.available_ram(), os.cpu_count() or 1
    )
    args.output.mkdir(parents=True, exist_ok=True)
    write_manifest(args.output, panel, args.seed, _head())
    log = args.output / "attempts.jsonl"
    counts = run_rows(
        rows[: args.limit] if args.limit else rows,
        lambda row: run_one(
            config_for(row),
            args.output,
            args.evidence,
            args.views,
            log,
            args.timeout,
            limits=limits,
        ),  # fmt: skip
        workers,
    )
    print(json.dumps({"scheduled": len(rows), **counts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
