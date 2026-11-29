"""KPI catalog: every ratio has its denominator and is recomputed from the evidence files (#185)."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kpi_catalog as kc  # noqa: E402


def _write(root, path, data):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data))


@pytest.fixture
def evidence(tmp_path, monkeypatch):
    stages = {"acquired": 10, "structurally_compatible": 9, "executable": 4, "executed": 0}
    _write(tmp_path, kc.LEDGER, {"summary": {"total": {"clusters": 8, "stages": stages}}})
    _write(tmp_path, kc.EXPOSURE, {"inventory": {"outcome_exposed_clusters": ["a", "b"]}})
    cells = [
        {"status": "supported_existing_adapter", "scientific": "pending_unit_approval"},
        {
            "status": "adapter_implemented_pending_approval",
            "scientific": "pending_representation_approval",
        },
        {"status": "scientifically_inappropriate", "scientific": "inappropriate"},
        {"status": "adapter_implemented_pending_approval", "scientific": "approved"},
    ]
    _write(tmp_path, kc.MATRIX, {"matrix": cells})
    summary = [
        {"backend": "duckdb", "rows": 100000, "telemetry": "off", "median_wall_s": 0.5},
        {"backend": "duckdb", "rows": 100000, "telemetry": "on", "median_wall_s": 9.9},
        {"backend": "spark", "rows": 100000, "telemetry": "off", "median_wall_s": 5.0},
    ]
    _write(tmp_path, kc.BENCH, {"summary": summary})
    _write(tmp_path, kc.OVERHEAD, {"summary": {"1000": {"overhead_wall_s_percent": 8.2}}})
    source = tmp_path / "research" / "m.py"
    source.parent.mkdir(parents=True)
    source.write_text("x = 1\n")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    _write(
        tmp_path,
        f"{kc.RECORDS}/focused-a/measurement.json",
        {"modules": {"research/m.py": {"source_sha256": digest}}},
    )
    _write(
        tmp_path,
        f"{kc.RECORDS}/focused-b/measurement.json",
        {"modules": {"research/m.py": {"source_sha256": "0" * 64}}},
    )
    _write(
        tmp_path,
        f"{kc.RECORDS}/focused-c/measurement.json",
        {"modules": {"research/gone.py": {"source_sha256": "1"}}},
    )
    monkeypatch.setattr(kc, "ROOT", tmp_path)
    return tmp_path


def test_every_ratio_is_the_numerator_over_its_denominator(evidence):
    out = kc.compute()
    expected = {
        "coverage.groups_structurally_compatible": (9, 10),
        "coverage.groups_executable": (4, 10),
        "execution.groups_executed": (0, 10),
        "faults.clusters_outcome_exposed": (2, 8),
        "detectors.cells_with_a_technical_path": (3, 4),
        "detectors.cells_scientifically_approved": (1, 4),
        "reproducibility.focused_records_current": (1, 2),
    }
    for name, (numerator, denominator) in expected.items():
        assert (out[name]["numerator"], out[name]["denominator"]) == (numerator, denominator), name
        assert out[name]["value"] == numerator / denominator and out[name]["status"] == "computed"


def test_a_measurement_is_a_value_with_no_denominator_and_ratio_semantics_are_not_faked(evidence):
    out = kc.compute()
    assert (
        out["cost.duckdb_elt_wall_100k_rows"]["value"],
        out["cost.duckdb_elt_wall_100k_rows"]["denominator"],
    ) == (0.5, None)
    assert (
        out["cost.spark_mart_wall_100k_rows"]["value"] == 5.0
    )  # the run with telemetry off, not on
    assert out["telemetry.wall_overhead_1k_rows"]["value"] == 8.2
    assert out["cost.duckdb_elt_wall_100k_rows"]["unit"] == "seconds"


def test_a_zero_denominator_gives_no_ratio_instead_of_a_division_error(evidence):
    stages = {"acquired": 0, "structurally_compatible": 0, "executable": 0, "executed": 0}
    _write(evidence, kc.LEDGER, {"summary": {"total": {"clusters": 0, "stages": stages}}})
    out = kc.compute()
    assert out["coverage.groups_executable"]["value"] is None
    assert out["coverage.groups_executable"]["denominator"] == 0


def test_a_record_of_a_module_that_no_longer_exists_is_left_out_of_the_denominator(evidence):
    out = kc.compute()["reproducibility.focused_records_current"]
    assert (out["numerator"], out["denominator"]) == (1, 2)


def test_the_areas_without_a_source_are_not_available_with_a_reason_never_zero(evidence):
    out = kc.compute()
    for name, reason in kc.NOT_AVAILABLE.items():
        assert out[name] == {
            "area": name.split(".")[0],
            "status": "not_available",
            "reason": reason,
        }
    assert "aiops.incidents" not in kc.NOT_AVAILABLE


def test_the_aiops_kpis_come_from_the_synthetic_collection_with_their_denominators(evidence):
    out = kc.compute()
    incidents = out["aiops.incidents"]
    precision = out["aiops.root_cause_precision"]
    coverage = out["aiops.root_cause_coverage"]
    assert incidents["status"] == precision["status"] == coverage["status"] == "computed"
    assert incidents["denominator"] == coverage["denominator"] == 14
    assert incidents["numerator"] == 12 and incidents["value"] == pytest.approx(12 / 14)
    assert precision["denominator"] == coverage["numerator"] == 12
    assert precision["numerator"] == 12 and precision["value"] == 1.0
    assert (
        "log error" in incidents["definition"]
        and "not a confirmed cause" in precision["definition"]
    )
    assert "coverage" in precision["definition"]


def test_every_kpi_names_its_unit_definition_numerator_denominator_and_source(evidence):
    for name, entry in kc.compute().items():
        if entry["status"] != "computed":
            continue
        assert entry["area"] == name.split(".")[0], name
        assert entry["unit"] in ("ratio", "seconds", "percent"), name
        assert all(entry[k] for k in ("definition", "numerator_is", "denominator_is", "source")), (
            name
        )
        base = (
            Path(kc.__file__).parent.parent if entry["source"].startswith("research/") else kc.ROOT
        )
        assert (base / entry["source"]).exists(), name


def test_the_committed_catalog_computes_from_the_real_evidence_without_error():
    entries = kc.compute()  # the real repository evidence
    assert (
        entries["coverage.groups_executable"]["denominator"]
        >= entries["coverage.groups_executable"]["numerator"]
    )
    assert 0 <= entries["detectors.cells_scientifically_approved"]["value"] <= 1
    assert (
        entries["execution.groups_executed"]["numerator"] == 0
        or entries["execution.groups_executed"]["numerator"] > 0
    )


def test_the_command_line_writes_sorted_json_or_prints_it(tmp_path, capsys, evidence):
    out = tmp_path / "kpi.json"
    assert kc.main(["--output", str(out)]) == 0
    text = out.read_text()
    assert text == json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"
    assert kc.main([]) == 0
    assert capsys.readouterr().out == text
