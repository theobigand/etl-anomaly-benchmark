"""The regenerated dataset catalog (#303): small registries first, then the committed ones."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dataset_inventory as ci  # noqa: E402

E = "verification/evidence"


def write(root, name, value):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


@pytest.fixture
def root(tmp_path):
    def evidence(name, value):
        write(tmp_path, f"{E}/{name}", value)

    evidence(
        "dataset_registry_v2/utilization_ledger.json",
        {"groups": {"uci:1": {"views": ["v1", "flat_1", "gone"]}, "lone": {"views": []}}},
    )
    evidence("coverage/corpus_disposition_2026-12-06.json", {"dispositions": {"uci:1": "scored"}})
    evidence(
        "dataset_registry_v2/exposure_inventory.json",
        {"inventory": {"groups": {"uci:1": {"class": "outcome"}}}},
    )
    evidence(
        "dataset_registry_v2/experimental_views.json",
        {
            "v1": {"files": {"b.csv": {"sha256": "2"}, "a.csv": {"sha256": "1"}}},
            "flat_1": {},
            "stray": {"files": {"c.csv": {"sha256": "3"}}},
        },
    )
    evidence(
        "dataset_registry_v2/acquired_sources.json",
        {
            "entries": [
                {"id": "v1", "upstream_licence": "upstream", "licence_class": "open"},
                {"id": "stray", "licence_class": "research_only"},
            ]
        },
    )
    evidence(
        "dataset_registry_v2/flat_selection.json", {"views": [{"key": "flat_1", "table": "uci:1"}]}
    )
    evidence(
        "dataset_registry/pool_manifest.json",
        [
            {"id": "uci:1", "licence": "CC", "sha256": "p1", "url": "u1"},
            {"id": "adbench:alone", "licence": "MIT", "sha256": "p2", "url": "u2"},
        ],
    )
    evidence(
        "coverage/coverage_matrix.json",
        {"datasets": [{"id": "adbench:alone", "decision": "retained"}]},
    )
    write(
        tmp_path,
        "verification/legacy_data_catalog.json",
        {"entries": [{"id": "syn", "role": "synthetic", "sha256": "s", "licence": "own"}]},
    )
    evidence(
        "natural_temporal/manifest.json",
        {
            "sources": {
                "nab": {"licence": "MIT", "commit": "c1", "repository": "r1"},
                "skab": {"licence": "GPL", "commit": "c2", "repository": "r2"},
            }
        },
    )
    evidence(
        "dataset_registry/natural_and_incident_sources_2026-12-22.json",
        {
            "sources": [
                {
                    "id": "cloud",
                    "kind": "dataset",
                    "licence": "CC-BY-4.0",
                    "version": "v1",
                    "source": "https://example.org/cloud",
                    "exposure": "exposed",
                    "eligibility": "eligible",
                },
                {
                    "id": "round_1",
                    "kind": "incident records",
                    "licence": "per record",
                    "source": "docs/records.json",
                    "exposure": "not applicable",
                    "eligibility": "descriptive only",
                },
            ]
        },
    )
    write(tmp_path, f"{E}/natural_temporal/results/nab_x_results.json", {})
    table = {"licence": "cc0", "sha256": "h", "origin_url": "o", "exposure": "none"}
    old = {"id": "openml:7", "partition": "reserve", "protected_reserve": True, **table}
    new = {**old, "licence": "cc-by"}
    other = {"id": "zenodo:2", "partition": "exploratory", "protected_reserve": False, **table}
    view = {"id": "gtfs:1", "partition": "reserve", "protected_reserve": True, **table}
    for registry, groups in zip(ci.CANDIDATES, ([old], [new, other], [view], []), strict=True):
        evidence(f"{registry}/registered_groups.json", {"groups": groups})
    openml, gtfs = ci.CONFIRMATORY
    evidence(f"{openml}/dispositions.json", {"rows": [{"did": "7", "disposition": "sealed"}]})
    evidence(f"{gtfs}/dispositions.json", {"rows": [{"view": "gtfs:1", "disposition": "unusable"}]})
    evidence(
        "ungrouped_records_2026-12-05/dispositions.json",
        {"dispositions": {"monash:1": {"zenodo_licence": "cc", "disposition": "blocked"}}},
    )
    write(
        tmp_path,
        f"{ci.RECONCILIATION}/records.json",
        [{"id": "v1", "disposition": "grouped"}, {"id": "stray", "disposition": "ungrouped"}],
    )
    return tmp_path


def row(dataset_id, kind, registry, disposition, **values):
    expected = dict.fromkeys(ci.FIELDS)
    expected.update(dataset_id=dataset_id, kind=kind, registry=registry, disposition=disposition)
    expected.update(values)
    return expected


def test_the_rows_are_exactly_what_the_registries_state(root):
    views, table = "experimental_views.json", "registered_view"
    first = {"group_id": "uci:1", "exposure": "outcome"}
    reserve = {"partition": "reserve", "protected_reserve": True, "version": "h", "origin": "o"}
    registered = "/registered_groups.json"
    expected = [
        row(
            "stray",
            "acquired_source",
            "acquired_sources.json",
            "ungrouped",
            licence="research_only",
        ),
        row(
            "v1",
            "acquired_source",
            "acquired_sources.json",
            "grouped",
            licence="upstream",
            group_id="uci:1",
        ),
        row(
            "gtfs:1",
            "candidate_table",
            ci.CANDIDATES[2] + registered,
            "unusable",
            licence="cc0",
            exposure="none",
            **reserve,
        ),
        row(
            "openml:7",
            "candidate_table",
            ci.CANDIDATES[1] + registered,
            "sealed",
            licence="cc-by",
            exposure="none",
            **reserve,
        ),
        row(
            "zenodo:2",
            "candidate_table",
            ci.CANDIDATES[1] + registered,
            "registered_exploratory_partition",
            licence="cc0",
            version="h",
            origin="o",
            exposure="none",
            partition="exploratory",
            protected_reserve=False,
        ),
        row(
            "syn",
            "historical_file",
            "legacy_data_catalog.json",
            "synthetic",
            licence="own",
            version="s",
        ),
        row(
            "nab",
            "labelled_series",
            "natural_temporal/manifest.json",
            "evaluated_natural_temporal",
            licence="MIT",
            version="c1",
            origin="r1",
        ),
        row(
            "skab",
            "labelled_series",
            "natural_temporal/manifest.json",
            ci.UNRECORDED,
            licence="GPL",
            version="c2",
            origin="r2",
        ),
        row(
            "adbench:alone",
            "pool_table",
            "pool_manifest.json",
            "retained",
            licence="MIT",
            version="p2",
            origin="u2",
        ),
        row(
            "uci:1",
            "pool_table",
            "pool_manifest.json",
            "scored",
            licence="CC",
            version="p1",
            origin="u1",
            group_id="uci:1",
        ),
        row("lone", "provenance_group", "utilization_ledger.json", ci.UNRECORDED, group_id="lone"),
        row(
            "uci:1",
            "provenance_group",
            "utilization_ledger.json",
            "scored",
            licence="CC;upstream",
            version="a.csv@1;b.csv@2",
            **first,
        ),
        row("flat_1", table, views, "scored", licence="CC", **first),
        row("stray", table, views, "ungrouped", licence="research_only", version="c.csv@3"),
        row("v1", table, views, "scored", licence="upstream", version="a.csv@1;b.csv@2", **first),
        row(
            "monash:1",
            "ungrouped_record",
            "ungrouped_records_2026-12-05/dispositions.json",
            "blocked",
            licence="cc",
        ),
        row(
            "cloud",
            "natural_source",
            "natural_and_incident_sources_2026-12-22.json",
            "eligible",
            licence="CC-BY-4.0",
            version="v1",
            origin="https://example.org/cloud",
            exposure="exposed",
        ),
        row(
            "round_1",
            "incident_records",
            "natural_and_incident_sources_2026-12-22.json",
            "descriptive only",
            licence="per record",
            origin="docs/records.json",
            exposure="not applicable",
        ),
    ]
    assert ci.rows(root) == sorted(expected, key=lambda r: (r["kind"], r["dataset_id"]))


def test_the_summary_counts_what_is_missing(root):
    counts = ci.summary(ci.rows(root))
    assert counts["provenance_group"] == {
        "rows": 2,
        "without_licence": 1,
        "without_version": 1,
        "without_disposition": 1,
    }
    assert counts["registered_view"] == {
        "rows": 3,
        "without_licence": 0,
        "without_version": 1,
        "without_disposition": 0,
    }


def test_the_command_writes_one_line_per_row(root, tmp_path, monkeypatch, capsys):
    found = ci.rows(root)
    monkeypatch.setattr(ci, "rows", lambda: found)
    out = tmp_path / "catalog.jsonl"
    assert ci.main(["--out", str(out)]) == 0
    assert [json.loads(line) for line in out.read_text().splitlines()] == found
    assert out.read_text().splitlines()[0].startswith('{"dataset_id": "stray", "disposition"')
    assert json.loads(capsys.readouterr().out) == ci.summary(found)
    out.unlink()
    assert ci.main([]) == 0 and not out.exists()


def test_every_registered_dataset_and_view_has_a_disposition():
    found = ci.rows()
    by_kind = ci.summary(found)
    assert all(kind["without_disposition"] == 0 for kind in by_kind.values())
    assert len({(r["kind"], r["dataset_id"]) for r in found}) == len(found)
    ledger = json.loads(
        (ci.ROOT / E / "dataset_registry_v2" / "utilization_ledger.json").read_text()
    )["groups"]
    assert by_kind["provenance_group"]["rows"] == len(ledger)
    sealed = [r for r in found if r["protected_reserve"]]
    assert sealed and all(r["partition"] == "reserve" for r in sealed)
