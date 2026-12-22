"""Publish the warehouse's operational marts as Prometheus metrics (#354, #357): a consumer.

Each scrape reads the marts and the last dbt ``run_results.json`` afresh, so the series say what the
warehouse says now and nothing is kept here. Every sample carries its evidence class, ratios are
left to the rules so numerator and denominator stay visible, and a warehouse that cannot be read
answers 503 instead of zeros. Rules: ``platform/config/slo_rules.yml``.

Usage: python research/elt_warehouse_metrics.py --db FILE --target DIR [--port 9108]
"""

from __future__ import annotations

import argparse
import contextlib
import json
from collections import Counter
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

PROJECT = "project_operational"
SYNTHETIC = "synthetic operational scenario"
#: metric suffix, help text, label names, evidence class, query on a mart (labels, then the value)
MARTS = (
    *(
        (
            f"batch_{column}",
            f"{text} of a job batch",
            ("batch",),
            PROJECT,
            f"select batch, {column} from mart_job_reliability order by 1",
        )
        for column, text in (
            ("jobs", "Jobs"),
            ("jobs_succeeded", "Jobs that succeeded"),
            ("jobs_retried", "Jobs run more than once"),
            ("attempts", "Attempts"),
            ("deferrals", "Deferrals"),
        )
    ),
    (
        "failed_attempts",
        "Failed attempts of a batch by failure class",
        ("batch", "failure_class"),
        PROJECT,
        "select batch, failure_class, failed_attempts from mart_failure_episode order by 1, 2",
    ),
    (
        "recovery_seconds_max",
        "Longest time from a failed attempt of a job to its success",
        ("batch",),
        PROJECT,
        "select batch, max(seconds_to_recover) from mart_job_recovery group by 1 order by 1",
    ),
    (
        "scenario_recovered",
        "Whether a failure scenario recovered to the expected result (1) or not (0)",
        ("scenario",),
        SYNTHETIC,
        "select scenario, recovered::int from mart_scn_failure order by 1",
    ),
    (
        "scenario_recovery_seconds",
        "Time from the first failure of a scenario to its recovered result",
        ("scenario",),
        SYNTHETIC,
        "select scenario, recovery_seconds from mart_scn_failure "
        "where recovery_seconds is not null order by 1",
    ),
    (
        "quarantined_events",
        "Events kept out of the marts",
        ("reason",),
        SYNTHETIC,
        "select reason, count(*) from mart_scn_quarantine group by 1 order by 1",
    ),
)


def _label(value: Any) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _family(name: str, text: str, samples: list[tuple[dict[str, Any], float]]) -> list[str]:
    metric = f"etl_warehouse_{name}"
    lines = [f"# HELP {metric} {text}", f"# TYPE {metric} gauge"]
    for labels, value in samples:
        inside = ",".join(f'{key}="{_label(v)}"' for key, v in labels.items())
        lines.append(f"{metric}{{{inside}}} {float(value)}")
    return lines


def render(con: Any, results: dict[str, Any]) -> str:
    """The exposition text for one open warehouse and one dbt ``run_results`` document."""
    lines = []
    for name, text, labels, evidence, sql in MARTS:
        samples = [
            ({**dict(zip(labels, row[:-1], strict=True)), "evidence_class": evidence}, row[-1])
            for row in con.execute(sql).fetchall()
        ]
        lines += _family(name, text, samples)
    statuses = Counter(node["status"] for node in results["results"])
    lines += _family(
        "dbt_nodes",
        "Models and tests of the last build by status",
        [({"status": s, "evidence_class": PROJECT}, n) for s, n in sorted(statuses.items())],
    )
    built = datetime.fromisoformat(results["metadata"]["generated_at"].replace("Z", "+00:00"))
    lines += _family(
        "built_timestamp_seconds",
        "When the last build finished",
        [({"evidence_class": PROJECT}, built.timestamp())],
    )
    return "\n".join(lines) + "\n"


def scrape(db: Path, target: Path) -> str:
    import duckdb

    results = json.loads((target / "run_results.json").read_text())
    con = duckdb.connect(str(db), read_only=True)
    try:
        return render(con, results)
    finally:
        con.close()


def server(db: Path, target: Path, host: str, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path != "/metrics":
                self.send_error(404)
                return
            try:
                body = scrape(db, target).encode()
            except Exception as error:  # a locked or missing warehouse must not report zeros
                self.send_error(503, type(error).__name__)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: Any) -> None:
            pass

    return ThreadingHTTPServer((host, port), Handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True, help="dbt target directory")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9108)
    args = parser.parse_args(argv)
    httpd = server(args.db, args.target, args.host, args.port)
    with httpd, contextlib.suppress(KeyboardInterrupt):
        httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
