"""Great Expectations as an operational data quality check on a pipeline stage (#147).

``validate_stage`` reads the ``raw`` Parquet stage written by ``elt_duckdb.run_elt`` and runs a
declared contract of Great Expectations (GX 1.24, the version of the research lock, ADR-0007) over
it: the order key is present and unique, the tier is one of the declared values when it is given,
the amount lies in the declared range, and at least 80 percent of the amounts are given. The
contract is written down in ``CONTRACT``; nothing in it is learned from the data it checks.

Every expectation is a structured event of the platform's schema (``stage.completed`` or
``stage.failed`` with ``failure_class=data_quality`` and the number of unexpected values in
``rows``), so validation outcomes reach the logs, Loki and the failure taxonomy without a new
event schema. The report is written to ``<dir>/quality/ge_validation.json``. With ``fail=True``
(the policy of the pipeline) a violated contract raises ``obs_failures.DataQualityFailure`` after
the report is written: a failed check never looks like a success. With ``fail=False`` the run
continues and the report carries the outcome.

This is an operational tool. As a scientific detector baseline the GX wrapper of
``etl_benchmark.quality`` learns its expectations from the training data, a different information
access; ``docs/roadmap/GX_QUALITY.md`` states what each comparator sees. Synthetic data only: no
benchmark view, no detector, no scientific result. The module sits outside the scientific
fingerprint (ADR-0001).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import obs_events
import obs_failures
import obs_metrics
import obs_tracing

LOG = logging.getLogger("etl.ge_validation")
TIERS = ["basic", "plus", "premium"]
CONTRACT = (
    ("ExpectColumnValuesToNotBeNull", {"column": "order_id"}),
    ("ExpectColumnValuesToBeUnique", {"column": "order_id"}),
    ("ExpectColumnValuesToBeInSet", {"column": "tier", "value_set": TIERS}),
    ("ExpectColumnValuesToBeBetween", {"column": "amount", "min_value": 0, "max_value": 500}),
    ("ExpectColumnValuesToNotBeNull", {"column": "amount", "mostly": 0.8}),
)


def _frame(stage_file: Path) -> Any:
    import pyarrow.parquet as pq

    table = pq.read_table(stage_file)
    frame = table.select(["order_id", "amount"]).to_pandas()
    frame["tier"] = [c["tier"] if c is not None else None for c in table["customer"].to_pylist()]
    return frame


def run_contract(frame: Any) -> list[dict[str, Any]]:
    """Run ``CONTRACT`` over a pandas frame and return one outcome per expectation."""
    import great_expectations as gx
    from great_expectations import expectations as gxe

    context = gx.get_context(mode="ephemeral")
    batch = (
        context.data_sources.add_pandas(name="pandas")
        .add_dataframe_asset(name="asset")
        .add_batch_definition_whole_dataframe(name="batch")
        .get_batch(batch_parameters={"dataframe": frame})
    )
    outcomes = []
    for name, arguments in CONTRACT:
        result = batch.validate(getattr(gxe, name)(**arguments))
        outcomes.append(
            {
                "expectation": name,
                "column": arguments["column"],
                "success": bool(result.success),
                "checked": int(result.result.get("element_count") or 0),
                "unexpected": int(result.result.get("unexpected_count") or 0),
            }
        )
    return outcomes


def _emit(outcome: dict[str, Any]) -> None:
    stage = f"ge.{outcome['expectation']}.{outcome['column']}"
    if outcome["success"]:
        obs_events.emit(LOG, "stage.completed", stage=stage, rows=outcome["checked"])
    else:
        obs_events.emit(
            LOG,
            "stage.failed",
            stage=stage,
            rows=outcome["unexpected"],
            failure_class="data_quality",
            transient=False,
            final_status="failed",
        )


def validate_stage(directory: Path, stage: str = "raw", fail: bool = True) -> dict[str, Any]:
    """Validate ``<directory>/<stage>/orders.parquet`` against ``CONTRACT`` and write the report."""
    with obs_tracing.span("ge_validation.validate", stage=stage):
        return _validate(Path(directory), stage, fail)


def _validate(directory: Path, stage: str, fail: bool) -> dict[str, Any]:
    source = directory / stage / "orders.parquet"
    if not source.is_file():
        raise obs_failures.ProcessingFailure(f"{directory} holds no {stage} stage to validate")
    outcomes = run_contract(_frame(source))
    for outcome in outcomes:
        _emit(outcome)
        obs_metrics.count(
            "etl.dq.expectations",
            expectation=outcome["expectation"],
            outcome="passed" if outcome["success"] else "failed",
        )
    failed = [f"{o['expectation']}({o['column']})" for o in outcomes if not o["success"]]
    report = {
        "stage": stage,
        "engine": "great_expectations",
        "rows": outcomes[0]["checked"],
        "success": not failed,
        "expectations": outcomes,
    }
    (directory / "quality").mkdir(exist_ok=True)
    (directory / "quality" / "ge_validation.json").write_text(
        json.dumps(report, indent=1, sort_keys=True) + "\n"
    )
    if failed and fail:
        raise obs_failures.DataQualityFailure(f"validation failed: {', '.join(failed)}")
    return report
