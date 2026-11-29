"""KPI catalog of the platform and the project, with denominators, from committed evidence (#185).

Every KPI has an identifier, an area, a unit, a definition, a numerator, a denominator and a
source file. ``compute`` reads the sources and returns, per KPI, the numerator, the denominator
and the ratio, or the reason it is not available. A ratio is never given without its denominator;
a KPI whose source does not exist yet is ``not_available`` with the reason, never zero. Nothing
here reads a benchmark view, fits a detector or produces a scientific result: the values are
counts and measurements already recorded in the evidence files.

Two rules the catalog keeps. A log error is not an independent incident: an incident KPI counts
incident records and injected incidents, never log lines. The AIOps KPIs are computed from the
seeded synthetic scenario collection of ``incident_catalog`` (a documented small collection, not
real operations) and the root-cause precision is always read with its coverage. A coverage figure
names its stage: a group that is *acquired* is not *executable*, and *executable* is not
*executed*, *evaluated* or *included*. Synthetic data only. The module sits outside the scientific
fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
REGISTRY = "verification/evidence/dataset_registry_v2"
LEDGER = f"{REGISTRY}/utilization_ledger.json"
EXPOSURE = f"{REGISTRY}/exposure_inventory.json"
MATRIX = f"{REGISTRY}/detector_applicability.json"
BENCH = "docs/thesis-remediation/evidence/backend-benchmark-2026-11-28/bench.json"
OVERHEAD = "docs/thesis-remediation/evidence/telemetry-overhead-2026-11-28/overhead.json"
E2E_REPORT = "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json"
NLP_EVAL = "docs/thesis-remediation/evidence/operational-nlp-2026-11-29/nlp_evaluation.json"
FUSION_EVAL = "docs/thesis-remediation/evidence/multimodal-fusion-2026-11-29/fusion_evaluation.json"
RECORDS = "docs/thesis-remediation/evidence"


def _json(path: str) -> Any:
    return json.loads((ROOT / path).read_text())


def _optional_json(path: str) -> Any | None:
    target = ROOT / path
    return json.loads(target.read_text()) if target.is_file() else None


def _stage(stage: str) -> tuple[int, int]:
    total = _json(LEDGER)["summary"]["total"]["stages"]
    return total[stage], total["acquired"]


def _clusters_exposed() -> tuple[int, int]:
    exposed = len(_json(EXPOSURE)["inventory"]["outcome_exposed_clusters"])
    return exposed, _json(LEDGER)["summary"]["total"]["clusters"]


def _cells(statuses: tuple[str, ...]) -> tuple[int, int]:
    cells = _json(MATRIX)["matrix"]
    return sum(c["status"] in statuses for c in cells), len(cells)


def _approved_cells() -> tuple[int, int]:
    cells = _json(MATRIX)["matrix"]
    return sum(c["scientific"] == "approved" for c in cells), len(cells)


def _bench(backend: str, rows: int) -> tuple[float, None]:
    for item in _json(BENCH)["summary"]:
        if item["backend"] == backend and item["rows"] == rows and item["telemetry"] == "off":
            return item["median_wall_s"], None
    raise KeyError(f"{backend} {rows}")


def _overhead(rows: str) -> tuple[float, None]:
    return _json(OVERHEAD)["summary"][rows]["overhead_wall_s_percent"], None


def _records_current() -> tuple[int, int]:
    """Focused measurement records whose recorded source hash is the hash of the source today."""
    current = total = 0
    for record in sorted((ROOT / RECORDS).glob("focused-*/measurement.json")):
        for module, entry in json.loads(record.read_text()).get("modules", {}).items():
            source = ROOT / module
            if not source.is_file():
                continue
            total += 1
            current += hashlib.sha256(source.read_bytes()).hexdigest() == entry["source_sha256"]
    return current, total


#: id -> (area, unit, definition, numerator, denominator, source, function)
AIOPS_SEED = 2
AIOPS_KINDS_REPEATS = 2


def _aiops() -> tuple[dict[str, Any], dict[str, Any]]:
    """Grouping and diagnosis of the seeded synthetic scenario collection (every kind twice)."""
    import tempfile

    import incident_catalog as ic
    import incident_correlation as icr
    import root_cause as rc

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "catalog"
        manifest = ic.generate(AIOPS_SEED, ic.KINDS * AIOPS_KINDS_REPEATS, out)
        events = ic.detector_view(out)
    incidents = icr.group(events)
    grouping = icr.score(incidents, manifest)
    diagnoses = [rc.diagnose(i, events) for i in incidents]
    return grouping, rc.evaluate(diagnoses, incidents, manifest)


def _incidents_covered() -> tuple[int, int]:
    grouping, _ = _aiops()
    covered = len(grouping["found"]) - len(grouping["split_incidents"])
    return covered if grouping["pure"] else 0, grouping["injected"]


def _root_cause_correct() -> tuple[int, int]:
    _, result = _aiops()
    diagnosed = result["diagnosed"]
    return round((result["top1_diagnosed"] or 0) * diagnosed), diagnosed


def _root_cause_coverage() -> tuple[int, int]:
    _, result = _aiops()
    return result["diagnosed"], result["injected"]


def _e2e_steps() -> tuple[float, float | None] | None:
    data = _optional_json(E2E_REPORT)
    if data is None:
        return None
    return float(len(data.get("steps", {}))), 11.0


def _v2_nlp_macro_f1() -> tuple[float, float | None] | None:
    data = _optional_json(NLP_EVAL)
    if data is None:
        return None
    val = float(data["classification"]["models"]["tfidf_word_logreg"]["test"]["macro_f1"])
    return round(val * 100.0, 2), None


def _v2_retrieval_mrr() -> tuple[float, float | None] | None:
    data = _optional_json(NLP_EVAL)
    if data is None:
        return None
    val = float(data["retrieval"]["overall"]["mrr"])
    return round(val * 100.0, 2), None


def _v2_hybrid_recall() -> tuple[float, float | None] | None:
    data = _optional_json(FUSION_EVAL)
    if data is None:
        return None
    val = float(
        data["configurations"]["hybrid"]["strategies"]["calibrated_score_mean"]["test"]["recall"]
    )
    return round(val * 100.0, 2), None


def _v2_hybrid_fab() -> tuple[float, float | None] | None:
    data = _optional_json(FUSION_EVAL)
    if data is None:
        return None
    val = float(
        data["configurations"]["hybrid"]["strategies"]["calibrated_score_mean"]["test"][
            "false_alert_burden_per_100"
        ]
    )
    return round(val, 2), None


KPIS: dict[str, tuple[str, str, str, str, str, str, Callable[[], tuple[float, float | None]]]] = {
    "coverage.groups_structurally_compatible": (
        "coverage",
        "ratio",
        "acquired groups whose view has the structure of their protocol",
        "groups structurally compatible",
        "acquired provenance groups",
        LEDGER,
        lambda: _stage("structurally_compatible"),
    ),
    "coverage.groups_executable": (
        "coverage",
        "ratio",
        "acquired groups that an adapter dry run accepts (not executed)",
        "groups executable",
        "acquired provenance groups",
        LEDGER,
        lambda: _stage("executable"),
    ),
    "execution.groups_executed": (
        "execution",
        "ratio",
        "acquired groups executed under the utilization protocol",
        "groups executed",
        "acquired provenance groups",
        LEDGER,
        lambda: _stage("executed"),
    ),
    "faults.clusters_outcome_exposed": (
        "faults",
        "ratio",
        "provenance clusters with detector outcomes in earlier studies",
        "clusters outcome-exposed",
        "provenance clusters",
        EXPOSURE,
        _clusters_exposed,
    ),
    "detectors.cells_with_a_technical_path": (
        "detectors",
        "ratio",
        "detector-unit cells that run (existing adapter or featurizer)",
        "cells supported or adapter implemented",
        "cells of the applicability matrix",
        MATRIX,
        lambda: _cells(("supported_existing_adapter", "adapter_implemented_pending_approval")),
    ),
    "detectors.cells_scientifically_approved": (
        "detectors",
        "ratio",
        "detector-unit cells approved for scientific use",
        "cells approved",
        "cells of the applicability matrix",
        MATRIX,
        _approved_cells,
    ),
    "cost.duckdb_elt_wall_100k_rows": (
        "cost",
        "seconds",
        "median wall time of the DuckDB ELT at 100,000 rows, telemetry off",
        "median wall seconds of three runs",
        "none (a value, not a ratio)",
        BENCH,
        lambda: _bench("duckdb", 100000),
    ),
    "cost.spark_mart_wall_100k_rows": (
        "cost",
        "seconds",
        "median wall time of the Spark mart container at 100,000 rows, telemetry off",
        "median wall seconds of three runs",
        "none (a value, not a ratio)",
        BENCH,
        lambda: _bench("spark", 100000),
    ),
    "telemetry.wall_overhead_1k_rows": (
        "telemetry",
        "percent",
        "wall-time overhead of telemetry on against off at 1,000 rows",
        "median wall on minus off, over off, times 100",
        "median wall off",
        OVERHEAD,
        lambda: _overhead("1000"),
    ),
    "reproducibility.focused_records_current": (
        "reproducibility",
        "ratio",
        "focused measurement records whose source hash is the hash of the source today",
        "records current",
        "records of existing modules",
        RECORDS,
        _records_current,
    ),
    "aiops.incidents": (
        "aiops",
        "ratio",
        "injected incidents of the seeded synthetic collection (every fault kind twice) "
        "covered by exactly one record "
        "(a log error is not an incident; a pure grouping is required)",
        "injected incidents covered by exactly one record",
        "injected incidents",
        "research/incident_catalog.py",
        _incidents_covered,
    ),
    "aiops.root_cause_precision": (
        "aiops",
        "ratio",
        "diagnosed incident records whose top-ranked cause is the injected cause "
        "(a ranked candidate, not a confirmed cause); abstentions are in the coverage KPI",
        "diagnosed records with the injected cause ranked first",
        "diagnosed records",
        "research/root_cause.py",
        _root_cause_correct,
    ),
    "aiops.root_cause_coverage": (
        "aiops",
        "ratio",
        "injected incidents with a diagnosed (not abstained) record; always read with the "
        "precision KPI",
        "injected incidents diagnosed",
        "injected incidents",
        "research/root_cause.py",
        _root_cause_coverage,
    ),
    "telemetry.e2e_steps_verified": (
        "telemetry",
        "ratio",
        "steps of the 11-step live Docker observability demonstration verified with artifacts",
        "steps verified live",
        "11 steps of the scenario",
        E2E_REPORT,
        _e2e_steps,
    ),
    "aiops.v2_nlp_macro_f1": (
        "aiops",
        "percent",
        "held-out test macro-F1 (percent) of train-fitted TF-IDF word logistic classifier "
        "on Corpus v2",
        "test macro-F1 times 100",
        "none (exploratory synthetic score)",
        NLP_EVAL,
        _v2_nlp_macro_f1,
    ),
    "aiops.v2_retrieval_mrr": (
        "aiops",
        "percent",
        "mean reciprocal rank (percent) of query-excluded historical incident retrieval "
        "on Corpus v2",
        "MRR times 100",
        "none (exploratory synthetic score)",
        NLP_EVAL,
        _v2_retrieval_mrr,
    ),
    "aiops.v2_hybrid_recall": (
        "aiops",
        "percent",
        "held-out test recall (percent) of hybrid data+telemetry calibrated score fusion "
        "on Corpus v2",
        "test recall times 100",
        "none (read with false alert burden)",
        FUSION_EVAL,
        _v2_hybrid_recall,
    ),
    "aiops.v2_hybrid_false_alert_rate": (
        "aiops",
        "percent",
        "false alerts per 100 non-incident test runs (percent) for hybrid calibrated score "
        "fusion on Corpus v2",
        "false alerts per 100 non-incident runs",
        "100 non-incident test runs",
        FUSION_EVAL,
        _v2_hybrid_fab,
    ),
}
#: areas the roadmap names whose source does not exist yet, with the reason
NOT_AVAILABLE = {
    "quality.operational_checks": "no data quality checks recorded over a series of runs",
}


def compute() -> dict[str, dict[str, Any]]:
    """Every KPI with its numerator, denominator and ratio, or why it is not available."""
    out: dict[str, dict[str, Any]] = {}
    for name, (area, unit, definition, numerator, denominator, source, function) in KPIS.items():
        got = function()
        if got is None:
            out[name] = {
                "area": area,
                "status": "not_available",
                "reason": f"evidence file {source} not present",
            }
            continue
        value, base = got
        out[name] = {
            "area": area,
            "unit": unit,
            "definition": definition,
            "numerator_is": numerator,
            "denominator_is": denominator,
            "source": source,
            "numerator": value,
            "denominator": base,
            "value": (value / base if base else None) if base is not None else value,
            "status": "computed",
        }
    for name, reason in NOT_AVAILABLE.items():
        out[name] = {"area": name.split(".")[0], "status": "not_available", "reason": reason}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    text = json.dumps(compute(), indent=1, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
