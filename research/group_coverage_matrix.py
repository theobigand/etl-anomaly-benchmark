"""Group-level coverage matrix: one row per provenance group with its disposition and cluster.

Joins the frozen group table (cluster, curator, domain, units) with the corpus disposition
(``corpus_disposition.py``) and reconciles the counts: every group has exactly one disposition,
and the per-disposition counts sum to the number of groups. Nothing here reads a detector result.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


def build(table: dict[str, dict[str, Any]], dispositions: dict[str, str]) -> dict[str, Any]:
    if set(table) != set(dispositions):
        only_table = sorted(set(table) - set(dispositions))
        only_disp = sorted(set(dispositions) - set(table))
        raise ValueError(f"groups differ: table only {only_table}, disposition only {only_disp}")
    rows = [
        {
            "group": group,
            "disposition": dispositions[group],
            "cluster": entry["cluster"],
            "curator": entry["curator"],
            "domain": entry["domain"],
            "units": entry["units"],
        }
        for group, entry in sorted(table.items())
    ]
    by_disposition = Counter(row["disposition"] for row in rows)
    clusters: dict[str, set[str]] = {}
    for row in rows:
        clusters.setdefault(row["disposition"], set()).add(row["cluster"])
    return {
        "groups": len(rows),
        "clusters": len({row["cluster"] for row in rows}),
        "counts": dict(sorted(by_disposition.items())),
        "clusters_by_disposition": {k: len(v) for k, v in sorted(clusters.items())},
        "rows": rows,
    }


def render(matrix: dict[str, Any]) -> str:
    lines = [
        "# Group coverage matrix",
        "",
        f"{matrix['groups']} provenance groups in {matrix['clusters']} clusters. "
        "Each group has exactly one disposition.",
        "",
        "| Disposition | Groups | Clusters |",
        "|---|---:|---:|",
    ]
    for name, count in matrix["counts"].items():
        lines.append(f"| {name} | {count} | {matrix['clusters_by_disposition'][name]} |")
    lines += ["", "| Group | Disposition | Cluster | Curator | Units |", "|---|---|---|---|---:|"]
    for row in matrix["rows"]:
        lines.append(
            f"| {row['group']} | {row['disposition']} | {row['cluster']} | "
            f"{row['curator']} | {row['units']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--disposition", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args(argv)
    table = json.loads(args.panel.read_text())["table"]
    dispositions = json.loads(args.disposition.read_text())["dispositions"]
    matrix = build(table, dispositions)
    args.output_json.write_text(json.dumps(matrix, indent=1, sort_keys=True) + "\n")
    args.output_md.write_text(render(matrix))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
