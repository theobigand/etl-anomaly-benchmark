"""Public-safe static JSON and media exporter for the interactive thesis explorer (#260).

Reads committed repository evidence files, ADRs, runbooks, benchmark tables, and publication
facts to build sanitized static JSON payloads under ``site/public/data/`` without ever reading
raw dataset views, leaking local filesystem paths, or exposing held-out labels or secrets.

Outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publication_facts as pf  # noqa: E402
import site_studies  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PUBLIC = ROOT / "site" / "public"
FORBIDDEN_PATTERNS = (
    "/Users/",
    "/home/",
    "C:\\Users\\",
    "BEGIN PRIVATE KEY",
    "ghp_",
    "AKIA",
    "data/experimental/",
)
ADR_TITLE = re.compile(r"^#\s+(.+)$", re.M)
ADR_STATUS = re.compile(r"^##\s+Status\s*\n+(.+)$", re.M)
ADR_DECISION = re.compile(r"^##\s+Decision\s*\n+(.+?)(?:\n##\s+|\Z)", re.M | re.S)
RUNBOOK_HEADING = re.compile(r"^#{2,3}\s+(\d+)\.\s+(.+)$", re.M)

PINNED_FINGERPRINTS = {
    "scientific": "00bc79c11881ea6d3ed811e632e39b1adeda2aed2be6d9ba1a464b1a9bf15d61",
    "measurement": "9cd603c619d15e17d3cbd9d14986b6f62bdb5611a5ba78fbd4d10ae8f4d7285d",
}

ARCHITECTURE_PLANES = [
    {
        "id": "scientific",
        "name": "Scientific Benchmark Plane (Frozen Core)",
        "boundary": (
            "Protected by recipe-2 SHA-256 fingerprint (ADR-0001). "
            "Never imports platform or observability packages."
        ),
        "nodes": [
            {
                "id": "src-detectors",
                "label": "17 Detectors (3 Rules, 8 Classical, 6 Neural)",
                "path": "src/etl_benchmark/",
            },
            {
                "id": "fault-injectors",
                "label": "Controlled Fault Operators (6 Row + 8 Batch + 5 Protocols)",
                "path": "experiments/ & research/fault_protocols.py",
            },
            {
                "id": "registry-v2",
                "label": "Dataset Registry v2 (235 Groups / 231 Clusters)",
                "path": "verification/evidence/dataset_registry_v2/",
            },
            {
                "id": "protocol-engine",
                "label": "Protocol Execution Engine (P-TAB..P-NEST, Freeze-Gated)",
                "path": "research/protocol_engine.py",
            },
        ],
    },
    {
        "id": "operational",
        "name": "Industrial ELT & Orchestration Plane",
        "boundary": (
            "Physically isolated under research/ and platform/; "
            "synthetic fixtures only while freeze holds."
        ),
        "nodes": [
            {
                "id": "airflow",
                "label": "Apache Airflow DAG Orchestration",
                "path": "platform/airflow/",
            },
            {
                "id": "duckdb-dbt",
                "label": "DuckDB + Arrow/Parquet + dbt Core",
                "path": "research/elt_duckdb.py",
            },
            {
                "id": "spark",
                "label": "Apache Spark Local ELT Backend",
                "path": "research/spark_elt.py",
            },
            {
                "id": "postgres",
                "label": "PostgreSQL Relational Integrity Store",
                "path": "research/pg_relational.py",
            },
            {
                "id": "gx",
                "label": "Great Expectations Declarative Contracts",
                "path": "research/ge_validation.py",
            },
            {
                "id": "mlflow",
                "label": "MLflow Tracking & Scientific Record Linkage",
                "path": "research/mlflow_link.py",
            },
        ],
    },
    {
        "id": "observability-aiops",
        "name": "Observability & Exploratory AIOps Plane",
        "boundary": (
            "Telemetry redacts ground truth (obs_redaction); "
            "AIOps runs on separate synthetic Corpus v2 protocol."
        ),
        "nodes": [
            {
                "id": "otel-alloy",
                "label": "structlog + OpenTelemetry -> Grafana Alloy",
                "path": "research/obs_tracing.py",
            },
            {
                "id": "lgtm",
                "label": "Loki + Tempo + Prometheus + Grafana 13.3",
                "path": "platform/observability/",
            },
            {
                "id": "aiops-nlp",
                "label": "Classical Local Operational NLP (TF-IDF, No LLMs)",
                "path": "research/operational_nlp.py",
            },
            {
                "id": "aiops-fusion",
                "label": "5-Configuration Multimodal Fusion & Root-Cause Ranking",
                "path": "research/multimodal_fusion.py",
            },
        ],
    },
]

ARCHITECTURE_EDGES = [
    {"from": "airflow", "to": "duckdb-dbt", "label": "schedules"},
    {"from": "airflow", "to": "spark", "label": "schedules"},
    {"from": "duckdb-dbt", "to": "gx", "label": "validates"},
    {"from": "duckdb-dbt", "to": "postgres", "label": "loads keys"},
    {"from": "duckdb-dbt", "to": "mlflow", "label": "logs run_id"},
    {"from": "airflow", "to": "otel-alloy", "label": "OTLP logs/traces/metrics"},
    {"from": "otel-alloy", "to": "lgtm", "label": "routes signals"},
    {"from": "lgtm", "to": "aiops-nlp", "label": "archived telemetry"},
    {"from": "lgtm", "to": "aiops-fusion", "label": "aligned features"},
    {"from": "registry-v2", "to": "protocol-engine", "label": "read-only dry runs"},
    {"from": "src-detectors", "to": "protocol-engine", "label": "scoring contract"},
]

TECHNOLOGY_STACK = [
    {
        "name": "Python 3.11 & Conda Lock",
        "layer": "Scientific Core",
        "adr": "ADR-0001",
        "role": "Pinned scientific runtime preserving exact SHA-256 fingerprint across replays.",
    },
    {
        "name": "PyOD & PyTorch",
        "layer": "Scientific Core",
        "adr": "ADR-0001",
        "role": "8 classical ML and 6 neural detectors scored under matched evaluation budgets.",
    },
    {
        "name": "Apache Airflow",
        "layer": "Orchestration",
        "adr": "ADR-0002",
        "role": "Schedules ELT DAGs, bounded retries, failure drills, and correlation IDs.",
    },
    {
        "name": "Apache Spark (Local)",
        "layer": "ELT Compute",
        "adr": "ADR-0003",
        "role": "Distributed-semantics mart backend verified for cross-engine equivalence.",
    },
    {
        "name": "DuckDB & Arrow/Parquet",
        "layer": "ELT Compute",
        "adr": "ADR-0004",
        "role": "Embedded columnar ELT engine for zero-overhead local staging and mart builds.",
    },
    {
        "name": "dbt Core (dbt-duckdb)",
        "layer": "Data Modeling",
        "adr": "ADR-0005",
        "role": "Declarative SQL staging, intermediate, and mart DAG with schema tests.",
    },
    {
        "name": "PostgreSQL",
        "layer": "Relational Store",
        "adr": "ADR-0006",
        "role": "Enforces primary/foreign-key constraints for referential-integrity drills.",
    },
    {
        "name": "Great Expectations",
        "layer": "Data Quality",
        "adr": "ADR-0007",
        "role": "Declarative contract validation compared fairly against learned detectors.",
    },
    {
        "name": "MLflow",
        "layer": "MLOps Tracking",
        "adr": "ADR-0008",
        "role": "Links pipeline runs, DAG runs, trace IDs, and artifact digests offline.",
    },
    {
        "name": "OpenTelemetry & structlog",
        "layer": "Instrumentation",
        "adr": "ADR-0009",
        "role": "Structured JSON events, parent-child traces, and metrics with redaction.",
    },
    {
        "name": "Grafana Alloy",
        "layer": "Telemetry Collector",
        "adr": "ADR-0010",
        "role": "Single OTLP/log collection pipeline decoupling producers from LGTM backends.",
    },
    {
        "name": "Grafana Loki",
        "layer": "Observability",
        "adr": "ADR-0011",
        "role": "Centralized structured log aggregation correlated by run_id and trace_id.",
    },
    {
        "name": "Grafana Tempo",
        "layer": "Observability",
        "adr": "ADR-0012",
        "role": "Distributed trace backend linking pipeline stages, Spark jobs, and drills.",
    },
    {
        "name": "Prometheus",
        "layer": "Observability",
        "adr": "ADR-0013",
        "role": "Scrapes reliability, data freshness, schema drift, and resource metrics.",
    },
    {
        "name": "Grafana 13.3.2",
        "layer": "Observability",
        "adr": "ADR-0014",
        "role": "Provisioned dashboards and webhook alerts with runbook deep links.",
    },
    {
        "name": "Drain3 & scikit-learn TF-IDF",
        "layer": "AIOps",
        "adr": "ADR-0016",
        "role": "Deterministic local log template mining and classical NLP (no LLMs).",
    },
    {
        "name": "mutmut 3.8 & pytest",
        "layer": "Verification",
        "adr": "ADR-0001",
        "role": "Risk-tiered L1-L4 mutation governance (80/90/95/98%) and 100% branch gates.",
    },
    {
        "name": "React 19 + TypeScript + Vite",
        "layer": "Interactive Explorer",
        "adr": "ADR-0015",
        "role": "Static publicly hosted thesis explorer synchronized with committed JSON.",
    },
]

PILOT_OPTIONS = [
    {
        "id": "A",
        "name": "Option A: Strict Exposure Hygiene, Single Primary Contrast",
        "pilot_clusters": 24,
        "exposure_rule": "Exclude all 57 outcome-exposed clusters",
        "holdout_floor_met": 95,
        "primary_comparisons_k": 1,
        "required_de_1_0": 64,
        "required_de_1_3": 84,
        "feasible_de_1_3": True,
        "note": ("Recommended strict-hygiene option: 84 <= 95 at DE=1.3 (k=3 requires 111 > 95)."),
    },
    {
        "id": "B",
        "name": "Option B: Maximize Strict Holdout Margin",
        "pilot_clusters": 16,
        "exposure_rule": "Exclude all 57 outcome-exposed clusters",
        "holdout_floor_met": 103,
        "primary_comparisons_k": 1,
        "required_de_1_0": 78,
        "required_de_1_3": 102,
        "feasible_de_1_3": True,
        "note": "Tight 1-cluster margin at DE=1.3 (102 <= 103); higher planning ratio r=1.55.",
    },
    {
        "id": "C",
        "name": "Option C: Three-Contrast Family with Stratified Sensitivity",
        "pilot_clusters": 24,
        "exposure_rule": "Exclude 5 plumbing groups; stratify 52 earlier-study groups",
        "holdout_floor_met": 119,
        "primary_comparisons_k": 3,
        "required_de_1_0": 85,
        "required_de_1_3": 111,
        "feasible_de_1_3": True,
        "note": (
            "Fits k=3 at DE=1.3 (111 <= 119) with mandatory unexposed-only sensitivity report."
        ),
    },
]

OBSERVABILITY_SCREENSHOTS = [
    {
        "id": "pipeline-overview",
        "title": "Pipeline Overview (Grafana 13.3.2)",
        "file": "media/grafana_pipeline_overview.png",
    },
    {
        "id": "pipeline-reliability",
        "title": "Pipeline Reliability & Alerting (Grafana 13.3.2)",
        "file": "media/grafana_pipeline_reliability_alerting.png",
    },
    {
        "id": "data-observability",
        "title": "Data Observability & Schema Drift (Grafana 13.3.2)",
        "file": "media/grafana_data_observability.png",
    },
]

BENCHMARK_CSV_FILES = {
    "credit_card": "benchmark_credit_card.csv",
    "cardio": "benchmark_cardio.csv",
    "water_quality": "benchmark_water_quality.csv",
    "synthetic": "synthetic_metrics.csv",
    "contamination_sweep": "contamination_sweep.csv",
}

BENCH_REL = "docs/thesis-remediation/evidence/backend-benchmark-2026-11-28/bench.json"
OVERHEAD_REL = "docs/thesis-remediation/evidence/telemetry-overhead-2026-11-28/overhead.json"
MATRIX_REL = "verification/evidence/coverage/group_coverage_matrix_2026-12-06.json"
E3_REL = (
    "verification/evidence/exploratory-e3-new-clusters-2026-12-05/analysis/"
    "extension_report_e3_2026-12-05.json"
)
OTHER_SOURCES_REL = (
    "verification/evidence/exploratory-e5-non-uci-2026-12-19/analysis/"
    "extension_report_best_case.json"
)
BATCH_PILOT_REL = "verification/evidence/batch_pilot_2026-12-19/estimation.json"
SCREENSHOTS_REL = "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/screenshots"
PUBLICATION_FILES = (
    "paper/main.pdf",
    "slides/thesis_progress.pdf",
    "slides/thesis_progress.html",
)
PUBLICATION_ASSET_DIRS = (
    ("slides/assets", "assets", "*.png"),
    ("slides/art/assets/web", "art/assets/web", "*"),
)


def assert_public_safe(text: str, label: str = "payload") -> None:
    """Fail closed if any sensitive token or local absolute path appears in exported text."""
    for token in FORBIDDEN_PATTERNS:
        if token in text:
            raise ValueError(f"forbidden public-export token {token!r} found in {label}")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def parse_adrs(adr_dir: Path) -> list[dict[str, str]]:
    """Extract structured ADR summaries (id, title, status, decision excerpt) from Markdown."""
    if not adr_dir.is_dir():
        return []
    out: list[dict[str, str]] = []
    for md_path in sorted(adr_dir.glob("ADR-*.md")):
        raw = md_path.read_text()
        title_m = ADR_TITLE.search(raw)
        status_m = ADR_STATUS.search(raw)
        dec_m = ADR_DECISION.search(raw)
        decision = " ".join(dec_m.group(1).split())[:360] if dec_m else ""
        parts = md_path.stem.split("-", 2)
        out.append(
            {
                "id": f"{parts[0]}-{parts[1]}",
                "slug": md_path.stem,
                "title": title_m.group(1).strip() if title_m else md_path.stem,
                "status": status_m.group(1).strip() if status_m else "Accepted",
                "decision": decision,
                "source_path": f"docs/architecture/adr/{md_path.name}",
            }
        )
    return out


def parse_runbooks(runbooks_md: Path) -> list[dict[str, Any]]:
    """Extract numbered operational runbook entries from ``docs/roadmap/RUNBOOKS.md``."""
    if not runbooks_md.is_file():
        return []
    raw = runbooks_md.read_text()
    matches = list(RUNBOOK_HEADING.finditer(raw))
    out: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        block = raw[start:end].strip()
        summary = " ".join(
            line.strip()
            for line in block.splitlines()[:4]
            if line.strip() and not line.startswith("#")
        )[:320]
        out.append(
            {
                "number": int(m.group(1)),
                "title": m.group(2).strip(),
                "summary": summary,
            }
        )
    return out


def _architecture_payload(root: Path) -> dict[str, Any]:
    return {
        "planes": ARCHITECTURE_PLANES,
        "edges": ARCHITECTURE_EDGES,
        "adrs": parse_adrs(root / "docs/architecture/adr"),
    }


def _technologies_payload(bench: dict[str, Any], overhead: dict[str, Any]) -> dict[str, Any]:
    return {
        "stack": TECHNOLOGY_STACK,
        "backend_benchmark": bench.get("summary", []),
        "telemetry_overhead": overhead.get("summary", {}),
    }


def _datasets_payload(audit: dict[str, Any]) -> dict[str, Any]:
    groups = [
        {
            "group_id": gid,
            "cluster_id": g["cluster_id"],
            "generating_system": g["generating_system"],
            "curator": g["curator"],
            "domain": g["domain"],
            "schema_family": g["schema_family"],
            "categories": g["categories"],
            "protocols": g["execution_pathways"]["protocols"],
            "modalities": g["data_modalities"],
            "applicable_units": g["applicable_units"],
            "natural_labels": g["native_labels"]["available"],
            "label_origin": g["native_labels"]["origin"],
            "outcome_exposed": g["exposure_restrictions"]["outcome_exposed"],
            "exposure_class": g["exposure_restrictions"]["exposure_class"],
            "unit_floor_met": g["structural_eligibility"]["unit_floor_met"],
            "allocation_role": g["confirmatory_eligibility"]["allocation_role"],
            "eligible_strict_unexposed": g["confirmatory_eligibility"]["eligible_strict_unexposed"],
            "technically_executable": g["utilization_status"]["readiness"][
                "technically_executable"
            ],
            "scientifically_approved": g["utilization_status"]["readiness"][
                "scientifically_approved"
            ],
            "executed": g["utilization_status"]["readiness"]["executed"],
            "technical_blockers": g["technical_blockers"],
            "schema_summary": g["schema"],
        }
        for gid, g in sorted(audit["groups"].items())
    ]
    return {
        "summary": audit["summary"],
        "allocation_strategy": audit["allocation_strategy"],
        "groups": groups,
    }


def _benchmark_payload(root: Path) -> dict[str, Any]:
    ev = root / "verification/evidence"
    v2 = ev / "dataset_registry_v2"
    return {
        "tables": {k: _read_csv(ev / fname) for k, fname in BENCHMARK_CSV_FILES.items()},
        "recall_matrix": _read_json(root / "slides/art/recall_matrix.json"),
        "pr_curves": _read_json(root / "slides/art/data/pr_curves.json"),
        "detector_applicability": _read_json(v2 / "detector_applicability.json"),
        "pilot_capacity": {"options": PILOT_OPTIONS},
    }


def _program_payload(root: Path) -> dict[str, Any]:
    """Group-level coverage matrix and the E1 against E3 recurrence of the tabular arms."""
    return {
        "matrix": _read_json(root / MATRIX_REL),
        "e3_recurrence": _recurrence(_read_json(root / E3_REL)["arms"]),
        "other_sources_recurrence": _recurrence(_read_json(root / OTHER_SOURCES_REL)["arms"]),
        "batch_pilot": _batch_pilot(_read_json(root / BATCH_PILOT_REL)),
        **site_studies.studies_payload(root),
    }


def _batch_pilot(estimation: dict[str, Any]) -> dict[str, Any]:
    primary = estimation["primary"]
    return {
        "clusters": primary["sources"],
        "mean": primary["bootstrap"]["mean"],
        "sigma": primary["sigma_hat"],
        "sigma_interval": primary["sigma_interval"],
        "required_at_estimate": primary["required_sources_at_sigma_hat"],
        "required_at_upper": primary["required_sources_at_sigma_upper"],
        "clusters_left": estimation["clusters_left_for_confirmation"],
        "confirmatory_supported": estimation["decision"]["confirmatory_supported"],
        "false_alert_rate": estimation["achieved_false_alert_rate"],
    }


def _recurrence(arms: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "arm": arm,
            "mean_old": body["old"]["analysis"]["mean"],
            "mean_new": body["new"]["analysis"]["mean"],
            "ci_old": body["old"]["analysis"]["bootstrap_ci95"],
            "ci_new": body["new"]["analysis"]["bootstrap_ci95"],
            "n_old": body["old"]["analysis"]["n"],
            "n_new": body["new"]["analysis"]["n"],
            "same_sign": body["recurrence"]["same_sign"],
        }
        for arm, body in arms.items()
        if arm.startswith("P-TAB|")
    ]


def _copy_glob(src_dir: Path, dst_dir: Path, pattern: str) -> None:
    if not src_dir.is_dir():
        return
    dst_dir.mkdir(parents=True, exist_ok=True)
    for item in sorted(src_dir.glob(pattern)):
        if item.is_file():
            shutil.copy2(item, dst_dir / item.name)


def export_all(
    root: Path = ROOT,
    public_dir: Path = DEFAULT_PUBLIC,
    *,
    copy_media: bool = True,
    copy_publications: bool = False,
) -> dict[str, int]:
    """Generate all public-safe JSON files and optionally copy media/publication artifacts."""
    data_dir = public_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    facts = pf.load_facts(root, include_aiops_v1=False)
    facts["fingerprints"] = dict(PINNED_FINGERPRINTS)
    audit = _read_json(root / pf.PATHS["corpus_audit"])
    e2e = _read_json(root / pf.PATHS["e2e"])
    nlp = _read_json(root / pf.PATHS["nlp"])
    fusion = _read_json(root / pf.PATHS["fusion"])
    bench = _read_json(root / BENCH_REL)
    overhead = _read_json(root / OVERHEAD_REL)

    payloads: dict[str, Any] = {
        "facts.json": facts,
        "datasets.json": _datasets_payload(audit),
        "architecture.json": _architecture_payload(root),
        "technologies.json": _technologies_payload(bench, overhead),
        "benchmark_results.json": _benchmark_payload(root),
        "observability_lab.json": {
            "e2e_report": e2e,
            "runbooks": parse_runbooks(root / "docs/roadmap/RUNBOOKS.md"),
            "screenshots": OBSERVABILITY_SCREENSHOTS,
        },
        "aiops_lab.json": {"nlp": nlp, "fusion": fusion},
        "exploratory_program.json": _program_payload(root),
    }

    written: dict[str, int] = {}
    for name, payload in payloads.items():
        text = json.dumps(payload, indent=1, sort_keys=True) + "\n"
        assert_public_safe(text, name)
        (data_dir / name).write_text(text)
        written[name] = len(text)

    if copy_media:
        _copy_glob(root / SCREENSHOTS_REL, public_dir / "media", "*.png")

    if copy_publications:
        dst_pub = public_dir / "publications"
        dst_pub.mkdir(parents=True, exist_ok=True)
        for rel in PUBLICATION_FILES:
            src = root / rel
            if src.is_file():
                shutil.copy2(src, dst_pub / src.name)
        for src_rel, dst_rel, pattern in PUBLICATION_ASSET_DIRS:
            _copy_glob(root / src_rel, dst_pub / dst_rel, pattern)

    return written


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--public-dir", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--no-media", action="store_true")
    parser.add_argument("--copy-publications", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    written = export_all(
        args.root,
        args.public_dir,
        copy_media=not args.no_media,
        copy_publications=args.copy_publications,
    )
    print(json.dumps({"exported": written}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
