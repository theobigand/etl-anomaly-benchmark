"""Wall time and peak memory of the synthetic ELT backends (#151).

Engineering measurement on synthetic data only: it reads no benchmark view, fits no detector and
says nothing about detection performance. ``measure`` runs one command in a fresh child process
and returns its wall time and the peak resident memory of that child (``wait4`` gives the rusage
of that one child, so runs do not contaminate each other; macOS reports bytes and Linux kilobytes,
both are converted to bytes). ``run`` repeats a list of ``Spec`` entries and returns a record that
carries, for every run, the backend, the row count, the repeat, the measured values and whether
telemetry was on or off; the hardware and the configuration (platform, CPU count, memory, Python,
the versions the caller names) are written once at the top. The telemetry state is set by the
caller through the spec, never inferred.

Nothing here is a scalability claim: sizes are small synthetic tables on one development machine,
the repeat count is stated and every run is kept. A command that fails is recorded as failed with
its exit code and is left out of every statistic. The module sits outside the scientific
fingerprint (ADR-0001).
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TELEMETRY = ("on", "off")


@dataclass(frozen=True)
class Spec:
    backend: str
    rows: int
    command: tuple[str, ...]
    telemetry: str = "off"
    env: dict[str, str] = field(default_factory=dict)
    container: bool = False  # the child is a container client: its own memory is not the backend's

    def __post_init__(self) -> None:
        if self.telemetry not in TELEMETRY:
            raise ValueError(
                f"telemetry must be one of {', '.join(TELEMETRY)}; got {self.telemetry!r}"
            )
        if self.rows <= 0:
            raise ValueError("rows must be positive")


def _to_bytes(ru_maxrss: int) -> int:
    return ru_maxrss if sys.platform == "darwin" else ru_maxrss * 1024


#: Runs the command as a child of its own and reports that child's rusage. On Linux the child of a
#: big parent inherits the parent's peak resident memory, so the measuring process is a small
#: launcher and the command is its child: the figure then belongs to the command alone.
LAUNCHER = """
import json, os, subprocess, sys, time
command, env = json.loads(sys.argv[1]), json.loads(sys.argv[2])
started = time.perf_counter()
process = subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
_, status, usage = os.wait4(process.pid, 0)
print(json.dumps({"wall": time.perf_counter() - started, "maxrss": usage.ru_maxrss,
                  "exit": os.waitstatus_to_exitcode(status)}))
"""


def measure(
    command: tuple[str, ...], env: dict[str, str] | None = None, container: bool = False
) -> dict[str, Any]:
    """Run ``command`` once in a child process: wall seconds, peak resident bytes, exit code."""
    launcher = subprocess.run(
        [
            sys.executable,
            "-c",
            LAUNCHER,
            json.dumps(list(command)),
            json.dumps({**os.environ, **(env or {})}),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    reading = json.loads(launcher.stdout)
    return {
        "wall_s": round(reading["wall"], 4),
        "peak_rss_bytes": None if container else _to_bytes(reading["maxrss"]),
        "exit_code": reading["exit"],
    }


def _total_memory() -> int | None:
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        return None


def hardware(versions: dict[str, str] | None = None) -> dict[str, Any]:
    """The machine and the configuration the numbers belong to."""
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "memory_bytes": _total_memory(),
        "python": platform.python_version(),
        "versions": dict(versions or {}),
    }


def run(specs: list[Spec], repeats: int, versions: dict[str, str] | None = None) -> dict[str, Any]:
    """Run every spec ``repeats`` times, in order, and return the record with every run kept."""
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    runs = []
    for spec in specs:
        for repeat in range(1, repeats + 1):
            runs.append(
                {
                    "backend": spec.backend,
                    "rows": spec.rows,
                    "repeat": repeat,
                    "telemetry": spec.telemetry,
                    **measure(spec.command, spec.env, spec.container),
                }
            )
    return {"hardware": hardware(versions), "repeats": repeats, "runs": runs}


def summary(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Median wall time and peak memory per backend, size and telemetry state; failures left out."""
    groups: dict[tuple[str, int, str], list[dict[str, Any]]] = {}
    for item in record["runs"]:
        groups.setdefault((item["backend"], item["rows"], item["telemetry"]), []).append(item)
    out = []
    for (backend, rows, telemetry), items in sorted(groups.items()):
        good = [i for i in items if i["exit_code"] == 0]
        out.append(
            {
                "backend": backend,
                "rows": rows,
                "telemetry": telemetry,
                "runs": len(items),
                "failed": len(items) - len(good),
                "median_wall_s": statistics.median(i["wall_s"] for i in good) if good else None,
                "median_peak_rss_bytes": statistics.median(
                    i["peak_rss_bytes"] for i in good if i["peak_rss_bytes"] is not None
                )
                if any(i["peak_rss_bytes"] is not None for i in good)
                else None,
            }
        )
    return out


def _spark_specs(
    here: Path, work: Path, rows: list[int], python: str, telemetry: str
) -> list[Spec]:
    """Spark in its container over the raw stage DuckDB wrote; client memory is not measured."""
    specs = []
    for count in rows:
        data = work / f"spark-{count}"
        prepare = subprocess.run(
            [python, str(here / "elt_duckdb.py"), "--out", str(data / "elt"), "--rows", str(count)],
            capture_output=True,
            check=False,
        )
        if prepare.returncode != 0:
            raise RuntimeError(f"cannot prepare the raw stage for {count} rows")
        data.chmod(0o777)
        command = (
            "docker", "run", "--rm", "--memory", "2g",
            "-v", f"{here.parent}:/repo:ro", "-v", f"{data}:/data",
            "etl-platform-etl:latest", "sh", "-c",
            f"cd /repo/research && python spark_elt.py --elt-out /data/elt --out /data/out-{count}",
        )  # fmt: skip
        specs.append(Spec("spark", count, command, telemetry, container=True))
    return specs


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--rows", type=int, nargs="+", default=[1000, 10000, 100000])
    parser.add_argument("--duckdb-python", default=sys.executable)
    parser.add_argument("--telemetry", choices=TELEMETRY, default="off")
    parser.add_argument("--spark", action="store_true", help="also run the Spark container")
    args = parser.parse_args(argv)
    here = Path(__file__).resolve().parent
    work = args.output.with_suffix(".work")
    specs = [
        Spec(
            "duckdb",
            rows,
            (
                args.duckdb_python,
                str(here / "elt_duckdb.py"),
                "--out",
                str(work / f"duckdb-{rows}"),
                "--rows",
                str(rows),
            ),
            args.telemetry,
        )
        for rows in args.rows
    ]
    if args.spark:
        specs += _spark_specs(here, work, args.rows, args.duckdb_python, args.telemetry)
    record = run(specs, args.repeats)
    record["summary"] = summary(record)
    args.output.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return 0 if all(r["exit_code"] == 0 for r in record["runs"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
