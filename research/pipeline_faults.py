"""Faults injected into an actual stage of the synthetic ELT pipeline, with a manifest (#149).

``inject`` copies the output of ``elt_duckdb.run_elt`` to a directory of its own and applies a
registered mechanism of ``fault_protocols`` to the ``raw`` stage of the copy: ``duplicate_rows``
(copies of existing orders are appended) or ``univariate_outlier`` (the amount of some orders is
multiplied). The original output is never touched, so an integrity fault only ever lives on an
isolated copy, and the copy must not lie inside the archived evidence paths. The seed fixes the
fault: the same arguments give the same rows and the same bytes.

``fault_manifest.json`` records the stage, mechanism, severity, the digest and row count of the
original and of the changed data, the ground truth (the positions of the faulty rows), the
behaviour a healthy pipeline is expected to show, and the limitations. The ground truth stays in
that file: it is never logged, never a metric attribute and never an MLflow tag or parameter, and
the faulty copy is named by the stage and the mechanism, not by anything that says which rows are
faulty.

``run_faulted`` then lets the dbt stage run over the faulty copy and records what it did: with the
declared dbt tests a healthy pipeline is expected to fail, naming the nodes that detect the fault.
The fault is synthetic and is never described as a natural incident. Only the ``raw`` stage and
two mechanisms are covered; a new mechanism needs a scientific definition first. Synthetic data
only: no benchmark view, no detector, no scientific result.
"""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any

import dbt_runner
import elt_duckdb
import fault_protocols as fp
import injection_validation_units as uv
import obs_events
import obs_failures

LOG = logging.getLogger("etl.pipeline_faults")
STAGE = "raw"
MECHANISMS = {
    "duplicate_rows": {
        "expected": "the unique test on the order key of stg_orders fails",
        "detecting": ("test.orders.unique_stg_orders_order_id.",),
    },
    "univariate_outlier": {
        "expected": "the dbt mart no longer equals the DuckDB mart and its singular test fails",
        "detecting": ("test.orders.mart_matches_the_elt_marts",),
    },
}
LIMITATIONS = (
    "one stage (raw) and two registered mechanisms",
    "a synthetic fault on synthetic data, not a natural incident",
    "the dbt tests are the only detectors; no learned detector reads this data",
)


class FaultError(ValueError):
    """The request cannot be injected as asked."""


def _digest(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def _apply(frame: Any, mechanism: str, k: int, seed: int, factor: float) -> tuple[Any, list[int]]:
    if mechanism == "duplicate_rows":
        return fp.inject_duplicates(frame, k, seed)
    candidates = [i for i, value in enumerate(frame["amount"]) if value == value]  # not null
    return fp.inject_scale(frame, "amount", k, factor, seed, candidates)


def inject(
    elt_out: Path, dest: Path, mechanism: str, k: int, seed: int, factor: float = 10.0
) -> dict[str, Any]:
    """Write the faulty copy of ``elt_out`` to ``dest`` and return the manifest."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    if mechanism not in MECHANISMS:
        raise FaultError(f"unknown mechanism {mechanism!r}; choose one of {', '.join(MECHANISMS)}")
    elt_out, dest = Path(elt_out).resolve(), elt_duckdb.check_output_dir(Path(dest)).resolve()
    if dest == elt_out or elt_out in dest.parents or dest in elt_out.parents:
        raise FaultError("the faulty copy must be a directory of its own, apart from the original")
    original = elt_out / STAGE / "orders.parquet"
    if not original.is_file():
        raise FaultError(f"{elt_out} holds no {STAGE} stage; run elt_duckdb first")
    work = dest.with_name(dest.name + ".partial")
    shutil.rmtree(work, ignore_errors=True)
    try:
        shutil.copytree(elt_out, work)
        table = pq.read_table(original)
        frame = table.to_pandas()
        changed, rows = _apply(frame, mechanism, k, seed, factor)
        target = work / STAGE / "orders.parquet"
        pq.write_table(
            pa.Table.from_pandas(changed, schema=table.schema, preserve_index=False), target
        )
        manifest = {
            "stage": STAGE,
            "mechanism": mechanism,
            "severity": {
                "count": k,
                **({"factor": factor} if mechanism == "univariate_outlier" else {}),
            },
            "seed": seed,
            "original": {"sha256": _digest(original), "rows": table.num_rows},
            "changed": {"sha256": _digest(target), "rows": len(changed)},
            "ground_truth": {"rows": rows},
            "validation": {
                "failed": uv.validate_pipeline(mechanism, frame, changed, rows, factor).failed
            },
            "expected_behaviour": MECHANISMS[mechanism]["expected"],
            "limitations": list(LIMITATIONS),
            "synthetic": True,
        }
        (work / "faults").mkdir()
        (work / "faults" / "fault_manifest.json").write_text(
            json.dumps(manifest, indent=1, sort_keys=True) + "\n"
        )
        shutil.rmtree(dest, ignore_errors=True)
        work.rename(dest)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return manifest


def run_faulted(
    elt_out: Path, dest: Path, mechanism: str, k: int, seed: int, dbt: str | None = None
) -> dict[str, Any]:
    """Inject, run dbt over the faulty copy and record whether the pipeline noticed.

    The returned summary leaves out the ground truth; ``noticed`` is true when dbt failed on a node
    that the manifest names as a detector of the mechanism.
    """
    manifest = inject(elt_out, dest, mechanism, k, seed)
    obs_events.emit(LOG, "stage.started", stage="fault_check")
    observed: dict[str, Any]
    try:
        dbt_runner.run_dbt(Path(dest), dbt)
        observed = {"failed_nodes": [], "outcome": "passed"}
    except dbt_runner.DbtError as error:
        failure_class, _ = obs_failures.classify(error)
        text = str(error)
        failed = sorted(part.strip() for part in text.rsplit(": ", 1)[-1].split(","))
        observed = {"failed_nodes": failed, "outcome": "failed", "failure_class": failure_class}
    detecting = MECHANISMS[mechanism]["detecting"]
    detected = any(node.startswith(detecting) for node in observed["failed_nodes"])
    manifest["observed"] = {**observed, "noticed": detected}
    path = Path(dest) / "faults" / "fault_manifest.json"
    path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    obs_events.emit(LOG, "stage.completed", stage="fault_check")
    return {k_: v for k_, v in manifest.items() if k_ != "ground_truth"}
