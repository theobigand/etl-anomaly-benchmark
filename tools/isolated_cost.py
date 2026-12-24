"""Run an isolated cost campaign: quiet-machine check, randomised order, one process per run.

Protocol: ``docs/roadmap/ISOLATED_COST_PROTOCOL_2026-12-21.md``. A campaign refuses to start
above the load limit (it waits, then stops), measures a fixed calibration workload before and
after every run, discards the first scheduled run of every cell as warm-up, appends one JSON
line per run (resumable) and records the machine, library versions and commit.

    python tools/isolated_cost.py --spec SPEC.json --output DIR [--limit N]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "tools" / "isolated_cost_worker.py"
PROBE = (
    "import time,numpy as np;rng=np.random.default_rng(0);a=rng.normal(size=(500,500));"
    "t=time.perf_counter();[a@a for _ in range(40)];print(time.perf_counter()-t)"
)
THREADS = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


def tasks(spec: dict) -> list[dict]:
    """Every run of the campaign in a seeded random order; the first of each cell is the warm-up."""
    rows = []
    for table in spec["tables"]:
        for cell in spec["cells"]:
            if "tables" in cell and table["group"] not in cell["tables"]:
                continue
            if "cells" in table and cell["id"] not in table["cells"]:
                continue
            if cell.get("max_train_rows") and table["train_rows"] > cell["max_train_rows"]:
                continue
            reps = cell.get("repetitions", spec["repetitions"])
            for rep in range(reps + 1):
                rows.append(
                    {
                        "table": table["group"],
                        "category": table["category"],
                        "cell": cell["id"],
                        "rep": rep,
                    }
                )
    random.Random(spec["order_seed"]).shuffle(rows)
    seen: set[tuple[str, str]] = set()
    for row in rows:
        key = (row["table"], row["cell"])
        row["warmup"] = key not in seen
        seen.add(key)
    for position, row in enumerate(rows):
        row["id"] = f"{row['table']}|{row['cell']}|{row['rep']}"
        row["order"] = position
    return rows


def load_state(where: Path = ROOT) -> dict:
    one, five, fifteen = os.getloadavg()
    free = shutil.disk_usage(where).free / 2**30
    memory = subprocess.run(["vm_stat"], capture_output=True, text=True, check=False).stdout
    pages = {
        line.split(":")[0]: int(line.split(":")[1].strip(" .\n"))
        for line in memory.splitlines()[1:]
        if ":" in line and line.split(":")[1].strip(" .\n").isdigit()
    }
    free_gb = (pages.get("Pages free", 0) + pages.get("Pages inactive", 0)) * 16384 / 2**30
    return {
        "load1": one,
        "load5": five,
        "load15": fifteen,
        "free_memory_gb": round(free_gb, 2),
        "free_disk_gb": round(free, 1),
    }


def quiet(
    state: dict, cores: int, per_core: float, min_memory_gb: float, min_disk_gb: float
) -> bool:
    return (
        state["load5"] <= per_core * cores
        and state["free_memory_gb"] >= min_memory_gb
        and state["free_disk_gb"] >= min_disk_gb
    )


def wait_until_quiet(limits: dict, cores: int, wait_minutes: float, where: Path = ROOT) -> dict:
    deadline = time.time() + 60 * wait_minutes
    while True:
        state = load_state(where)
        if quiet(
            state,
            cores,
            limits["load5_per_core"],
            limits["min_free_memory_gb"],
            limits["min_free_disk_gb"],
        ):
            return state
        if time.time() > deadline:
            raise SystemExit(f"machine not quiet enough after {wait_minutes} minutes: {state}")
        time.sleep(30)


def probe() -> float:
    out = subprocess.run(
        [sys.executable, "-c", PROBE],
        capture_output=True,
        text=True,
        env={**os.environ, **THREADS},
        check=True,
    )
    return float(out.stdout.strip())


def provenance(spec: dict, spec_digest: str) -> dict:
    def sysctl(name: str) -> str:
        return subprocess.run(
            ["sysctl", "-n", name], capture_output=True, text=True, check=False
        ).stdout.strip()

    versions = {}
    for name in ("numpy", "pandas", "scikit-learn", "torch", "pyod"):
        try:
            from importlib.metadata import version

            versions[name] = version(name)
        except Exception:  # not installed: recorded as absent
            versions[name] = None
    return {
        "spec_sha256": spec_digest,
        "commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT, check=False
        ).stdout.strip(),
        "cpu": sysctl("machdep.cpu.brand_string"),
        "cores": os.cpu_count(),
        "memory_gb": round(int(sysctl("hw.memsize") or 0) / 2**30, 1),
        "os": platform.platform(),
        "python": platform.python_version(),
        "libraries": versions,
        "threads": THREADS,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def run_task(task: dict, spec: dict, cell: dict, timeout: int) -> dict:
    command = [
        sys.executable,
        str(WORKER),
        "--group",
        task["table"],
        "--category",
        task["category"],
        "--detector",
        cell["detector"],
        "--fit-cap",
        str(cell.get("fit_cap", 0)),
        "--seed",
        str(spec["seed"]),
    ]
    if cell.get("latency"):
        command.append("--latency")
    env = {k: v for k, v in os.environ.items() if k != "ETL_TUNING_CHECKPOINT_DIR"} | THREADS
    env["OBJC_DISABLE_INITIALIZE_FORK_SAFETY"] = "YES"
    started = time.perf_counter()
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, env=env, timeout=timeout, check=False
        )
        wall = time.perf_counter() - started
        if done.returncode == 0:
            return {
                "status": "ok",
                "wall_seconds": round(wall, 3),
                "measurement": json.loads(done.stdout.strip().splitlines()[-1]),
            }
        return {
            "status": "failed",
            "wall_seconds": round(wall, 3),
            "error": done.stderr.strip().splitlines()[-1][:300]
            if done.stderr.strip()
            else "no output",
        }
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "wall_seconds": float(timeout)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--wait-minutes", type=float, default=30)
    args = parser.parse_args(argv)
    text = args.spec.read_text()
    spec = json.loads(text)
    digest = hashlib.sha256(text.encode()).hexdigest()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = args.output / "manifest.json"
    if not manifest.exists():
        manifest.write_text(json.dumps(provenance(spec, digest), indent=1, sort_keys=True) + "\n")
    elif json.loads(manifest.read_text())["spec_sha256"] != digest:
        raise SystemExit("the output directory belongs to another specification")
    log = args.output / "runs.jsonl"
    done = (
        {json.loads(line)["id"] for line in log.read_text().splitlines()} if log.exists() else set()
    )
    cells = {c["id"]: c for c in spec["cells"]}
    cores = os.cpu_count() or 1
    start_state = wait_until_quiet(spec["limits"], cores, args.wait_minutes, args.output)
    (args.output / "pre_run_state.json").write_text(json.dumps(start_state, indent=1) + "\n")
    count = 0
    for task in tasks(spec):
        if task["id"] in done:
            continue
        if args.limit and count >= args.limit:
            break
        state = wait_until_quiet(spec["limits"], cores, args.wait_minutes, args.output)
        before = probe()
        result = run_task(task, spec, cells[task["cell"]], spec["timeout_seconds"])
        after = probe()
        record = {
            **task,
            **result,
            "probe_before": round(before, 4),
            "probe_after": round(after, 4),
            "state_before": state,
            "load1_after": os.getloadavg()[0],
        }
        with log.open("a") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        count += 1
    (args.output / "post_run_state.json").write_text(
        json.dumps(load_state(args.output), indent=1) + "\n"
    )
    print(json.dumps({"recorded": count}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
