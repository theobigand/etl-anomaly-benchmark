"""Run the engine comparison of ``docs/roadmap/ENGINE_PROTOCOL.md`` in containers (#332).

``child`` is one container: a cold pass and a warm pass of one engine on one input. ``run`` drives
the containers, checks that the engines agree before timing a size, applies the stop rule and
appends every attempt to ``runs.jsonl`` (resumable). ``summary`` reads that file. Synthetic data
only; engineering measurements, never detector results.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import engine_workloads as ew

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "etl-engines:latest"
PG_IMAGE = "postgres:18.7"
NETWORK = "etl-engines"
SERVER = "etl-engines-pg"
DSN = f"postgresql://postgres:throwaway@{SERVER}:5432/postgres"
LIMITS = ["--cpus", "4", "--memory", "4g", "--memory-swap", "4g"]
TIERS = (100_000, 1_000_000, 10_000_000, 100_000_000, 1_000_000_000)
REPEATS = 5
TIMEOUT_S = 300
BUDGET_S = 3600
FREE_GB = 20
PEAK = Path("/sys/fs/cgroup/memory.peak")


def peak_bytes() -> int | None:
    return int(PEAK.read_text()) if PEAK.is_file() else None


def child(name: str, family: str, data: Path, dsn: str | None) -> dict[str, Any]:
    record: dict[str, Any] = {}
    started = time.perf_counter()
    engine = ew.engine(name, data, dsn)
    record["start_s"] = time.perf_counter() - started
    digests = []
    for run in ("cold", "warm"):
        before = time.perf_counter()
        engine.load(family)
        loaded = time.perf_counter()
        rows = engine.process(family)
        done = time.perf_counter()
        digests.append(ew.digest(rows))
        record[run] = {"load_s": loaded - before, "process_s": done - loaded}
        record[f"{run}_peak_bytes"] = peak_bytes()
    engine.close()
    if digests[0] != digests[1]:
        raise ValueError("the two passes gave different results")
    record["digest"] = digests[0]
    return record


def _docker(*args: str, timeout: float | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def build_image() -> None:
    packages = "duckdb==2.0.1 pyspark==4.3.0 psycopg[binary]==3.3.9 " + " ".join(
        f"{name}=={_version(name)}" for name in ("pandas", "pyarrow", "numpy")
    )
    run = _docker(
        "build", "-t", IMAGE, "-f", str(ROOT / "platform/tools.Dockerfile"),
        "--build-arg", f"PACKAGES={packages}", "--build-arg", "JAVA=yes", str(ROOT / "platform"),
    )  # fmt: skip
    if run.returncode:
        raise RuntimeError(run.stderr[-2000:])


def _version(name: str) -> str:
    from importlib.metadata import version

    return version(name)


def server_up() -> None:
    _docker("rm", "-f", "-v", SERVER)  # -v: the server image declares a data volume
    run = _docker(
        "run", "-d", "--name", SERVER, "--network", NETWORK, *LIMITS, "--shm-size", "1g",
        "-e", "POSTGRES_PASSWORD=throwaway", PG_IMAGE, "-c", "shared_buffers=1GB",
    )  # fmt: skip
    if run.returncode:
        raise RuntimeError(run.stderr[-500:])
    for _ in range(120):
        if (
            _docker("exec", SERVER, "pg_isready", "-h", "127.0.0.1", "-U", "postgres").returncode
            == 0
        ):
            return
        time.sleep(0.5)
    raise RuntimeError("the PostgreSQL server did not start")


def attempt(name: str, family: str, data: Path) -> dict[str, Any]:
    """One container run; a failure or a timeout is a record, not an exception."""
    server = name in ("postgres", *ew.ARRANGEMENTS)
    if server:
        server_up()
    container = "etl-engines-client"
    _docker("rm", "-f", container)
    command = [
        "run", "--name", container, "--network", NETWORK if server else "none", *LIMITS,
        "--hostname", "localhost",  # Spark resolves its own name; there is no network
        "-e", "SPARK_LOCAL_IP=127.0.0.1", "--tmpfs", "/tmp:size=1g,exec",
        "-v", f"{ROOT}:/repo:ro", "-v", f"{data.resolve()}:/data:ro",
        IMAGE, "python", "/repo/research/engine_comparison.py", "child", name, family, "/data",
    ]  # fmt: skip
    if server:
        command += ["--dsn", DSN]
    started = time.perf_counter()
    try:
        done = _docker(*command, timeout=TIMEOUT_S)
        if done.returncode:
            state = _docker("inspect", "-f", "{{.State.OOMKilled}}", container).stdout.strip()
            lines = (done.stderr or done.stdout).strip().splitlines()
            record = {
                "status": "out_of_memory"
                if state == "true" or done.returncode == 137
                else "failed",
                "error": lines[-1][:300] if lines else f"exit {done.returncode}",
            }
        else:
            record = {"status": "ok", **json.loads(done.stdout.strip().splitlines()[-1])}
            if server:
                peak = _docker("exec", SERVER, "cat", str(PEAK)).stdout.strip()
                record["server_peak_bytes"] = int(peak) if peak else None
    except subprocess.TimeoutExpired:
        record = {"status": "timeout", "error": f"over {TIMEOUT_S} s"}
    finally:
        _docker("rm", "-f", container)
        if server:
            _docker("rm", "-f", "-v", SERVER)  # -v: the server image declares a data volume
    record["wall_s"] = time.perf_counter() - started
    return record


def machine_state(path: Path) -> dict[str, Any]:
    power = None  # pmset is macOS only; elsewhere the power source is unknown
    if shutil.which("pmset"):
        power = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
    return {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "load_average": [round(v, 2) for v in os.getloadavg()],
        "ac_power": None if power is None else "AC Power" in power,
        "free_gb": round(shutil.disk_usage(path).free / 1e9, 1),
    }


def next_tier_allowed(walls: Sequence[float], alive: int, free_gb: float) -> str | None:
    """Why a family stops after a tier whose attempts took ``walls`` seconds, or None."""
    if alive < 2:
        return "fewer than two engines remain"
    if 10 * sum(walls) > BUDGET_S:
        return "the next tier is predicted to exceed the time budget"
    if free_gb < FREE_GB:
        return "free disk under the guard"
    return None


def run_family(
    family: str,
    out: Path,
    seed: int,
    tiers: Sequence[int],
    repeats: int,
    execute: Callable[[str, str, Path], Mapping[str, Any]],
) -> str:
    """Time one family up the tiers until the stop rule; returns why it stopped."""
    log = out / "runs.jsonl"
    done = {}
    if log.is_file():
        for line in log.read_text().splitlines():
            r = json.loads(line)
            done[(r["family"], r["rows"], r["seed"], r["engine"], r["repeat"])] = r
    alive = list(ew.engines_of(family))
    for rows in tiers:
        data = ew.generate(out / "data", family, rows, seed)
        walls: list[float] = []
        expected: dict[str, str] = {}
        # repeat 0 is the untimed check that the engines agree before anything is timed
        for repeat in range(repeats + 1):
            for name in list(alive):
                key = (family, rows, seed, name, repeat)
                record = done.get(key)
                if record is None:
                    # checked before every attempt: one tier alone can fill the disk
                    if shutil.disk_usage(out).free / 1e9 < FREE_GB:
                        shutil.rmtree(data)
                        return f"at {rows} rows: free disk under the guard"
                    record = dict(
                        family=family, rows=rows, seed=seed, engine=name, repeat=repeat,
                        machine=machine_state(out), **execute(name, family, data),
                    )  # fmt: skip
                    with log.open("a") as handle:
                        handle.write(json.dumps(record, sort_keys=True) + "\n")
                if repeat:
                    walls.append(record["wall_s"])
                if record["status"] != "ok":
                    alive.remove(name)
                elif repeat == 0:
                    expected[name] = record["digest"]
                elif record["digest"] != expected[name]:
                    raise ValueError(f"{key}: the result changed between runs")
            if repeat == 0 and len(set(expected.values())) > 1:
                raise ValueError(f"{family} at {rows} rows: engines disagree: {expected}")
        shutil.rmtree(data)
        reason = next_tier_allowed(walls, len(alive), shutil.disk_usage(out).free / 1e9)
        if reason:
            return f"after {rows} rows: {reason}"
    return "every listed tier ran"


def summarise(lines: Sequence[str]) -> list[dict[str, Any]]:
    """Median and range per family, size and engine; failures are counted, never dropped."""
    groups: dict[tuple[str, int, int, str], list[dict[str, Any]]] = {}
    for line in lines:
        r = json.loads(line)
        groups.setdefault((r["family"], r["rows"], r["seed"], r["engine"]), []).append(r)
    out = []
    for (family, rows, seed, name), records in sorted(groups.items()):
        timed = [r for r in records if r["repeat"] and r["status"] == "ok"]
        row: dict[str, Any] = {"family": family, "rows": rows, "seed": seed, "engine": name}
        row["repeats"] = len(timed)
        row["failures"] = sorted({r["status"] for r in records if r["status"] != "ok"})
        if timed:
            values = {
                "warm_s": [r["warm"]["load_s"] + r["warm"]["process_s"] for r in timed],
                "warm_process_s": [r["warm"]["process_s"] for r in timed],
                "cold_s": [
                    r["start_s"] + r["cold"]["load_s"] + r["cold"]["process_s"] for r in timed
                ],
                "peak_mb": [
                    (r.get("server_peak_bytes") or r["warm_peak_bytes"] or 0) / 1e6 for r in timed
                ],
            }
            for key, found in values.items():
                row[key] = round(statistics.median(found), 3)
                row[f"{key}_range"] = [round(min(found), 3), round(max(found), 3)]
        out.append(row)
    return out


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("child")
    one.add_argument("engine")
    one.add_argument("family")
    one.add_argument("data", type=Path)
    one.add_argument("--dsn")
    many = commands.add_parser("run")
    many.add_argument("--out", type=Path, required=True)
    many.add_argument("--seed", type=int, default=1)
    many.add_argument("--families", nargs="*", default=list(ew.FAMILIES), choices=ew.FAMILIES)
    many.add_argument("--tiers", nargs="*", type=int, default=list(TIERS))
    many.add_argument("--repeats", type=int, default=REPEATS)
    report = commands.add_parser("summary")
    report.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    if args.command == "child":
        print(json.dumps(child(args.engine, args.family, args.data, args.dsn)))
        return 0
    if args.command == "summary":
        print(json.dumps(summarise((args.out / "runs.jsonl").read_text().splitlines()), indent=1))
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    build_image()
    _docker("network", "create", NETWORK)
    try:
        for family in args.families:
            reason = run_family(family, args.out, args.seed, args.tiers, args.repeats, attempt)
            with (args.out / "stops.jsonl").open("a") as handle:
                handle.write(
                    json.dumps({"family": family, "seed": args.seed, "stop": reason}) + "\n"
                )
            print(family, reason, flush=True)
    finally:
        _docker("network", "rm", NETWORK)
    return 0


if __name__ == "__main__":
    sys.exit(main())
