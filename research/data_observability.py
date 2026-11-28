"""Data observability metrics of a pipeline stage, with units, semantics and bounded labels (#165).

``observe`` computes, from a Parquet stage written by the synthetic ELT, the measurements that
tell whether the data looks as expected, and ``emit`` records them through ``obs_metrics``
(OpenTelemetry, optional and failure-proof). ``CATALOG`` is the definition of every measurement
(unit, meaning, denominator), so a number is never read without its meaning.

| measurement | unit | meaning |
|---|---|---|
| rows | rows | number of rows of the stage |
| null_rate | ratio | missing values of a declared column over the rows of the stage |
| duplicate_key_rate | ratio | rows whose key repeats an earlier row over the rows of the stage |
| freshness | seconds | now minus the newest timestamp of the stage, never negative |
| volume_change | ratio | rows over the rows of the previous run, undefined without one |
| schema_drift | columns | declared columns missing, plus extra, plus columns of another type |

Labels are bounded: the only label is ``column`` and only the columns declared in ``EXPECTED``
appear; no run, trace or dataset identifier and no value of a row is ever a label. The
measurements describe the data of one stage of one run; they are not alert rates, and nothing here
infers a false-alert rate from logs. Synthetic data only: no benchmark view, no detector, no
scientific result. The module sits outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import obs_metrics

#: declared columns of the raw stage and their logical Arrow type
EXPECTED = {
    "order_id": "int64",
    "customer": "struct",
    "items": "list",
    "ts": "timestamp",
    "amount": "double",
    "note": "null",
}
KEY = "order_id"
TIMESTAMP = "ts"
CATALOG = {
    "rows": ("rows", "number of rows of the stage", "none"),
    "null_rate": ("ratio", "missing values of a declared column", "rows of the stage"),
    "duplicate_key_rate": ("ratio", "rows whose key repeats an earlier row", "rows of the stage"),
    "freshness": ("seconds", "now minus the newest timestamp of the stage", "none"),
    "volume_change": (
        "ratio",
        "rows over the rows of the previous run",
        "rows of the previous run",
    ),
    "schema_drift": (
        "columns",
        "missing, extra or retyped columns against the declaration",
        "none",
    ),
}


def _kind(arrow_type: Any) -> str:
    import pyarrow as pa

    for name, test in (
        ("struct", pa.types.is_struct),
        ("list", pa.types.is_list),
        ("timestamp", pa.types.is_timestamp),
        ("null", pa.types.is_null),
    ):
        if test(arrow_type):
            return name
    return str(arrow_type)


def observe(
    stage_file: Path, now: datetime | None = None, previous_rows: int | None = None
) -> dict[str, Any]:
    """The measurements of ``CATALOG`` for one Parquet stage; ``now`` defaults to the clock."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    table = pq.read_table(stage_file)
    rows = table.num_rows
    now = now or datetime.now(UTC)
    found = {field.name: _kind(field.type) for field in table.schema}
    drift = (
        len(set(EXPECTED) - set(found))
        + len(set(found) - set(EXPECTED))
        + sum(1 for name in EXPECTED if name in found and found[name] != EXPECTED[name])
    )
    nulls = {
        name: (table[name].null_count / rows if rows else 0.0) for name in EXPECTED if name in found
    }
    duplicates = 0.0
    if KEY in found and rows:
        duplicates = (rows - len(pc.unique(table[KEY]))) / rows
    freshness = None
    if TIMESTAMP in found and rows and table[TIMESTAMP].null_count < rows:
        newest = pc.max(table[TIMESTAMP]).as_py()
        freshness = max(0.0, (now - newest).total_seconds())
    return {
        "rows": rows,
        "null_rate": nulls,
        "duplicate_key_rate": duplicates,
        "freshness": freshness,
        "volume_change": None if not previous_rows else rows / previous_rows,
        "schema_drift": drift,
    }


def emit(measurements: dict[str, Any]) -> None:
    """Record the measurements as histogram observations; undefined ones are skipped."""
    obs_metrics.observe("etl.data.rows", measurements["rows"])
    for column, rate in measurements["null_rate"].items():
        obs_metrics.observe("etl.data.null_rate", rate, column=column)
    obs_metrics.observe("etl.data.duplicate_key_rate", measurements["duplicate_key_rate"])
    if measurements["freshness"] is not None:
        obs_metrics.observe("etl.data.freshness", measurements["freshness"])
    if measurements["volume_change"] is not None:
        obs_metrics.observe("etl.data.volume_change", measurements["volume_change"])
    obs_metrics.observe("etl.data.schema_drift", measurements["schema_drift"])
