"""Shared authoritative publication facts loader for paper, slides, and portfolio docs.

Reads committed repository evidence files (dataset registry v2 ledger, exposure inventory,
detector applicability matrix, pilot panel alternatives, verification claims, live observability
E2E report, Corpus v2 operational NLP and multimodal fusion evaluations, and KPI catalog) so the
manuscript, presentation deck, and case study derive shared counts from one single source of truth.

Outside the scientific fingerprint (ADR-0001); never runs detectors or accesses benchmark data.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import kpi_catalog

ROOT = Path(__file__).resolve().parent.parent

PATHS = {
    "ledger": "verification/evidence/dataset_registry_v2/utilization_ledger.json",
    "exposure": "verification/evidence/dataset_registry_v2/exposure_inventory.json",
    "applicability": "verification/evidence/dataset_registry_v2/detector_applicability.json",
    "pilot": "verification/evidence/dataset_registry_v2/pilot_panel_alternatives.json",
    "corpus_audit": "verification/evidence/dataset_registry_v2/corpus_technical_audit.json",
    "relational_keys": "verification/evidence/dataset_registry_v2/relational_keys.json",
    "claims": "verification/claims.json",
    "e2e": "docs/thesis-remediation/evidence/observability-e2e-2026-11-29/e2e_report.json",
    "nlp": "docs/thesis-remediation/evidence/operational-nlp-2026-11-29/nlp_evaluation.json",
    "fusion": (
        "docs/thesis-remediation/evidence/multimodal-fusion-2026-11-29/fusion_evaluation.json"
    ),
}


def _read_json(root: Path, rel: str) -> dict[str, Any]:
    return json.loads((root / rel).read_text())


def _read_optional(root: Path, rel: str) -> dict[str, Any] | None:
    target = root / rel
    return json.loads(target.read_text()) if target.is_file() else None


def load_facts(root: Path | None = None, *, include_aiops_v1: bool = True) -> dict[str, Any]:
    """Load consolidated authoritative metrics and counts from committed evidence files."""
    base = Path(root) if root is not None else ROOT
    ledger = _read_json(base, PATHS["ledger"])
    exposure = _read_json(base, PATHS["exposure"])
    applicability = _read_json(base, PATHS["applicability"])
    claims = _read_json(base, PATHS["claims"])
    e2e = _read_json(base, PATHS["e2e"])
    nlp = _read_json(base, PATHS["nlp"])
    fusion = _read_json(base, PATHS["fusion"])
    corpus_audit = _read_optional(base, PATHS["corpus_audit"])
    rel_keys = _read_optional(base, PATHS["relational_keys"])

    total = ledger["summary"]["total"]
    stages = total["stages"]
    cells = applicability["matrix"]
    tech_cells = sum(
        1
        for c in cells
        if c["status"] in ("supported_existing_adapter", "adapter_implemented_pending_approval")
    )
    approved_cells = sum(1 for c in cells if c.get("scientific") == "approved")
    rel_verified = (
        sum(
            1
            for k, v in rel_keys.items()
            if not k.startswith("_") and isinstance(v, dict) and v.get("status") == "ok"
        )
        if rel_keys
        else 0
    )
    audit_sum = corpus_audit["summary"] if corpus_audit else {}
    cohorts = corpus_audit["allocation_strategy"]["cohorts"] if corpus_audit else {}

    old_root = kpi_catalog.ROOT
    try:
        kpi_catalog.ROOT = base
        rec_cur, rec_tot = kpi_catalog._records_current()
        duckdb_s, _ = kpi_catalog._bench("duckdb", 100_000)
        spark_s, _ = kpi_catalog._bench("spark", 100_000)
        overhead_pct, _ = kpi_catalog._overhead("1000")
        aiops_v1: dict[str, Any] | None = None
        if include_aiops_v1:
            kpis = kpi_catalog.compute()
            aiops_v1 = {
                "incidents_covered": int(kpis["aiops.incidents"]["numerator"]),
                "incidents_total": int(kpis["aiops.incidents"]["denominator"]),
                "root_cause_precision": round(
                    float(kpis["aiops.root_cause_precision"]["value"]), 4
                ),
                "root_cause_coverage": round(float(kpis["aiops.root_cause_coverage"]["value"]), 4),
            }
    finally:
        kpi_catalog.ROOT = old_root

    cal = {
        cfg: fusion["configurations"][cfg]["strategies"]["calibrated_score_mean"]["test"]
        for cfg in ("data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid")
    }
    domains = {
        cfg: fusion["configurations"][cfg]["strategies"]["calibrated_score_mean"]["domain_recall"]
        for cfg in ("data_only", "logs_only", "metrics_traces", "all_telemetry", "hybrid")
    }

    return {
        "scientific_freeze_active": True,
        "readiness": {
            "groups_acquired": int(stages["acquired"]),
            "clusters_total": int(total["clusters"]),
            "participations": int(ledger["summary"]["participations"]),
            "groups_structurally_compatible": int(stages["structurally_compatible"]),
            "groups_executable": int(stages["executable"]),
            "groups_technically_executable": int(
                audit_sum.get("groups_technically_executable", stages["executable"])
            ),
            "groups_executed": int(stages["executed"]),
            "participations_dry_run_passed": int(audit_sum.get("participations_dry_run_passed", 0)),
            "participations_dry_run_total": int(audit_sum.get("participations_total", 0)),
            "relational_views_verified": int(rel_verified),
            "allocation_cohorts": cohorts,
            "clusters_outcome_exposed": len(exposure["inventory"]["outcome_exposed_clusters"]),
            "clusters_plumbing_exposed": int(total["previous_exposure"]),
            "detector_cells_total": len(cells),
            "detector_cells_technical": tech_cells,
            "detector_cells_approved": approved_cells,
            "by_category": {
                cat: {
                    "groups": int(info["groups"]),
                    "clusters": int(info["clusters"]),
                    "executable": int(info["stages"]["executable"]),
                    "natural_labels": int(info["natural_labels"]),
                }
                for cat, info in sorted(ledger["summary"]["by_category"].items())
            },
        },
        "verification": {
            "fast_tests": int(claims["fast"]["tests"]),
            "real_tests": int(claims["real_tests"]),
            "faults": int(claims["faults"]),
            "mutation_killed": int(claims["mutation"]["killed"]),
            "mutation_total": int(claims["mutation"]["total"]),
            "mutation_survived": int(claims["mutation"]["survived"]),
            "scientific_killed": int(claims["mutation"]["scientific_killed"]),
            "scientific_total": int(claims["mutation"]["scientific_total"]),
            "focused_records_current": int(rec_cur),
            "focused_records_total": int(rec_tot),
        },
        "observability": {
            "e2e_steps_verified": len(e2e["steps"]),
            "alerts_received": int(e2e["alerts_received"]),
            "screenshots": list(e2e["browser_screenshots"]),
            "duckdb_100k_s": duckdb_s,
            "spark_100k_s": spark_s,
            "telemetry_overhead_1k_pct": overhead_pct,
        },
        "aiops_v1": aiops_v1,
        "aiops_v2": {
            "corpus_version": nlp["corpus_version"],
            "episodes_total": sum(nlp["episodes"].values()),
            "episodes": dict(nlp["episodes"]),
            "nlp_word_logreg_macro_f1": nlp["classification"]["models"]["tfidf_word_logreg"][
                "test"
            ]["macro_f1"],
            "nlp_seen_macro_f1": nlp["classification"]["template_generalization"]["seen_templates"][
                "tfidf_word_logreg"
            ]["macro_f1"],
            "nlp_unseen_macro_f1": nlp["classification"]["template_generalization"][
                "unseen_templates"
            ]["tfidf_word_logreg"]["macro_f1"],
            "retrieval_mrr": nlp["retrieval"]["overall"]["mrr"],
            "retrieval_domain_mrr": nlp["retrieval"]["by_domain"]["mrr"],
            "fusion_test": cal,
            "fusion_domain_recall": domains,
            "missing_modality": dict(fusion["missing_modality_sensitivity"]),
            "reassessment": dict(fusion["v2_reassessment"]),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    text = json.dumps(load_facts(), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
