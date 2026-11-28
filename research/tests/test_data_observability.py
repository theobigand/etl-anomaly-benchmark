"""Data observability measurements on fixtures: values, units and bounded labels (#165)."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_observability as do  # noqa: E402
import obs_metrics  # noqa: E402

NOW = datetime(2026, 1, 2, tzinfo=UTC)
CUSTOMER = pa.struct([("id", pa.int64()), ("tier", pa.string())])
ITEMS = pa.list_(pa.struct([("sku", pa.string()), ("qty", pa.int32())]))


def _stage(
    tmp_path, ids=(0, 1, 2, 3), amounts=(1.0, None, 3.0, 4.0), stamps=None, extra=None, drop=None
):
    n = len(ids)
    stamps = stamps if stamps is not None else [NOW - timedelta(hours=1 + i) for i in range(n)]
    columns = {
        "order_id": pa.array(ids, pa.int64()),
        "customer": pa.array([{"id": i, "tier": "basic"} for i in range(n)], CUSTOMER),
        "items": pa.array([[] for _ in range(n)], ITEMS),
        "ts": pa.array(stamps, pa.timestamp("us", tz="UTC")),
        "amount": pa.array(amounts, pa.float64()),
        "note": pa.array([None] * n, pa.null()),
    }
    columns.update(extra or {})
    for name in drop or ():
        del columns[name]
    path = tmp_path / "orders.parquet"
    pq.write_table(pa.table(columns), path)
    return path


def test_the_measurements_of_a_clean_stage_have_the_documented_values(tmp_path):
    m = do.observe(_stage(tmp_path), now=NOW, previous_rows=2)
    assert m["rows"] == 4
    assert m["null_rate"] == {
        "order_id": 0.0,
        "customer": 0.0,
        "items": 0.0,
        "ts": 0.0,
        "amount": 0.25,
        "note": 1.0,
    }
    assert m["duplicate_key_rate"] == 0.0
    assert m["freshness"] == 3600.0  # the newest timestamp is one hour old
    assert m["volume_change"] == 2.0 and m["schema_drift"] == 0


def test_repeated_keys_count_every_row_that_repeats_an_earlier_one(tmp_path):
    m = do.observe(_stage(tmp_path, ids=(1, 1, 1, 2)), now=NOW)
    assert m["duplicate_key_rate"] == 0.5  # two of four rows repeat the key of an earlier row


def test_freshness_is_the_age_of_the_newest_row_and_never_negative(tmp_path):
    stamps = [
        NOW - timedelta(days=2),
        NOW - timedelta(seconds=30),
        NOW - timedelta(days=1),
        NOW - timedelta(days=3),
    ]
    assert do.observe(_stage(tmp_path, stamps=stamps), now=NOW)["freshness"] == 30.0
    future = [NOW + timedelta(hours=1)] * 4
    assert do.observe(_stage(tmp_path, stamps=future), now=NOW)["freshness"] == 0.0


def test_freshness_is_undefined_when_every_timestamp_is_missing(tmp_path):
    assert do.observe(_stage(tmp_path, stamps=[None] * 4), now=NOW)["freshness"] is None


def test_the_volume_change_is_undefined_without_a_previous_run(tmp_path):
    path = _stage(tmp_path)
    assert do.observe(path, now=NOW)["volume_change"] is None
    assert do.observe(path, now=NOW, previous_rows=0)["volume_change"] is None
    assert do.observe(path, now=NOW, previous_rows=8)["volume_change"] == 0.5


def test_a_missing_extra_or_retyped_column_each_count_one_drift(tmp_path):
    assert do.observe(_stage(tmp_path, drop=["note"]), now=NOW)["schema_drift"] == 1
    extra = {"coupon": pa.array(["x"] * 4)}
    assert do.observe(_stage(tmp_path, extra=extra), now=NOW)["schema_drift"] == 1
    retyped = {"amount": pa.array([1, 2, 3, 4], pa.int64())}
    assert do.observe(_stage(tmp_path, extra=retyped), now=NOW)["schema_drift"] == 1
    both = _stage(
        tmp_path,
        extra={"coupon": pa.array(["x"] * 4), "amount": pa.array([1, 2, 3, 4])},
        drop=["note"],
    )
    assert do.observe(both, now=NOW)["schema_drift"] == 3


def test_the_null_rate_only_names_declared_columns(tmp_path):
    m = do.observe(_stage(tmp_path, extra={"coupon": pa.array([None] * 4, pa.string())}), now=NOW)
    assert "coupon" not in m["null_rate"] and set(m["null_rate"]) == set(do.EXPECTED)


def test_an_empty_stage_has_zero_rates_and_no_freshness(tmp_path):
    m = do.observe(_stage(tmp_path, ids=(), amounts=(), stamps=[]), now=NOW)
    assert m["rows"] == 0 and m["duplicate_key_rate"] == 0.0 and m["freshness"] is None
    assert set(m["null_rate"].values()) == {0.0}


def test_the_catalog_defines_unit_meaning_and_denominator_of_every_measurement():
    assert set(do.CATALOG) == {
        "rows",
        "null_rate",
        "duplicate_key_rate",
        "freshness",
        "volume_change",
        "schema_drift",
    }
    for unit, meaning, denominator in do.CATALOG.values():
        assert unit and meaning and denominator
    assert do.CATALOG["freshness"][0] == "seconds" and do.CATALOG["null_rate"][0] == "ratio"


def test_every_measurement_is_a_registered_metric_with_the_unit_of_the_catalog():
    pairs = {
        "rows": "etl.data.rows",
        "null_rate": "etl.data.null_rate",
        "duplicate_key_rate": "etl.data.duplicate_key_rate",
        "freshness": "etl.data.freshness",
        "volume_change": "etl.data.volume_change",
        "schema_drift": "etl.data.schema_drift",
    }
    units = {"rows": "{row}", "ratio": "1", "seconds": "s", "columns": "{column}"}
    for measurement, metric in pairs.items():
        kind, unit, _, labels = obs_metrics.METRICS[metric]
        assert kind == "histogram" and unit == units[do.CATALOG[measurement][0]]
        assert labels == (("column",) if measurement == "null_rate" else ())


def test_emit_records_each_defined_measurement_and_skips_the_undefined(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(
        do.obs_metrics, "observe", lambda name, value, **labels: seen.append((name, value, labels))
    )
    do.emit(do.observe(_stage(tmp_path), now=NOW))
    names = [n for n, _, _ in seen]
    assert names.count("etl.data.null_rate") == 6 and "etl.data.volume_change" not in names
    assert ("etl.data.rows", 4, {}) in seen and ("etl.data.freshness", 3600.0, {}) in seen
    assert ("etl.data.null_rate", 0.25, {"column": "amount"}) in seen
    assert ("etl.data.schema_drift", 0, {}) in seen and (
        "etl.data.duplicate_key_rate",
        0.0,
        {},
    ) in seen
    seen.clear()
    do.emit(do.observe(_stage(tmp_path, stamps=[None] * 4), now=NOW, previous_rows=2))
    names = [n for n, _, _ in seen]
    assert "etl.data.freshness" not in names and ("etl.data.volume_change", 2.0, {}) in seen


def test_emitting_through_the_real_metrics_module_never_raises_without_the_api(tmp_path):
    do.emit(do.observe(_stage(tmp_path), now=NOW))  # every name and label is registered and clean
