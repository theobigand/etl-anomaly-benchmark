"""Relational views and a separate registry of the structurally usable transit feeds.

Same format as the earlier transit views (``research/experimental_views.py``): per feed a folder
of CSV tables (routes, trips, stop_times, stops and calendar_dates when present) that keeps only
the key columns (ids, route type, service id, stop sequence, exception type, date), never names,
coordinates, shapes, fares or free text, plus the relations the feed declares with their measured
orphan shares. Each feed is its own independent group (the best reading of independence; the
cautious reading by download host is recorded in the evidence README). The feeds are coverage
for the relational stratum, not members of the protected reserve: the confirmatory contrasts
are defined on tabular and time-series units, so ``protected_reserve`` is false. Nothing about
a label is read.

    python -m tools.gtfs_views --selection <selection.json> --structure <structure.jsonl> \\
        --raw <dir of feeds> --views <views dir> --out <evidence dir>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

import pandas as pd

KEEP = {
    "routes": ["route_id", "route_type"],
    "trips": ["trip_id", "route_id", "service_id"],
    "stop_times": ["trip_id", "stop_id", "stop_sequence"],
    "stops": ["stop_id"],
    "calendar_dates": ["service_id", "date", "exception_type"],
}
RELATIONS = (
    ("trips", "route_id", "routes", "route_id"),
    ("stop_times", "trip_id", "trips", "trip_id"),
    ("stop_times", "stop_id", "stops", "stop_id"),
)
DROPPED = ["stop and route names", "coordinates", "shapes", "fares", "free text"]


def read_table(archive: zipfile.ZipFile, name: str) -> pd.DataFrame | None:
    member = next((m for m in archive.namelist() if m.rsplit("/", 1)[-1] == f"{name}.txt"), None)
    if member is None:
        return None
    with archive.open(member) as raw:
        header = pd.read_csv(raw, nrows=0, encoding="utf-8-sig", dtype=str)
    columns = [c.strip() for c in header.columns]
    wanted = [c for c in KEEP[name] if c in columns]
    with archive.open(member) as raw:
        frame = pd.read_csv(
            raw, usecols=lambda c: c.strip() in wanted, dtype=str, encoding="utf-8-sig",
            low_memory=False,
        )  # fmt: skip
    frame.columns = [c.strip() for c in frame.columns]
    return frame[wanted]


def measure(tables: dict[str, pd.DataFrame]) -> list[dict]:
    out = []
    for child, column, parent, key in RELATIONS:
        values = tables[child][column]
        orphans = int((~values.isin(set(tables[parent][key]))).sum())
        out.append(
            {
                "checked": len(values),
                "child": f"{child}.{column}",
                "orphans": orphans,
                "parent": f"{parent}.{key}",
                "share": orphans / max(1, len(values)),
            }
        )
    return out


def build(selection: Path, structure: Path, raw: Path, views: Path, out: Path) -> dict:
    chosen = {c["id"]: c for c in json.loads(selection.read_text())["candidates"]}
    usable = [json.loads(x) for x in structure.read_text().splitlines()]
    datasets, facts, manifest = [], {}, {}
    for row in sorted((r for r in usable if r["usable"]), key=lambda r: r["id"]):
        cand = chosen[row["id"]]
        view = "gtfs_" + re.sub(r"[^a-z0-9]+", "_", row["id"].lower()).strip("_")
        archive_path = raw / row["id"] / "feed.zip"
        with zipfile.ZipFile(archive_path) as archive:
            tables = {n: t for n in KEEP if (t := read_table(archive, n)) is not None}
        folder = views / view
        folder.mkdir(parents=True, exist_ok=True)
        files = {}
        for name, frame in tables.items():
            target = folder / f"{name}.csv"
            frame.to_csv(target, index=False)
            files[target.name] = {
                "rows": len(frame),
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            }
        relations = measure(tables)
        datasets.append(
            {
                "failed": None,
                "group": view,
                "id": view,
                "status": "experiment_ready",
                "stratum": "C5",
            }
        )
        facts[view] = {
            "anomaly_origin": "controlled_injection",
            "baseline_properties": [
                f"{sum(r['orphans'] for r in relations)} orphans on {len(relations)} relations",
                "one timetable snapshot at the download date",
                "shared GTFS schema family and exporter conventions with the other feeds",
            ],
            "curator": cand["provider"],
            "first_party": False,
            "independent_group": view,
            "min_units": 1000,
            "partition": "coverage_relational",
            "partitions": "hash of the trip id 70/15/15, stop times follow their trip",
            "privacy": "not_needed",
            "protected_reserve": False,
            "protocol_id": "P-REL",
            "schema_family": "gtfs",
            "units": row["stop_times"],
            "view": view,
        }
        manifest[view] = {
            "dropped": DROPPED,
            "files": files,
            "notes": "relations are the source's own keys; orphans are natural incompleteness",
            "pseudonymised": [],
            "relations": relations,
            "source_sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
            "source_snapshot": f"mobilitydatabase/{row['id']}",
        }
    summary = {"experiment_ready": len(datasets)}
    out.mkdir(parents=True, exist_ok=True)
    ready = {"C5": [d["group"] for d in datasets]}
    for name, body in (
        ("readiness.json", {"datasets": datasets, "ready_groups": ready, "summary": summary}),
        ("readiness_facts.json", {"facts": facts}),
        ("experimental_views.json", manifest),
    ):
        (out / name).write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("selection", "structure", "raw", "views", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.selection, args.structure, args.raw, args.views, args.out)))


if __name__ == "__main__":
    main()
