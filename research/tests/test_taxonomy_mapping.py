"""The mapping to the Catalog of Data Errors is complete and consistent with the taxonomy."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME = "docs/research/etl_anomaly_taxonomy_external_mapping"
MAPPING = json.loads((ROOT / f"{NAME}.json").read_text())
TAXONOMY = json.loads((ROOT / "docs/research/etl_anomaly_taxonomy.json").read_text())
LEAVES = {leaf["id"]: leaf for leaf in TAXONOMY["leaves"]}


def test_the_catalogue_has_its_thirty_five_types_in_three_categories_once_each():
    entries = MAPPING["entries"]
    assert len(entries) == 35 and len({e["id"] for e in entries}) == 35
    assert Counter(e["category"] for e in entries) == {
        "missing": 6,
        "incorrect": 27,
        "redundant": 2,
    }
    assert len({e["name"] for e in entries}) == 35


def test_every_relation_is_declared_and_every_named_leaf_exists():
    for entry in MAPPING["entries"]:
        assert entry["relation"] in MAPPING["relations"], entry["id"]
        assert entry["note"], entry["id"]
        assert all(leaf in LEAVES for leaf in entry["project_leaves"]), entry["id"]
        if entry["relation"] == "out_of_scope":
            assert entry["project_leaves"] == [], entry["id"]
        else:
            assert entry["project_leaves"], entry["id"]


def test_a_gap_points_only_to_leaves_without_an_operator():
    for entry in MAPPING["entries"]:
        if entry["relation"] == "gap":
            assert all(LEAVES[leaf]["operators"] == [] for leaf in entry["project_leaves"])
            assert all(LEAVES[leaf]["status"] == "candidate" for leaf in entry["project_leaves"])


def test_every_leaf_is_mapped_from_the_catalogue_or_listed_as_project_only_exactly_once():
    mapped = {leaf for e in MAPPING["entries"] for leaf in e["project_leaves"]}
    only = set(MAPPING["project_only"])
    assert mapped | only == set(LEAVES)
    assert not mapped & only
    assert all(reason for reason in MAPPING["project_only"].values())


def test_the_mapping_is_written_for_the_current_taxonomy_version():
    assert MAPPING["taxonomy_version"] == TAXONOMY["version"] == "0.5"


def test_the_note_reports_the_counts_of_the_mapping():
    note = (ROOT / f"{NAME}.md").read_text()
    relations = Counter(e["relation"] for e in MAPPING["entries"])
    for name, count in relations.items():
        assert f"| {name} | {count} |" in note, name
    assert f"{len(MAPPING['project_only'])} leaves of the project" in note


def test_the_temporal_and_tabular_mappings_name_existing_leaves_and_declared_relations():
    name = "docs/research/etl_anomaly_taxonomy_temporal_tabular_mapping"
    found = json.loads((ROOT / f"{name}.json").read_text())
    note = (ROOT / f"{name}.md").read_text()
    assert found["taxonomy_version"] == TAXONOMY["version"]
    for key, taxonomy in found["taxonomies"].items():
        entries = taxonomy["entries"]
        assert len({e["name"] for e in entries}) == len(entries) and taxonomy["read"]
        for entry in entries:
            assert entry["relation"] in found["relations"] and entry["note"], entry["name"]
            assert all(leaf in LEAVES for leaf in entry["project_leaves"]), entry["name"]
            without = entry["relation"] in ("missing", "out_of_scope")
            assert bool(entry["project_leaves"]) is not without, entry["name"]
        counts = Counter(e["relation"] for e in entries)
        cells = [len(entries)] + [counts[r] for r in found["relations"]]
        assert f"| {key} | " + " | ".join(map(str, cells)) + " |" in note
