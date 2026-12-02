"""Unit tests for the shared publication_facts loader."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kpi_catalog as kc  # noqa: E402
import publication_facts as pf  # noqa: E402


def _write(root: Path, rel: str, obj: object) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(obj))


def _make_fixture(tmp_path: Path) -> Path:
    _write(
        tmp_path,
        pf.PATHS["ledger"],
        {
            "summary": {
                "participations": 12,
                "total": {
                    "clusters": 9,
                    "previous_exposure": 1,
                    "stages": {
                        "acquired": 10,
                        "structurally_compatible": 9,
                        "executable": 4,
                        "executed": 0,
                    },
                },
                "by_category": {
                    "C1": {
                        "groups": 6,
                        "clusters": 5,
                        "natural_labels": 0,
                        "stages": {"executable": 2},
                    },
                    "C3": {
                        "groups": 4,
                        "clusters": 4,
                        "natural_labels": 1,
                        "stages": {"executable": 2},
                    },
                },
            }
        },
    )
    _write(
        tmp_path,
        pf.PATHS["exposure"],
        {"inventory": {"outcome_exposed_clusters": ["c1", "c2", "c3"]}},
    )
    _write(
        tmp_path,
        pf.PATHS["applicability"],
        {
            "matrix": [
                {"status": "supported_existing_adapter", "scientific": "pending"},
                {"status": "adapter_implemented_pending_approval", "scientific": "pending"},
                {"status": "scientifically_inappropriate", "scientific": "inappropriate"},
                {"status": "adapter_implemented_pending_approval", "scientific": "approved"},
            ]
        },
    )
    _write(
        tmp_path,
        pf.PATHS["claims"],
        {
            "faults": 23,
            "real_tests": 3,
            "fast": {"tests": 1292},
            "mutation": {
                "killed": 4980,
                "total": 5102,
                "survived": 122,
                "scientific_killed": 1927,
                "scientific_total": 2014,
            },
        },
    )
    _write(
        tmp_path,
        pf.PATHS["e2e"],
        {
            "steps": {"s1": "ok", "s2": "ok"},
            "alerts_received": 1,
            "browser_screenshots": ["g1.png", "g2.png"],
        },
    )
    _write(
        tmp_path,
        pf.PATHS["nlp"],
        {
            "corpus_version": "2.0.0",
            "episodes": {"train": 100, "val": 30, "test": 30},
            "classification": {
                "models": {"tfidf_word_logreg": {"test": {"macro_f1": 0.51}}},
                "template_generalization": {
                    "seen_templates": {"tfidf_word_logreg": {"macro_f1": 0.72}},
                    "unseen_templates": {"tfidf_word_logreg": {"macro_f1": 0.21}},
                },
            },
            "retrieval": {"overall": {"mrr": 0.55}, "by_domain": {"mrr": 0.78}},
        },
    )
    cfgs = {}
    for cfg, rec in (
        ("data_only", 0.4),
        ("logs_only", 0.8),
        ("metrics_traces", 0.7),
        ("all_telemetry", 0.85),
        ("hybrid", 1.0),
    ):
        cfgs[cfg] = {
            "strategies": {
                "calibrated_score_mean": {
                    "test": {"recall": rec, "false_alert_burden_per_100": 10.0},
                    "domain_recall": {"silent_data_quality": rec},
                }
            }
        }
    _write(
        tmp_path,
        pf.PATHS["fusion"],
        {
            "configurations": cfgs,
            "missing_modality_sensitivity": {"complete_recall": 1.0, "missing_recall": 0.95},
            "v2_reassessment": {"deterministic_replay_ok": True},
        },
    )
    _write(
        tmp_path,
        kc.BENCH,
        {
            "summary": [
                {"backend": "duckdb", "rows": 100000, "telemetry": "off", "median_wall_s": 0.57},
                {"backend": "spark", "rows": 100000, "telemetry": "off", "median_wall_s": 4.97},
            ]
        },
    )
    _write(tmp_path, kc.OVERHEAD, {"summary": {"1000": {"overhead_wall_s_percent": 8.23}}})
    src = tmp_path / "research" / "x.py"
    src.parent.mkdir(parents=True)
    src.write_text("x = 1\n")
    _write(
        tmp_path,
        f"{kc.RECORDS}/focused-x/measurement.json",
        {
            "modules": {
                "research/x.py": {"source_sha256": hashlib.sha256(src.read_bytes()).hexdigest()}
            }
        },
    )
    return tmp_path


def test_load_facts_consolidates_all_authoritative_sources_from_fixture(tmp_path):
    root = _make_fixture(tmp_path)
    old_root = kc.ROOT
    facts = pf.load_facts(root)
    assert old_root == kc.ROOT
    assert facts["scientific_freeze_active"] is True
    assert facts["readiness"] == {
        "groups_acquired": 10,
        "clusters_total": 9,
        "participations": 12,
        "groups_structurally_compatible": 9,
        "groups_executable": 4,
        "groups_technically_executable": 4,
        "groups_executed": 0,
        "participations_dry_run_passed": 0,
        "participations_dry_run_total": 0,
        "relational_views_verified": 0,
        "allocation_cohorts": {},
        "clusters_outcome_exposed": 3,
        "clusters_plumbing_exposed": 1,
        "detector_cells_total": 4,
        "detector_cells_technical": 3,
        "detector_cells_approved": 1,
        "by_category": {
            "C1": {"groups": 6, "clusters": 5, "executable": 2, "natural_labels": 0},
            "C3": {"groups": 4, "clusters": 4, "executable": 2, "natural_labels": 1},
        },
    }
    assert facts["verification"] == {
        "fast_tests": 1292,
        "real_tests": 3,
        "faults": 23,
        "mutation_killed": 4980,
        "mutation_total": 5102,
        "mutation_survived": 122,
        "scientific_killed": 1927,
        "scientific_total": 2014,
        "focused_records_current": 1,
        "focused_records_total": 1,
    }
    assert facts["observability"] == {
        "e2e_steps_verified": 2,
        "alerts_received": 1,
        "screenshots": ["g1.png", "g2.png"],
        "duckdb_100k_s": 0.57,
        "spark_100k_s": 4.97,
        "telemetry_overhead_1k_pct": 8.23,
    }
    assert facts["aiops_v1"] == {
        "incidents_covered": 12,
        "incidents_total": 14,
        "root_cause_precision": 1.0,
        "root_cause_coverage": 0.8571,
    }
    assert facts["aiops_v2"]["corpus_version"] == "2.0.0"
    assert facts["aiops_v2"]["episodes_total"] == 160
    assert facts["aiops_v2"]["nlp_word_logreg_macro_f1"] == 0.51
    assert facts["aiops_v2"]["nlp_seen_macro_f1"] == 0.72
    assert facts["aiops_v2"]["nlp_unseen_macro_f1"] == 0.21
    assert facts["aiops_v2"]["retrieval_mrr"] == 0.55
    assert facts["aiops_v2"]["retrieval_domain_mrr"] == 0.78
    assert facts["aiops_v2"]["fusion_test"]["hybrid"]["recall"] == 1.0
    assert facts["aiops_v2"]["fusion_domain_recall"]["data_only"]["silent_data_quality"] == 0.4
    assert facts["aiops_v2"]["missing_modality"] == {"complete_recall": 1.0, "missing_recall": 0.95}
    assert facts["aiops_v2"]["reassessment"] == {"deterministic_replay_ok": True}


def test_load_facts_and_cli_work_on_real_repository(tmp_path, capsys):
    real = pf.load_facts()
    assert real["readiness"]["groups_acquired"] == 235
    assert real["readiness"]["groups_technically_executable"] == 235
    assert real["readiness"]["groups_executable"] == 47
    assert real["readiness"]["groups_executed"] == 0
    assert real["readiness"]["participations_dry_run_passed"] == 245
    assert real["readiness"]["participations_dry_run_total"] == 246
    assert real["readiness"]["relational_views_verified"] == 37
    assert len(real["readiness"]["allocation_cohorts"]) == 5
    assert real["readiness"]["clusters_outcome_exposed"] == 57
    assert real["observability"]["e2e_steps_verified"] == 11
    assert real["aiops_v2"]["episodes_total"] == 960

    out = tmp_path / "nested" / "facts.json"
    assert pf.main(["--output", str(out)]) == 0
    txt = out.read_text()
    parsed = json.loads(txt)
    assert txt == json.dumps(parsed, indent=2, sort_keys=True) + "\n"
    assert parsed == real

    assert pf.main([]) == 0
    assert capsys.readouterr().out == txt


def test_load_facts_without_aiops_v1_skips_kpi_compute(tmp_path, monkeypatch):
    _make_fixture(tmp_path)

    def _boom():
        raise AssertionError("kpi_catalog.compute must not run when include_aiops_v1=False")

    monkeypatch.setattr(kc, "compute", _boom)
    facts = pf.load_facts(tmp_path, include_aiops_v1=False)
    assert facts["aiops_v1"] is None
    assert facts["observability"]["duckdb_100k_s"] == 0.57
    assert facts["observability"]["spark_100k_s"] == 4.97
    assert facts["observability"]["telemetry_overhead_1k_pct"] == 8.23
    assert facts["verification"]["focused_records_current"] == 1
    assert facts["verification"]["focused_records_total"] == 1


def test_load_facts_reads_optional_corpus_audit_and_relational_keys(tmp_path):
    root = _make_fixture(tmp_path)
    _write(
        root,
        pf.PATHS["corpus_audit"],
        {
            "summary": {
                "groups_technically_executable": 9,
                "participations_dry_run_passed": 11,
                "participations_total": 12,
            },
            "allocation_strategy": {"cohorts": {"unit_pilot_candidate": {"clusters": 3}}},
        },
    )
    _write(
        root,
        pf.PATHS["relational_keys"],
        {
            "_unmodelled": ["x"],
            "v1": {"status": "ok"},
            "v2": {"status": "mismatch"},
            "v3": "not-a-dict",
        },
    )
    facts = pf.load_facts(root, include_aiops_v1=False)
    r = facts["readiness"]
    assert r["groups_technically_executable"] == 9
    assert r["participations_dry_run_passed"] == 11
    assert r["participations_dry_run_total"] == 12
    assert r["relational_views_verified"] == 1
    assert r["allocation_cohorts"] == {"unit_pilot_candidate": {"clusters": 3}}
