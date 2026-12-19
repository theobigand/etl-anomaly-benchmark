"""Flat views and a separate registry of the newly acquired tables, in the executor's format.

The earlier registry stays untouched (its counts feed published numbers). The new tables get their
own evidence directory with the three files the executor reads (``readiness.json``,
``readiness_facts.json``, ``experimental_views.json``) and their views under ``<views>/flat``.
A view keeps the columns a table-level protocol needs: constant columns, columns more than half
missing, and columns that look like identifiers or free text (more than half of the values
distinct among at least 50 strings) are dropped and the drop is recorded in the manifest. Every
table is its own independent group (the best-case reading of independence; the note in the status
document states the worst case). Nothing about a target column or a label is read or kept apart.

    python -m tools.openml_views --groups <registered_groups.json> --raw <openml root> \\
        --views <views dir> --out <evidence dir>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

MIN_ROWS, MIN_COLUMNS, MAX_MISSING = 1000, 4, 0.5
NUMERIC_STRATUM_SHARE = 0.7


def clean(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    dropped: dict[str, list[str]] = {"constant": [], "mostly_missing": [], "identifier_or_text": []}
    keep = []
    for name in frame.columns:
        column = frame[name]
        if column.isna().mean() > MAX_MISSING:
            dropped["mostly_missing"].append(str(name))
        elif column.nunique(dropna=True) <= 1:
            dropped["constant"].append(str(name))
        elif (
            not pd.api.types.is_numeric_dtype(column)
            and not pd.api.types.is_datetime64_any_dtype(column)
            and len(column) >= 50
            and column.nunique() > 0.5 * column.notna().sum()
        ):
            dropped["identifier_or_text"].append(str(name))
        else:
            keep.append(name)
    return frame[keep], dropped


def stratum(frame: pd.DataFrame) -> str:
    numeric = sum(pd.api.types.is_numeric_dtype(frame[c]) for c in frame.columns)
    return "C1" if numeric / max(len(frame.columns), 1) >= NUMERIC_STRATUM_SHARE else "C2a"


def build(groups: Path, raw: Path, views: Path, out: Path) -> dict[str, int]:
    records = json.loads(groups.read_text())["groups"]
    (views / "flat").mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    datasets, facts, manifest = [], {}, {}
    ready: dict[str, list[str]] = {"C1": [], "C2a": []}
    skipped = 0
    for record in sorted(records, key=lambda r: r["id"]):
        source, did = record["id"].split(":")  # "openml" or "zenodo"
        view = f"{source}_{did}"
        frame = pd.read_parquet(raw / did / "raw" / "dataset.pq")
        frame, dropped = clean(frame)
        if len(frame) < MIN_ROWS or frame.shape[1] < MIN_COLUMNS:
            skipped += 1
            continue
        path = views / "flat" / f"{view}.csv"
        frame.to_csv(path, index=False)
        category = stratum(frame)
        fact_id = f"{record['id']}:table"
        group = re.sub(r"[^a-z0-9_]", "_", view)
        datasets.append(
            {
                "failed": None,
                "group": group,
                "id": fact_id,
                "status": "experiment_ready",
                "stratum": category,
            }
        )
        ready[category].append(group)
        facts[fact_id] = {
            "anomaly_origin": "controlled_injection",
            "first_party": False,
            "independent_group": group,
            "min_units": MIN_ROWS,
            "partition": record["partition"],
            "protected_reserve": record["protected_reserve"],
            "protocol_id": "P-TAB",
            "units": len(frame),
            "view": view,
        }
        manifest[view] = {
            "files": {
                path.name: {
                    "rows": len(frame),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                }
            },
            "dropped": dropped,
            "pseudonymised": [],
            "source_sha256": record["sha256"],
            "source_snapshot": f"{source}/{did}",
        }
    summary = {"experiment_ready": len(datasets), "skipped_after_cleaning": skipped}
    (out / "readiness.json").write_text(
        json.dumps(
            {"datasets": datasets, "ready_groups": ready, "summary": summary},
            indent=1,
            sort_keys=True,
        )
        + "\n"
    )
    (out / "readiness_facts.json").write_text(
        json.dumps({"facts": facts}, indent=1, sort_keys=True) + "\n"
    )
    (out / "experimental_views.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("groups", "raw", "views", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.groups, args.raw, args.views, args.out)))


if __name__ == "__main__":
    main()
