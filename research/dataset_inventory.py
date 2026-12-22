"""Every dataset held or registered, with licence, version, exposure and disposition (#303).

It is the full view of the one catalog (``dataset_catalog``): rows are regenerated from committed
registries and ledgers and nothing is stored or relabelled. Only the registry files named here are
read; no dataset file, label or score is opened. A value no registry states is ``None``, and a row
no registry gives a disposition says so.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "src")]

import dataset_catalog as dc  # noqa: E402

EVIDENCE = "verification/evidence"
UNRECORDED = "no_disposition_recorded"
FIELDS = (
    "dataset_id",
    "kind",
    "group_id",
    "licence",
    "version",
    "origin",
    "partition",
    "protected_reserve",
    "exposure",
    "disposition",
    "registry",
)
#: registries of acquired candidate tables, oldest first; a later entry replaces an earlier one
CANDIDATES = (
    "acquisition_2026-12-18",
    "acquisition_zenodo_2026-12-19",
    "acquisition_zenodo_draw2_2026-12-19",
    "acquisition_zenodo_draw3_2026-12-20",
)
CONFIRMATORY = ("confirmatory_registry_2026-12-19", "confirmatory_registry_gtfs_2026-12-19")
RECONCILIATION = "docs/thesis-remediation/evidence/dataset-record-reconciliation-2026-12-04"


def _read(root: Path, name: str) -> Any:
    return json.loads((root / EVIDENCE / name).read_text())


def _row(dataset_id: str, kind: str, registry: str, **values: Any) -> dict[str, Any]:
    row = dict.fromkeys(FIELDS)
    row.update(dataset_id=dataset_id, kind=kind, registry=registry, **values)
    row["disposition"] = row["disposition"] or UNRECORDED
    return row


def _reconciled(root: Path) -> dict[str, str]:
    """The disposition of every acquired source, from the record reconciliation."""
    records = json.loads((root / RECONCILIATION / "records.json").read_text())
    return {record["id"]: record["disposition"] for record in records}


def _joined(values: Iterable[str | None]) -> str | None:
    return ";".join(sorted({v for v in values if v})) or None


def _groups(root: Path) -> Iterator[dict[str, Any]]:
    """Provenance groups of the utilization ledger and the views registered for them."""
    ledger = _read(root, "dataset_registry_v2/utilization_ledger.json")["groups"]
    disposed = _read(root, "coverage/corpus_disposition_2026-12-06.json")["dispositions"]
    exposed = _read(root, "dataset_registry_v2/exposure_inventory.json")["inventory"]["groups"]
    views = _read(root, "dataset_registry_v2/experimental_views.json")
    sources = {
        e["id"]: e for e in _read(root, "dataset_registry_v2/acquired_sources.json")["entries"]
    }
    reconciled = _reconciled(root)
    flat = {
        v["key"]: v["table"]
        for v in _read(root, "dataset_registry_v2/flat_selection.json")["views"]
    }
    pool = {e["id"]: e["licence"] for e in _read(root, "dataset_registry/pool_manifest.json")}
    owner = {view: group for group, entry in ledger.items() for view in entry["views"]}
    registered: dict[str, dict[str, Any]] = {}
    for view, record in views.items():
        group = owner.get(view)
        files = record.get("files", {})
        source = sources.get(view, {})
        registered[view] = _row(
            view,
            "registered_view",
            "experimental_views.json",
            group_id=group,
            licence=source.get("upstream_licence")
            or source.get("licence_class")
            or pool.get(flat.get(view)),
            version=_joined(f"{n}@{f['sha256']}" for n, f in files.items()),
            exposure=exposed.get(group, {}).get("class"),
            disposition=disposed.get(group) or reconciled.get(view),
        )
    yield from registered.values()
    for group, entry in ledger.items():
        members = [registered[v] for v in entry["views"] if v in registered]
        yield _row(
            group,
            "provenance_group",
            "utilization_ledger.json",
            group_id=group,
            licence=_joined(m["licence"] for m in members),
            version=_joined(m["version"] for m in members),
            exposure=exposed.get(group, {}).get("class"),
            disposition=disposed.get(group),
        )
    for name, source in sources.items():
        yield _row(
            name,
            "acquired_source",
            "acquired_sources.json",
            group_id=owner.get(name),
            licence=source.get("upstream_licence") or source.get("licence_class"),
            disposition=reconciled.get(name),
        )


def _pool(root: Path) -> Iterator[dict[str, Any]]:
    """The pool, legacy and temporal tables; a UCI twin takes its source group's disposition."""
    disposed = _read(root, "coverage/corpus_disposition_2026-12-06.json")["dispositions"]
    decided = {
        d["id"]: d["decision"] for d in _read(root, "coverage/coverage_matrix.json")["datasets"]
    }
    for entry in _read(root, "dataset_registry/pool_manifest.json"):
        source = dc.source_key(entry["id"])
        yield _row(
            entry["id"],
            "pool_table",
            "pool_manifest.json",
            group_id=source if source in disposed else None,
            licence=entry["licence"],
            version=entry["sha256"],
            origin=entry["url"],
            disposition=disposed.get(source) or decided.get(entry["id"]),
        )
    for entry in dc.legacy_entries(root / "verification" / "legacy_data_catalog.json"):
        yield _row(
            entry["id"],
            "historical_file",
            "legacy_data_catalog.json",
            licence=entry.get("licence"),
            version=entry.get("sha256"),
            origin=entry.get("origin"),
            disposition=entry.get("role"),
        )
    for name, source in _read(root, "natural_temporal/manifest.json")["sources"].items():
        yield _row(
            name,
            "labelled_series",
            "natural_temporal/manifest.json",
            licence=source["licence"],
            version=source["commit"],
            origin=source["repository"],
            disposition="evaluated_natural_temporal"
            if any((root / EVIDENCE / "natural_temporal" / "results").glob(f"{name}_*"))
            else None,
        )


def _candidates(root: Path) -> Iterator[dict[str, Any]]:
    """Acquired candidate tables, with the confirmatory registries' dispositions where stated."""
    stated: dict[str, str] = {}
    for registry in CONFIRMATORY:
        for row in _read(root, f"{registry}/dispositions.json")["rows"]:
            key = f"openml:{row['did']}" if "did" in row else row["view"]
            stated[key] = row["disposition"]
    found: dict[str, dict[str, Any]] = {}
    for registry in CANDIDATES:
        for entry in _read(root, f"{registry}/registered_groups.json")["groups"]:
            found[entry["id"]] = _row(
                entry["id"],
                "candidate_table",
                f"{registry}/registered_groups.json",
                licence=entry["licence"],
                version=entry["sha256"],
                origin=entry["origin_url"],
                partition=entry["partition"],
                protected_reserve=entry["protected_reserve"],
                exposure=entry["exposure"],
                disposition=stated.get(entry["id"]) or f"registered_{entry['partition']}_partition",
            )
    yield from found.values()


def _blocked(root: Path) -> Iterator[dict[str, Any]]:
    records = _read(root, "ungrouped_records_2026-12-05/dispositions.json")["dispositions"]
    for name, record in records.items():
        yield _row(
            name,
            "ungrouped_record",
            "ungrouped_records_2026-12-05/dispositions.json",
            licence=record.get("zenodo_licence"),
            disposition=record["disposition"],
        )


def _recorded(root: Path) -> Iterator[dict[str, Any]]:
    """Natural telemetry sources and coded incident rounds, with their labels as recorded."""
    name = "dataset_registry/natural_and_incident_sources_2026-12-22.json"
    for entry in _read(root, name)["sources"]:
        yield _row(
            entry["id"],
            "natural_source" if entry["kind"] == "dataset" else "incident_records",
            name.split("/")[1],
            licence=entry["licence"],
            version=entry.get("version"),
            origin=entry["source"],
            exposure=entry["exposure"],
            disposition=entry["eligibility"],
        )


def rows(root: Path = ROOT) -> list[dict[str, Any]]:
    """The whole catalog, one row per dataset identity and kind, in a stable order."""
    found = [*_groups(root), *_pool(root), *_candidates(root), *_blocked(root), *_recorded(root)]
    return sorted(found, key=lambda r: (r["kind"], r["dataset_id"]))


def summary(found: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts per kind, with how many rows lack a licence, a version or a disposition."""
    out: dict[str, Any] = {}
    for row in found:
        kind = out.setdefault(
            row["kind"],
            {"rows": 0, "without_licence": 0, "without_version": 0, "without_disposition": 0},
        )
        kind["rows"] += 1
        kind["without_licence"] += row["licence"] is None
        kind["without_version"] += row["version"] is None
        kind["without_disposition"] += row["disposition"] == UNRECORDED
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="write the rows as JSON lines")
    args = parser.parse_args(argv)
    found = rows()
    if args.out:
        args.out.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in found))
    print(json.dumps(summary(found), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
