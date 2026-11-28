"""The synthetic ELT mart on Spark in local mode, compared with DuckDB (#144, #150, ADR-0003).

Engineering workload on seeded synthetic data only: it reads no benchmark view, fits no detector
and touches no scientific result. ``run_spark`` reads the ``raw`` Parquet stage written by
``elt_duckdb.run_elt``, computes the same mart per customer tier with Spark SQL in local mode,
writes it as Parquet next to a manifest (Spark version, application id, SQL hash, row count,
output digests) and returns the rows. DuckDB stays the reference backend; Spark replaces no
validated transform and no claim of scalability is made.

``compare`` is the cross-engine equivalence report of #150: the marts are equivalent when they
hold the same tiers (the missing tier included), identical counts and sums of units, and amounts
within a stated relative tolerance. Every difference is recorded, never hidden, and the known
engine behaviour is listed as accepted with its reason: the position of the null group in an
ascending sort (DuckDB places nulls last, Spark first) and floating-point summation order. A
different column set or type, a missing or extra row, or a count or amount outside the tolerance
is not accepted and makes the marts not equivalent.

A failed run leaves ``spark_failure.json`` (application id, error class, a scrubbed and bounded
message) so the failure can be retrieved for the observability work (#164); nothing is reported as
a success. PySpark is an optional dependency (ADR-0003, a JVM is needed) imported lazily. The
module sits outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import shutil
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import elt_duckdb
import obs_events
import obs_failures
import obs_logging
import obs_metrics
import obs_redaction
import obs_tracing

LOG = logging.getLogger("etl.spark_elt")
SQL = (
    "select customer.tier as tier, count(*) as orders, "
    "cast(sum(aggregate(transform(items, i -> i.qty), 0, (a, x) -> a + x)) as bigint) as units, "
    "sum(amount) as amount from orders group by customer.tier order by customer.tier"
)
COLUMNS = ("tier", "orders", "units", "amount")
AMOUNT_TOLERANCE = 1e-9  # relative, for sums of doubles in a different order
MESSAGE_LIMIT = 300
ACCEPTED = {
    "ordering": "ascending sorts place the null group last in DuckDB and first in Spark",
    "float_summation": "sums of doubles differ in the last bits when the summation order differs",
}


class SparkError(obs_failures.ProcessingFailure):
    """A Spark stage failed on valid input (failure class ``processing``)."""


class SparkUnavailable(SparkError):
    """PySpark or a JVM is missing: a permanent infrastructure failure."""

    failure_class = "infrastructure"


def session(master: str = "local[1]") -> Any:
    """A local Spark session with one partition for shuffles and no web UI."""
    try:
        from pyspark.sql import SparkSession
    except ImportError as error:
        raise SparkUnavailable(
            "pyspark is not installed; install the optional group: pip install --group spark"
        ) from error
    return (
        SparkSession.builder.master(master)
        .appName("etl-spark-elt")
        .config("spark.sql.shuffle.partitions", "1")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )


def _rows(frame: Any) -> list[dict[str, Any]]:
    return [row.asDict() for row in frame.collect()]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _failure_text(error: BaseException) -> str:
    return obs_redaction.scrub(str(error).splitlines()[0] if str(error) else "")[:MESSAGE_LIMIT]


def run_spark(
    elt_out: Path,
    out: Path,
    factory: Callable[[], Any] = session,
) -> dict[str, Any]:
    """Compute the mart on Spark; write it and its manifest under ``out``; return the manifest."""
    with obs_tracing.span("spark_elt.run"):
        obs_events.emit(LOG, "stage.started", stage="spark_mart")
        try:
            manifest = _run_spark(elt_out, out, factory)
        except BaseException:
            obs_metrics.count("etl.spark.runs", outcome="failure")
            raise
        obs_events.emit(LOG, "stage.completed", stage="spark_mart", rows=manifest["rows"])
    obs_metrics.count("etl.spark.runs", outcome="success")
    obs_metrics.count("etl.rows.processed", manifest["rows"], stage="spark")
    return manifest


def _run_spark(elt_out: Path, out: Path, factory: Callable[[], Any]) -> dict[str, Any]:
    elt_out, out = Path(elt_out), elt_duckdb.check_output_dir(Path(out))
    raw = elt_out / "raw" / "orders.parquet"
    if not raw.is_file():
        raise SparkError(f"{elt_out} holds no raw stage; run elt_duckdb first")
    work = out.with_name(out.name + ".partial")
    shutil.rmtree(work, ignore_errors=True)
    spark = factory()
    application = spark.sparkContext.applicationId
    try:
        spark.read.parquet(str(raw)).createOrReplaceTempView("orders")
        frame = spark.sql(SQL)
        work.mkdir(parents=True)
        frame.coalesce(1).write.mode("overwrite").parquet(str(work / "mart"))
        parts = sorted((work / "mart").glob("part-*.parquet"))
        written = spark.read.parquet(str(work / "mart"))
        rows = _rows(written)
        reference = elt_out / "marts" / "orders_by_tier.parquet"
        report = None
        if reference.is_file():
            expected = spark.read.parquet(str(reference))
            report = compare(_rows(expected), rows, _types(expected), _types(written))
            (work / "equivalence.json").write_text(
                json.dumps(report, indent=1, sort_keys=True) + "\n"
            )
        manifest = {
            "engine": {"spark": spark.version, "master": spark.sparkContext.master},
            "application_id": application,
            "sql_sha256": hashlib.sha256(SQL.encode()).hexdigest(),
            "rows": len(rows),
            "output": {"path": "mart", "sha256": [_sha256(p) for p in parts]},
            "equivalent": None if report is None else report["equivalent"],
        }
        (work / "spark_manifest.json").write_text(
            json.dumps(manifest, indent=1, sort_keys=True) + "\n"
        )
        shutil.rmtree(out, ignore_errors=True)
        work.rename(out)
    except BaseException as error:
        shutil.rmtree(work, ignore_errors=True)
        out.mkdir(parents=True, exist_ok=True)
        (out / "spark_failure.json").write_text(
            json.dumps(
                {
                    "application_id": application,
                    "error_class": type(error).__name__,
                    "message": _failure_text(error),
                },
                indent=1,
                sort_keys=True,
            )
            + "\n"
        )
        if isinstance(error, SparkError):
            raise
        raise SparkError(f"Spark stage failed: {type(error).__name__}") from error
    finally:
        spark.stop()
    manifest["result"] = rows
    return manifest


def _types(frame: Any) -> dict[str, str]:
    return {name: kind for name, kind in frame.dtypes}


def _key(row: Mapping[str, Any]) -> Any:
    return row["tier"]


def compare(
    reference: Sequence[Mapping[str, Any]],
    candidate: Sequence[Mapping[str, Any]],
    reference_types: Mapping[str, str],
    candidate_types: Mapping[str, str],
    tolerance: float = AMOUNT_TOLERANCE,
) -> dict[str, Any]:
    """The equivalence report of two marts; every difference is recorded."""
    differences: list[dict[str, Any]] = []
    if dict(reference_types) != dict(candidate_types):
        differences.append(
            {
                "kind": "schema",
                "accepted": False,
                "reference": dict(reference_types),
                "candidate": dict(candidate_types),
            }
        )
    ref = {_key(r): r for r in reference}
    cand = {_key(r): r for r in candidate}
    for tier in sorted(set(ref) ^ set(cand), key=lambda t: (t is None, str(t))):
        differences.append(
            {
                "kind": "row",
                "accepted": False,
                "tier": tier,
                "in": "reference" if tier in ref else "candidate",
            }
        )
    for tier in sorted(set(ref) & set(cand), key=lambda t: (t is None, str(t))):
        for column in ("orders", "units"):
            if ref[tier][column] != cand[tier][column]:
                differences.append(
                    {
                        "kind": column,
                        "accepted": False,
                        "tier": tier,
                        "reference": ref[tier][column],
                        "candidate": cand[tier][column],
                    }
                )
        a, b = ref[tier]["amount"], cand[tier]["amount"]
        if a is None or b is None:
            if a is not b:
                differences.append(
                    {
                        "kind": "amount",
                        "accepted": False,
                        "tier": tier,
                        "reference": a,
                        "candidate": b,
                    }
                )
        elif a != b:
            close = math.isclose(a, b, rel_tol=tolerance, abs_tol=0.0)
            differences.append(
                {
                    "kind": "float_summation" if close else "amount",
                    "accepted": close,
                    "tier": tier,
                    "reference": a,
                    "candidate": b,
                    **({"reason": ACCEPTED["float_summation"]} if close else {}),
                }
            )
    if [_key(r) for r in reference] != [_key(r) for r in candidate] and not any(
        d["kind"] == "row" for d in differences
    ):
        differences.append(
            {
                "kind": "ordering",
                "accepted": True,
                "reference": [_key(r) for r in reference],
                "candidate": [_key(r) for r in candidate],
                "reason": ACCEPTED["ordering"],
            }
        )
    return {
        "equivalent": all(d["accepted"] for d in differences),
        "tolerances": {"amount_relative": tolerance, "orders": "exact", "units": "exact"},
        "differences": differences,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--elt-out", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    obs_logging.configure()
    obs_events.attach()
    obs_redaction.attach()
    obs_events.adopt()  # identifiers an orchestrator exported (ETL_CORR_*)

    def run() -> int:
        manifest = run_spark(Path(args.elt_out), Path(args.out))
        print(
            json.dumps(
                {k: v for k, v in manifest.items() if k != "result"}, indent=1, sort_keys=True
            )
        )
        return 0 if manifest["equivalent"] is not False else 1

    return obs_failures.run_guarded(run, stage="spark_elt", logger=LOG)


if __name__ == "__main__":
    raise SystemExit(main())
