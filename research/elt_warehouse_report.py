"""The warehouse's operator report and lineage lookup: a consumer of the marts (#341).

It reads only dbt marts, never a raw table, and computes nothing: ``report`` writes one
self-contained HTML page (job reliability, failure episodes, corpus coverage, quarantine), and
``--trace VALUE`` prints the committed study report and source runs behind a published estimate.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

#: title, the evidence class shown with it, and the query on a mart
SECTIONS = (
    (
        "Job reliability by batch",
        "project operational telemetry",
        "select batch, jobs_succeeded, jobs, jobs_retried, deferrals, attempts "
        "from mart_job_reliability order by jobs_succeeded = jobs, batch",
    ),
    (
        "Failure episodes",
        "project operational telemetry",
        "select batch, failure_class, failed_attempts, batch_attempts, jobs_affected, "
        "jobs_recovered from mart_failure_episode order by batch, failure_class",
    ),
    (
        "Corpus coverage",
        "committed registry facts",
        "select kpi, numerator, denominator from mart_corpus_coverage order by kpi",
    ),
    (
        "Datasets by disposition",
        "committed registry facts",
        "select kind, disposition, exposure, datasets from mart_corpus_disposition order by all",
    ),
    (
        "Quarantined events by reason",
        "synthetic operational scenario",
        "select reason, count(*) as events from mart_scn_quarantine group by reason order by 1",
    ),
)


def _rows(con: Any, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    cursor = con.execute(sql)
    return [column[0] for column in cursor.description], cursor.fetchall()


def render(con: Any) -> str:
    parts = [
        "<!doctype html><meta charset='utf-8'><title>Warehouse report</title>",
        "<style>body{font:14px system-ui;margin:2rem;max-width:70rem}"
        "table{border-collapse:collapse}"
        "th,td{border:1px solid #bbb;padding:.25rem .6rem;text-align:left}</style>",
        "<h1>Warehouse report</h1>",
    ]
    for title, evidence, sql in SECTIONS:
        names, rows = _rows(con, sql)
        head = "".join(f"<th scope='col'>{html.escape(n)}</th>" for n in names)
        body = "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>"
            for row in rows
        )
        parts.append(
            f"<h2>{title}</h2><p>Evidence class: {evidence}. {len(rows)} rows.</p>"
            f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
        )
    return "".join(parts) + "\n"


def trace(con: Any, value: float, tolerance: float = 5e-4) -> list[dict[str, Any]]:
    """The study arms whose published mean is ``value``: report, its hash and its source runs.

    ``fct_estimate_run`` lists the runs one by one; here they are counted.
    """
    names, rows = _rows(
        con,
        "select e.study, e.report, e.arm, e.n, e.mean, e.source_path, e.source_sha256, "
        "count(r.run) as source_runs, "
        "string_agg(distinct r.directory, ';' order by r.directory) as run_directories, "
        "string_agg(distinct r.run_origin, ';') as run_origins "
        "from fct_study_estimate e left join fct_estimate_run r "
        "on r.source_path = e.source_path and r.arm = e.arm "
        f"where abs(e.mean - {float(value)}) <= {float(tolerance)} "
        "group by all order by e.study, e.report, e.arm",
    )
    return [dict(zip(names, row, strict=True)) for row in rows]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path, help="write the HTML report")
    group.add_argument("--trace", type=float, help="a published mean, to three decimals")
    args = parser.parse_args(argv)
    import duckdb

    con = duckdb.connect(str(args.db), read_only=True)
    try:
        if args.output:
            args.output.write_text(render(con))
        else:
            print(json.dumps(trace(con, args.trace), indent=1))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
