"""The working ETL anomaly taxonomy stays consistent with the operators that exist in the code."""

from __future__ import annotations

import json
from pathlib import Path

import aggregate_unit as au
import pipeline_batch as pb
import pipeline_faults as pf
import protocol_engine as pe
import relational_faults as rf
import unit_runner as ur

ROOT = Path(__file__).resolve().parents[2]
TAXONOMY = json.loads((ROOT / "docs/research/etl_anomaly_taxonomy.json").read_text())
FIELDS = {
    "id", "family", "name", "mechanism", "symptom", "structure", "stage", "unit",
    "ground_truth", "operators", "status", "support", "example",
}  # fmt: skip


def resolves(ref: str) -> bool:
    kind, _, rest = ref.partition(":")
    if kind == "P-X":
        protocol, _, operator = rest.partition(":")
        return operator in pe.OPERATORS.get(protocol, ())
    return {
        "B": lambda: rest in pb.MECHANISMS,
        "F": lambda: rest in pf.MECHANISMS,
        "U": lambda: rest in ur.RUNNERS,
        "A": lambda: rest in au.OPERATORS,
        "R": lambda: callable(getattr(rf, rest, None)),
    }.get(kind, lambda: False)()


def test_every_leaf_has_the_registered_fields_and_a_known_family():
    families = {f["id"] for f in TAXONOMY["families"]}
    ids = [leaf["id"] for leaf in TAXONOMY["leaves"]]
    assert len(ids) == len(set(ids))
    for leaf in TAXONOMY["leaves"]:
        assert set(leaf) == FIELDS, leaf["id"]
        assert leaf["family"] in families and leaf["id"].startswith(leaf["family"])
        assert leaf["status"] in {"implemented", "candidate"}


def test_implemented_leaves_name_operators_that_exist_and_candidates_name_none():
    for leaf in TAXONOMY["leaves"]:
        if leaf["status"] == "implemented":
            assert leaf["operators"], leaf["id"]
            assert all(resolves(ref) for ref in leaf["operators"]), leaf["id"]
        else:
            assert leaf["operators"] == [] and leaf["support"], leaf["id"]


def test_every_registered_operator_belongs_to_some_leaf():
    named = {ref for leaf in TAXONOMY["leaves"] for ref in leaf["operators"]}
    registered = {
        f"P-X:{protocol}:{op}"
        for protocol, ops in pe.OPERATORS.items()
        for op in ops
        if op != "registered"
    }
    registered |= {f"B:{m}" for m in pb.MECHANISMS} | {f"F:{m}" for m in pf.MECHANISMS}
    registered |= {f"A:{m}" for m in au.OPERATORS}
    assert registered <= named, sorted(registered - named)


def test_the_readable_note_lists_every_leaf():
    note = (ROOT / "docs/research/etl_anomaly_taxonomy.md").read_text()
    assert all(f"| {leaf['id']} |" in note for leaf in TAXONOMY["leaves"])
