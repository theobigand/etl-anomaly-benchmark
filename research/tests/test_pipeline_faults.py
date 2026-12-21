"""Faults injected into the raw stage of the synthetic pipeline, with a manifest (#149)."""

import json
import sys
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dbt_runner  # noqa: E402
import obs_redaction  # noqa: E402
import pipeline_faults as pf  # noqa: E402

ROWS = 40


@pytest.fixture
def elt_out(tmp_path):
    """The raw stage of an ELT output, written directly (no DuckDB needed)."""
    out = tmp_path / "elt"
    (out / "raw").mkdir(parents=True)
    table = pa.table(
        {
            "order_id": pa.array(range(ROWS), pa.int64()),
            "customer": pa.array([{"id": i, "tier": "basic"} for i in range(ROWS)]),
            "amount": pa.array([None if i % 10 == 0 else float(i + 1) for i in range(ROWS)]),
        }
    )
    pq.write_table(table, out / "raw" / "orders.parquet")
    (out / "manifest.json").write_text(json.dumps({"run_id": "elt-run"}))
    return out


def _rows(path):
    return pq.read_table(path / "raw" / "orders.parquet").to_pylist()


def test_duplicates_append_copies_of_existing_orders_to_an_isolated_copy(elt_out, tmp_path):
    before = (elt_out / "raw" / "orders.parquet").read_bytes()
    manifest = pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 3, seed=5)
    assert (elt_out / "raw" / "orders.parquet").read_bytes() == before  # the original is untouched
    rows = _rows(tmp_path / "faulty")
    assert len(rows) == ROWS + 3 and manifest["changed"]["rows"] == ROWS + 3
    assert manifest["ground_truth"]["rows"] == [ROWS, ROWS + 1, ROWS + 2]
    keys = [r["order_id"] for r in rows]
    assert len(set(keys)) == ROWS and len(keys) == ROWS + 3  # copies repeat existing keys


def test_an_outlier_multiplies_the_amount_of_orders_that_had_one(elt_out, tmp_path):
    manifest = pf.inject(elt_out, tmp_path / "faulty", "univariate_outlier", 4, seed=2, factor=10.0)
    old, new = _rows(elt_out), _rows(tmp_path / "faulty")
    changed = [i for i in range(ROWS) if old[i]["amount"] != new[i]["amount"]]
    assert changed == manifest["ground_truth"]["rows"] and len(changed) == 4
    assert all(
        old[i]["amount"] is not None and new[i]["amount"] == old[i]["amount"] * 10 for i in changed
    )
    assert manifest["severity"] == {"count": 4, "factor": 10.0}


def test_the_manifest_records_what_the_issue_requires_and_is_on_disk(elt_out, tmp_path):
    manifest = pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 2, seed=1)
    on_disk = json.loads((tmp_path / "faulty" / "faults" / "fault_manifest.json").read_text())
    assert on_disk == manifest
    assert {
        "stage",
        "mechanism",
        "severity",
        "seed",
        "original",
        "changed",
        "ground_truth",
        "expected_behaviour",
        "limitations",
        "synthetic",
        "validation",
    } == set(manifest)
    assert manifest["stage"] == "raw" and manifest["synthetic"] is True
    assert manifest["original"]["sha256"] != manifest["changed"]["sha256"]
    assert manifest["original"]["rows"] == ROWS
    assert manifest["expected_behaviour"] == pf.MECHANISMS["duplicate_rows"]["expected"]
    assert any("not a natural incident" in text for text in manifest["limitations"])


def test_the_same_seed_gives_the_same_fault_and_the_same_bytes(elt_out, tmp_path):
    one = pf.inject(elt_out, tmp_path / "a", "univariate_outlier", 3, seed=9)
    two = pf.inject(elt_out, tmp_path / "b", "univariate_outlier", 3, seed=9)
    assert one == two
    other = pf.inject(elt_out, tmp_path / "c", "univariate_outlier", 3, seed=10)
    assert other["ground_truth"] != one["ground_truth"]


def test_unusable_requests_are_refused_before_anything_is_written(elt_out, tmp_path):
    with pytest.raises(pf.FaultError, match="^unknown mechanism 'nope'; choose one of "):
        pf.inject(elt_out, tmp_path / "x", "nope", 1, seed=1)
    with pytest.raises(pf.FaultError, match="directory of its own"):
        pf.inject(elt_out, elt_out, "duplicate_rows", 1, seed=1)
    with pytest.raises(pf.FaultError, match="directory of its own"):
        pf.inject(elt_out, elt_out / "inside", "duplicate_rows", 1, seed=1)
    with pytest.raises(pf.FaultError, match="holds no raw stage"):
        pf.inject(tmp_path / "empty", tmp_path / "y", "duplicate_rows", 1, seed=1)
    with pytest.raises(pf.elt_duckdb.ArchivedPathError):
        pf.inject(
            elt_out, pf.elt_duckdb.ROOT / "verification" / "evidence" / "f", "duplicate_rows", 1, 1
        )
    assert not (tmp_path / "x").exists() and not (tmp_path / "y").exists()


def test_more_faults_than_candidates_leaves_no_partial_directory(elt_out, tmp_path):
    with pytest.raises(Exception, match="faults requested"):
        pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", ROWS + 1, seed=1)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["elt"]


def _dbt_failing(nodes, failure=dbt_runner.DbtDataTestFailure):
    def run(out, dbt):
        raise failure(f"dbt build failed (exit 1): {', '.join(nodes)}")

    return run


def test_the_pipeline_notices_a_fault_when_dbt_fails_on_a_detecting_node(
    elt_out, tmp_path, monkeypatch
):
    monkeypatch.setattr(
        pf.dbt_runner, "run_dbt", _dbt_failing(["test.orders.unique_stg_orders_order_id.abc123"])
    )
    summary = pf.run_faulted(elt_out, tmp_path / "faulty", "duplicate_rows", 2, seed=3)
    assert summary["observed"] == {
        "failed_nodes": ["test.orders.unique_stg_orders_order_id.abc123"],
        "outcome": "failed",
        "failure_class": "data_quality",
        "noticed": True,
    }
    assert "ground_truth" not in summary
    on_disk = json.loads((tmp_path / "faulty" / "faults" / "fault_manifest.json").read_text())
    assert on_disk["observed"]["noticed"] is True and "ground_truth" in on_disk


def test_a_failure_on_an_unrelated_node_is_not_noticing_the_fault(elt_out, tmp_path, monkeypatch):
    monkeypatch.setattr(pf.dbt_runner, "run_dbt", _dbt_failing(["test.orders.something_else.abc"]))
    summary = pf.run_faulted(elt_out, tmp_path / "faulty", "duplicate_rows", 2, seed=3)
    assert summary["observed"]["noticed"] is False and summary["observed"]["outcome"] == "failed"


def test_a_pipeline_that_passes_over_the_fault_has_not_noticed_it(elt_out, tmp_path, monkeypatch):
    monkeypatch.setattr(pf.dbt_runner, "run_dbt", lambda out, dbt: {})
    summary = pf.run_faulted(elt_out, tmp_path / "faulty", "univariate_outlier", 2, seed=3)
    assert summary["observed"] == {"failed_nodes": [], "outcome": "passed", "noticed": False}


def test_the_ground_truth_never_reaches_logs_names_or_the_returned_summary(
    elt_out, tmp_path, monkeypatch, caplog
):
    caplog.set_level("INFO", logger="etl.pipeline_faults")
    monkeypatch.setattr(
        pf.dbt_runner, "run_dbt", _dbt_failing(["test.orders.mart_matches_the_elt_marts"])
    )
    summary = pf.run_faulted(elt_out, tmp_path / "faulty", "univariate_outlier", 4, seed=2)
    truth = json.loads((tmp_path / "faulty" / "faults" / "fault_manifest.json").read_text())[
        "ground_truth"
    ]["rows"]
    assert len(truth) == 4
    telemetry = json.dumps(
        [r.__dict__.get("stage") for r in caplog.records] + [r.getMessage() for r in caplog.records]
    )
    assert str(truth) not in telemetry and not obs_redaction.GROUND_TRUTH.search(telemetry)
    names = [p.name for p in (tmp_path / "faulty").rglob("*")]
    assert not [n for n in names if obs_redaction.GROUND_TRUTH_NAME.search(n)]
    assert not [k for k in summary if obs_redaction.GROUND_TRUTH_NAME.search(k)]
    assert str(truth) not in json.dumps(summary)


def test_the_duplicated_rows_are_the_ones_the_seed_chooses(elt_out, tmp_path):
    pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 3, seed=5)
    chosen = pf.fp.choose_within(list(range(ROWS)), 3, 5)
    copies = [r["order_id"] for r in _rows(tmp_path / "faulty")[ROWS:]]
    assert copies == chosen


def test_the_default_factor_and_the_severity_of_each_mechanism_are_recorded(elt_out, tmp_path):
    outlier = pf.inject(elt_out, tmp_path / "a", "univariate_outlier", 2, seed=1)
    assert outlier["severity"] == {"count": 2, "factor": 10.0}
    duplicates = pf.inject(elt_out, tmp_path / "b", "duplicate_rows", 2, seed=1)
    assert duplicates["severity"] == {"count": 2}


def test_the_faulty_copy_keeps_the_schema_and_adds_no_index_column(elt_out, tmp_path):
    pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 2, seed=1)
    original = pq.read_table(elt_out / "raw" / "orders.parquet").schema
    assert pq.read_table(tmp_path / "faulty" / "raw" / "orders.parquet").schema == original


def test_the_manifest_file_is_sorted_json_with_one_space_indent(elt_out, tmp_path, monkeypatch):
    manifest = pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 2, seed=1)
    path = tmp_path / "faulty" / "faults" / "fault_manifest.json"
    assert path.read_text() == json.dumps(manifest, indent=1, sort_keys=True) + "\n"
    monkeypatch.setattr(pf.dbt_runner, "run_dbt", lambda out, dbt: {})
    pf.run_faulted(elt_out, tmp_path / "second", "duplicate_rows", 2, seed=1)
    second = json.loads((tmp_path / "second" / "faults" / "fault_manifest.json").read_text())
    text = (tmp_path / "second" / "faults" / "fault_manifest.json").read_text()
    assert text == json.dumps(second, indent=1, sort_keys=True) + "\n"


def test_the_error_messages_are_exact(elt_out, tmp_path):
    names = ", ".join(pf.MECHANISMS)
    with pytest.raises(pf.FaultError) as unknown:
        pf.inject(elt_out, tmp_path / "x", "nope", 1, seed=1)
    assert str(unknown.value) == f"unknown mechanism 'nope'; choose one of {names}"
    with pytest.raises(pf.FaultError) as same:
        pf.inject(elt_out, elt_out, "duplicate_rows", 1, seed=1)
    assert (
        str(same.value) == "the faulty copy must be a directory of its own, apart from the original"
    )


def test_the_work_directory_is_the_partial_sibling_and_a_stale_one_is_replaced(
    elt_out, tmp_path, monkeypatch
):
    stale = tmp_path / "faulty.partial"
    stale.mkdir()
    (stale / "old.txt").write_text("x")
    removed = []
    real = pf.shutil.rmtree

    def spy(path, **kwargs):
        removed.append((Path(path), kwargs))
        return real(path, **kwargs)

    monkeypatch.setattr(pf.shutil, "rmtree", spy)
    pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 1, seed=1)
    assert removed[0] == (stale, {"ignore_errors": True})
    assert not stale.exists() and not (tmp_path / "faulty" / "old.txt").exists()


def test_a_failure_before_the_copy_exists_is_not_masked_by_the_cleanup(
    elt_out, tmp_path, monkeypatch
):
    def broken(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(pf.shutil, "copytree", broken)
    with pytest.raises(RuntimeError, match="^disk full$"):
        pf.inject(elt_out, tmp_path / "faulty", "duplicate_rows", 1, seed=1)


def test_run_faulted_uses_the_seed_the_destination_and_the_given_dbt(
    elt_out, tmp_path, monkeypatch
):
    seen = {}

    def run(out, dbt):
        seen["args"] = (out, dbt)
        return {}

    monkeypatch.setattr(pf.dbt_runner, "run_dbt", run)
    pf.run_faulted(elt_out, tmp_path / "faulty", "duplicate_rows", 2, seed=4, dbt="my-dbt")
    assert seen["args"] == (tmp_path / "faulty", "my-dbt")
    again = pf.inject(elt_out, tmp_path / "again", "duplicate_rows", 2, seed=4)
    manifest = json.loads((tmp_path / "faulty" / "faults" / "fault_manifest.json").read_text())
    assert manifest["ground_truth"] == again["ground_truth"]


def test_every_failed_node_is_listed_in_order_and_the_stage_events_are_emitted(
    elt_out, tmp_path, monkeypatch, caplog
):
    caplog.set_level("INFO", logger="etl.pipeline_faults")
    nodes = ["test.orders.z.1", "test.orders.mart_matches_the_elt_marts", "test.orders.a.2"]
    monkeypatch.setattr(pf.dbt_runner, "run_dbt", _dbt_failing(nodes))
    summary = pf.run_faulted(elt_out, tmp_path / "faulty", "univariate_outlier", 2, seed=3)
    assert summary["observed"]["failed_nodes"] == sorted(nodes)
    events = [(r.getMessage(), r.stage) for r in caplog.records]
    assert events == [("stage.started", "fault_check"), ("stage.completed", "fault_check")]
