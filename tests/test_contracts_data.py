"""Resource, artifact, dataset, operator and run-result contracts, checked against real objects."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from contracts.artifact import ArtifactRecord, describe
from contracts.dataset import DatasetRecord
from contracts.operator import FaultInjector
from contracts.resources import GIB, ResourceBudget
from contracts.run import validate_result

ROOT = Path(__file__).resolve().parents[1]


def test_workers_are_bounded_by_cap_cores_and_memory_above_the_floor():
    budget = ResourceBudget(max_workers=4, min_available_ram_gb=2, worker_memory_gb=2)
    assert budget.workers_for(16 * GIB, cpu_count=10) == 4
    assert budget.workers_for(16 * GIB, cpu_count=3) == 2
    assert budget.workers_for(5 * GIB, cpu_count=10) == 1
    assert budget.workers_for(3 * GIB, cpu_count=10) == 0
    assert budget.workers_for(None, cpu_count=10) == 1


@pytest.mark.parametrize(
    "kwargs", [{"min_free_disk_gb": 0}, {"max_workers": 0}, {"scratch_budget_gb": -1}]
)
def test_an_invalid_budget_is_refused(kwargs):
    with pytest.raises(ValueError):
        ResourceBudget(**kwargs)


def test_an_artifact_record_detects_a_changed_file(tmp_path):
    (tmp_path / "a.csv").write_text("x\n")
    record = describe(tmp_path / "a.csv", tmp_path, "score")
    assert record.verify(tmp_path) and record.bytes == 2 and record.kind == "score"
    (tmp_path / "a.csv").write_text("y\n")
    assert not record.verify(tmp_path)
    assert not ArtifactRecord("missing", "0" * 64, 0).verify(tmp_path)


def test_every_entry_of_the_committed_pool_manifest_is_a_valid_dataset_record():
    manifest = json.loads(
        (ROOT / "verification/evidence/dataset_registry/pool_manifest.json").read_text()
    )
    records = [DatasetRecord.from_mapping(entry) for entry in manifest]
    assert len(records) == len(manifest) == len({r.id for r in records})


def test_every_registered_candidate_of_the_confirmatory_acquisition_is_a_valid_record():
    groups = json.loads(
        (ROOT / "verification/evidence/acquisition_2026-12-18/registered_groups.json").read_text()
    )["groups"]
    records = [DatasetRecord.from_mapping(g) for g in groups]
    assert len(records) == len({r.id for r in records}) > 0
    assert all(r.rows >= 1000 and r.columns >= 4 and r.curator for r in records)


def test_the_new_descriptive_fields_are_optional_and_rows_cannot_be_negative():
    base = {"id": "a", "sha256": "0" * 64, "licence": "x"}
    record = DatasetRecord.from_mapping(base)
    assert (record.curator, record.rows, record.columns, record.time_ordered) == (
        "",
        None,
        None,
        None,
    )
    assert (
        DatasetRecord.from_mapping({**base, "rows": 5, "time_ordered": True}).time_ordered is True
    )
    with pytest.raises(ValueError, match="rows cannot be negative"):
        DatasetRecord.from_mapping({**base, "rows": -1})
    with pytest.raises(ValueError, match="columns cannot be negative"):
        DatasetRecord.from_mapping({**base, "columns": -2})


@pytest.mark.parametrize(
    "entry",
    [
        {"id": "", "sha256": "0" * 64, "licence": "x"},
        {"id": "a", "sha256": "xyz", "licence": "x"},
        {"id": "a", "sha256": "0" * 64, "licence": " "},
    ],
)
def test_an_incomplete_dataset_record_is_refused(entry):
    with pytest.raises(ValueError):
        DatasetRecord.from_mapping(entry)


def test_a_result_must_carry_its_configuration_digest_and_a_consistent_class():
    good = {
        "status": "completed",
        "scientific": False,
        "evidence_class": "synthetic_software_validation",
        "config": {},
        "config_sha256": "a" * 64,
    }
    assert validate_result(good) == []
    assert validate_result({**good, "config_sha256": "short"}) == [
        "config_sha256 must be 64 lower-case hexadecimal digits"
    ]
    assert "missing field 'status'" in validate_result(
        {k: v for k, v in good.items() if k != "status"}
    )
    assert validate_result({**good, "evidence_class": "pilot"}) == [
        "a non-scientific result must carry the synthetic_software_validation class"
    ]


def test_fault_injectors_are_recognised_by_signature():
    def inject(data, seed, count):
        return data, []

    assert isinstance(inject, FaultInjector)
