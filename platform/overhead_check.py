"""Instrumentation overhead of the tracked pipeline: telemetry off against on (#166).

The same synthetic ELT and dbt pipeline (``research/elt_pipeline.py``) runs in the
``etl-e2e-pipeline`` image (DuckDB, dbt, the OpenTelemetry distribution; ``platform/e2e_check.sh``
builds it) under two conditions that differ only in telemetry:

* off: no OpenTelemetry exporter is configured (``OTEL_SDK_DISABLED=true``), so spans and metrics
  are no-ops;
* on: the pipeline runs under ``opentelemetry-instrument`` and exports traces and metrics over
  OTLP/HTTP to a collector that is a small server of this script on the host, so the export
  happens and the cost of delivery is part of the measurement; the server counts what it received,
  which proves the condition.

The two conditions alternate run by run, so a slow minute of the machine hits both. Every run is
kept. Per run: wall time, throughput (rows over wall time), the peak memory and the CPU time of
the whole container from its cgroup (``memory.peak``, ``cpu.stat``), and the bytes the run wrote.
The report gives, per condition, the median, minimum and maximum of each, the differences of the
medians in absolute terms and in percent, and the number of OTLP requests the collector received.
Container start and the first import of DuckDB and dbt are inside every run and equal for both
conditions. One machine, a small synthetic table, a stated number of repeats: this is a
measurement, not a general claim about OpenTelemetry. Standard library only.
"""

from __future__ import annotations

import argparse
import http.server
import json
import shutil
import statistics
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "research"))
import backend_benchmark as bb  # noqa: E402

IMAGE = "etl-e2e-pipeline"
PORT = 54999
REQUESTS: dict[str, int] = {}


class Collector(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        REQUESTS[self.path] = REQUESTS.get(self.path, 0) + 1
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def command(rows: int, telemetry: str, out: Path) -> tuple[str, ...]:
    pipeline = (
        f"python /repo/research/elt_pipeline.py --out /tmp/out --link-db /tmp/links.sqlite "
        f"--rows {rows} --dbt /usr/local/bin/dbt"
    )
    readings = (
        "code=$?; cat /sys/fs/cgroup/memory.peak > /out/memory; "
        "grep usage_usec /sys/fs/cgroup/cpu.stat > /out/cpu; "
        "du -sb /tmp/out | cut -f1 > /out/bytes; exit $code"
    )
    if telemetry == "on":
        pipeline = f"opentelemetry-instrument {pipeline}"
    env = {
        "off": ["-e", "OTEL_SDK_DISABLED=true"],
        "on": [
            "-e", "OTEL_SERVICE_NAME=etl-overhead",
            "-e", "OTEL_TRACES_EXPORTER=otlp",
            "-e", "OTEL_METRICS_EXPORTER=otlp",
            "-e", "OTEL_LOGS_EXPORTER=none",
            "-e", "OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf",
            "-e", f"OTEL_EXPORTER_OTLP_ENDPOINT=http://host.docker.internal:{PORT}",
            "-e", "OTEL_METRIC_EXPORT_INTERVAL=1000",
        ],
    }[telemetry]  # fmt: skip
    return (
        "docker", "run", "--rm", "--memory", "1g",
        "--add-host", "host.docker.internal:host-gateway",
        "-v", f"{HERE.parent}:/repo:ro", "-v", f"{out}:/out", *env, IMAGE, "sh", "-c",
        f"{pipeline}; {readings}",
    )  # fmt: skip


def readings(out: Path) -> dict:
    """The memory peak, CPU seconds and bytes written that the container left in ``out``."""

    def read(name: str) -> str | None:
        path = out / name
        return path.read_text().strip() if path.is_file() else None

    memory, cpu, written = read("memory"), read("cpu"), read("bytes")
    return {
        "peak_memory_bytes": int(memory) if memory else None,
        "cpu_s": int(cpu.split()[1]) / 1e6 if cpu else None,
        "written_bytes": int(written) if written else None,
    }


def _median(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def summarize(runs: list[dict]) -> dict:
    """Wall time (median, minimum, maximum) and the medians of the other readings per condition."""
    out = {}
    for rows in sorted({r["rows"] for r in runs}):
        row = {}
        for telemetry in ("off", "on"):
            good = [
                r
                for r in runs
                if r["rows"] == rows and r["telemetry"] == telemetry and r["exit_code"] == 0
            ]
            walls = [r["wall_s"] for r in good]
            row[telemetry] = (
                {
                    "runs": len(good),
                    "median_wall_s": statistics.median(walls),
                    "min_wall_s": min(walls),
                    "max_wall_s": max(walls),
                    "median_rows_per_s": statistics.median(rows / w for w in walls),
                    "median_peak_memory_bytes": _median([r["peak_memory_bytes"] for r in good]),
                    "median_cpu_s": _median([r["cpu_s"] for r in good]),
                    "median_written_bytes": _median([r["written_bytes"] for r in good]),
                }
                if good
                else None
            )
        if row["off"] and row["on"]:
            for key in ("wall_s", "cpu_s", "peak_memory_bytes"):
                off, on = row["off"][f"median_{key}"], row["on"][f"median_{key}"]
                if off and on:
                    row[f"overhead_{key}"] = round(on - off, 4)
                    row[f"overhead_{key}_percent"] = round(100 * (on - off) / off, 2)
        out[str(rows)] = row
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--rows", type=int, nargs="+", default=[1000, 20000])
    args = parser.parse_args()
    server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Collector)  # noqa: S104 (a local throwaway sink)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    runs = []
    for rows in args.rows:
        for repeat in range(1, args.repeats + 1):
            for telemetry in ("off", "on"):  # alternate so drift hits both conditions
                out = Path(tempfile.mkdtemp())
                out.chmod(0o777)
                run = bb.measure(command(rows, telemetry, out), container=True)
                runs.append(
                    {"rows": rows, "repeat": repeat, "telemetry": telemetry, **run, **readings(out)}
                )
                shutil.rmtree(out, ignore_errors=True)
    record = {
        "hardware": bb.hardware(),
        "repeats": args.repeats,
        "collector_requests": dict(sorted(REQUESTS.items())),
        "runs": runs,
        "summary": summarize(runs),
    }
    args.output.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return 0 if all(r["exit_code"] == 0 for r in runs) else 1


if __name__ == "__main__":
    sys.exit(main())
