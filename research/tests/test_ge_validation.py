"""Great Expectations contract over a pipeline stage, with structured events (#147)."""

import json
import sys
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
pytest.importorskip("great_expectations")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ge_validation as gv  # noqa: E402
import obs_failures  # noqa: E402

N = 20


def _stage(tmp_path, order_ids=None, tiers=None, amounts=None, name="stage"):
    out = tmp_path / name
    (out / "raw").mkdir(parents=True)
    ids = list(range(N)) if order_ids is None else order_ids
    tiers = ["basic", "plus", "premium", None] * 5 if tiers is None else tiers
    amounts = [float(i + 1) for i in range(N)] if amounts is None else amounts
    table = pa.table(
        {
            "order_id": pa.array(ids, pa.int64()),
            "customer": pa.array([{"id": i, "tier": tiers[i]} for i in range(len(ids))]),
            "amount": pa.array(amounts, pa.float64()),
        }
    )
    pq.write_table(table, out / "raw" / "orders.parquet")
    return out


def _by_name(report):
    return {(o["expectation"], o["column"]): o for o in report["expectations"]}


def test_a_clean_stage_passes_every_expectation_and_writes_the_report(tmp_path):
    out = _stage(tmp_path)
    report = gv.validate_stage(out)
    assert report["success"] is True and report["rows"] == N and report["stage"] == "raw"
    assert all(o["success"] and o["unexpected"] == 0 for o in report["expectations"])
    assert [o["expectation"] for o in report["expectations"]] == [name for name, _ in gv.CONTRACT]
    path = out / "quality" / "ge_validation.json"
    assert path.read_text() == json.dumps(report, indent=1, sort_keys=True) + "\n"


def test_a_duplicated_key_fails_only_the_uniqueness_expectation(tmp_path):
    out = _stage(tmp_path, order_ids=[0, 0, *range(2, N)])
    with pytest.raises(obs_failures.DataQualityFailure) as error:
        gv.validate_stage(out)
    assert str(error.value) == "validation failed: ExpectColumnValuesToBeUnique(order_id)"
    report = json.loads((out / "quality" / "ge_validation.json").read_text())
    assert report["success"] is False
    failed = [k for k, o in _by_name(report).items() if not o["success"]]
    assert failed == [("ExpectColumnValuesToBeUnique", "order_id")]
    assert obs_failures.classify(error.value) == ("data_quality", False)


def test_an_amount_out_of_the_declared_range_and_an_undeclared_tier_are_found(tmp_path):
    amounts = [float(i + 1) for i in range(N)]
    amounts[3] = 5000.0
    tiers = ["basic", "plus", "gold", None] * 5
    out = _stage(tmp_path, tiers=tiers, amounts=amounts)
    with pytest.raises(obs_failures.DataQualityFailure) as error:
        gv.validate_stage(out)
    assert str(error.value) == (
        "validation failed: ExpectColumnValuesToBeInSet(tier), "
        "ExpectColumnValuesToBeBetween(amount)"
    )
    by = _by_name(json.loads((out / "quality" / "ge_validation.json").read_text()))
    assert by[("ExpectColumnValuesToBeBetween", "amount")]["unexpected"] == 1
    assert by[("ExpectColumnValuesToBeInSet", "tier")]["unexpected"] == 5


def test_too_many_missing_amounts_fail_the_missingness_expectation_but_a_few_do_not(tmp_path):
    few = [None, *[float(i) for i in range(1, N)]]
    assert gv.validate_stage(_stage(tmp_path, amounts=few, name="few"))["success"] is True
    many = [None] * 6 + [float(i) for i in range(6, N)]
    with pytest.raises(
        obs_failures.DataQualityFailure, match=r"ExpectColumnValuesToNotBeNull\(amount\)"
    ):
        gv.validate_stage(_stage(tmp_path, amounts=many, name="many"))


def test_a_null_key_fails_the_presence_expectation(tmp_path):
    with pytest.raises(
        obs_failures.DataQualityFailure, match=r"ExpectColumnValuesToNotBeNull\(order_id\)"
    ):
        gv.validate_stage(_stage(tmp_path, order_ids=[None, *range(1, N)]))


def test_without_fail_the_run_continues_and_the_report_carries_the_outcome(tmp_path):
    out = _stage(tmp_path, order_ids=[0, 0, *range(2, N)])
    report = gv.validate_stage(out, fail=False)
    assert report["success"] is False
    assert json.loads((out / "quality" / "ge_validation.json").read_text()) == report


def test_every_expectation_is_a_structured_event_with_the_failure_class_of_a_failed_one(
    tmp_path, caplog
):
    caplog.set_level("INFO", logger="etl.ge_validation")
    out = _stage(tmp_path, order_ids=[0, 0, *range(2, N)])
    gv.validate_stage(out, fail=False)
    records = [r for r in caplog.records if r.name == "etl.ge_validation"]
    events = [(r.getMessage(), r.stage) for r in records]
    assert events == [
        ("stage.completed", "ge.ExpectColumnValuesToNotBeNull.order_id"),
        ("stage.failed", "ge.ExpectColumnValuesToBeUnique.order_id"),
        ("stage.completed", "ge.ExpectColumnValuesToBeInSet.tier"),
        ("stage.completed", "ge.ExpectColumnValuesToBeBetween.amount"),
        ("stage.completed", "ge.ExpectColumnValuesToNotBeNull.amount"),
    ]
    failed = records[1]
    assert (failed.failure_class, failed.transient, failed.final_status) == (
        "data_quality",
        False,
        "failed",
    )
    assert failed.rows == 2
    assert records[0].rows == N


def test_a_stage_that_does_not_exist_is_a_processing_failure(tmp_path):
    with pytest.raises(obs_failures.ProcessingFailure, match="holds no raw stage to validate"):
        gv.validate_stage(tmp_path)
    with pytest.raises(obs_failures.ProcessingFailure, match="holds no staging stage to validate"):
        gv.validate_stage(_stage(tmp_path), stage="staging")


def test_the_contract_is_declared_not_learned():
    assert dict(gv.CONTRACT[2][1])["value_set"] == ["basic", "plus", "premium"]
    assert dict(gv.CONTRACT[3][1]) == {"column": "amount", "min_value": 0, "max_value": 500}
    assert dict(gv.CONTRACT[4][1])["mostly"] == 0.8


def test_the_report_names_its_engine_and_a_second_validation_overwrites_the_first(tmp_path):
    out = _stage(tmp_path)
    assert gv.validate_stage(out)["engine"] == "great_expectations"
    again = gv.validate_stage(out)  # the quality directory already exists
    assert json.loads((out / "quality" / "ge_validation.json").read_text()) == again


def test_the_missing_tier_of_an_order_without_a_customer_is_read_as_missing(tmp_path):
    out = tmp_path / "nocustomer"
    (out / "raw").mkdir(parents=True)
    table = pa.table(
        {
            "order_id": pa.array([0, 1], pa.int64()),
            "customer": pa.array(
                [None, {"id": 1, "tier": "basic"}],
                pa.struct([("id", pa.int64()), ("tier", pa.string())]),
            ),
            "amount": pa.array([1.0, 2.0], pa.float64()),
        }
    )
    pq.write_table(table, out / "raw" / "orders.parquet")
    frame = gv._frame(out / "raw" / "orders.parquet")
    assert list(frame.columns) == ["order_id", "amount", "tier"]
    assert frame["tier"].isna().tolist() == [True, False] and frame["tier"].iloc[1] == "basic"


def test_a_validation_of_an_empty_checked_count_is_not_reported_as_one_row(tmp_path):
    out = _stage(tmp_path)
    report = gv.validate_stage(out)
    assert report["rows"] == N and {o["checked"] for o in report["expectations"][:4]} == {N}


def test_each_expectation_is_counted_by_type_and_outcome_and_the_run_has_a_span(
    tmp_path, monkeypatch
):
    counts, spans = [], []
    monkeypatch.setattr(
        gv.obs_metrics, "count", lambda name, value=1, **a: counts.append((name, value, a))
    )

    import contextlib

    @contextlib.contextmanager
    def span(name, **attributes):
        spans.append((name, attributes))
        yield None

    monkeypatch.setattr(gv.obs_tracing, "span", span)
    gv.validate_stage(_stage(tmp_path, order_ids=[0, 0, *range(2, N)]), fail=False)
    assert spans == [("ge_validation.validate", {"stage": "raw"})]
    assert counts == [
        (
            "etl.dq.expectations",
            1,
            {"expectation": "ExpectColumnValuesToNotBeNull", "outcome": "passed"},
        ),
        (
            "etl.dq.expectations",
            1,
            {"expectation": "ExpectColumnValuesToBeUnique", "outcome": "failed"},
        ),
        (
            "etl.dq.expectations",
            1,
            {"expectation": "ExpectColumnValuesToBeInSet", "outcome": "passed"},
        ),
        (
            "etl.dq.expectations",
            1,
            {"expectation": "ExpectColumnValuesToBeBetween", "outcome": "passed"},
        ),
        (
            "etl.dq.expectations",
            1,
            {"expectation": "ExpectColumnValuesToNotBeNull", "outcome": "passed"},
        ),
    ]
