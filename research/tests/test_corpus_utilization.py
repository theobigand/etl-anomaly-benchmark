"""Tests for corpus-wide 235-group technical audit and allocation strategy."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import corpus_utilization as cu  # noqa: E402


def _make_evidence(tmp_path: Path) -> Path:
    ev = tmp_path / "ev"
    ev.mkdir()

    def _readiness(tech=True, approved=False):
        return {
            "acquired": True,
            "structurally_compatible": True,
            "technically_assessed": True,
            "adapter_ready": tech,
            "runner_ready": tech,
            "technically_executable": tech,
            "scientifically_approved": approved,
            "scientifically_authorized": False,
            "executed": False,
            "evaluated": False,
            "included": False,
            "excluded": False,
        }

    def _stages(approved=False):
        return {
            "acquired": {"status": "yes", "reason": ""},
            "structurally_compatible": {"status": "yes", "reason": ""},
            "executable": {"status": "yes" if approved else "no", "reason": ""},
            "executed": {"status": "no", "reason": ""},
            "evaluated": {"status": "no", "reason": ""},
            "included": {"status": "no", "reason": ""},
            "excluded": {"status": "no", "reason": ""},
        }

    groups = {
        "g_pilot": {
            "categories": ["C3"],
            "cluster": "c_pilot",
            "views": ["v_pilot"],
            "protocols": ["P-TS"],
            "participations": [
                {"category": "C3", "protocol": "P-TS", "detection_unit": "time_window"}
            ],
            "fault_operators": {"unit_level": {"P-TS": ["drift"]}, "temporal_batch": ["drift"]},
            "detectors": {"temporal_batch": ["zscore"], "unit_level": []},
            "natural_labels": False,
            "label_origin": ["controlled_injection"],
            "previous_exposure": False,
            "paths": [
                {"path": "temporal_batch", "status": "registered", "dry_run": "ok"},
                {"path": "unit_level", "status": "pending_unit_approval", "dry_run": "ok"},
            ],
            "readiness": _readiness(True, True),
            "stages": _stages(True),
            "evidence_level": "adapter_dry_run",
        },
        "g_holdout": {
            "categories": ["C5", "C6"],
            "cluster": "c_holdout",
            "views": ["v_holdout"],
            "protocols": ["P-NEST", "P-REL"],
            "participations": [
                {"category": "C5", "protocol": "P-REL", "detection_unit": "relationship"},
                {"category": "C6", "protocol": "P-NEST", "detection_unit": "nested_path"},
            ],
            "fault_operators": {
                "unit_level": {"P-REL": ["fk"], "P-NEST": ["path"]},
                "temporal_batch": [],
            },
            "detectors": {"temporal_batch": [], "unit_level": []},
            "natural_labels": True,
            "label_origin": ["natural"],
            "previous_exposure": False,
            "paths": [
                {"path": "temporal_batch", "status": "registered", "dry_run": "not_applicable"},
                {"path": "unit_level", "status": "pending_unit_approval", "dry_run": "partial"},
            ],
            "readiness": _readiness(True, False),
            "stages": _stages(False),
            "evidence_level": "metadata_only",
        },
        "g_exposed": {
            "categories": ["C1"],
            "cluster": "c_exposed",
            "views": ["v_exp"],
            "protocols": ["P-TAB"],
            "participations": [{"category": "C1", "protocol": "P-TAB", "detection_unit": "row"}],
            "fault_operators": {"unit_level": {"P-TAB": ["null"]}, "temporal_batch": []},
            "detectors": {"temporal_batch": [], "unit_level": []},
            "natural_labels": True,
            "label_origin": ["natural"],
            "previous_exposure": True,
            "paths": [
                {"path": "temporal_batch", "status": "registered", "dry_run": "not_applicable"},
                {"path": "unit_level", "status": "pending_unit_approval", "dry_run": "ok"},
            ],
            "readiness": _readiness(True, False),
            "stages": _stages(False),
            "evidence_level": "metadata_only",
        },
        "g_tech": {
            "categories": ["C2a"],
            "cluster": "c_tech",
            "views": ["v_tech"],
            "protocols": ["P-TAB"],
            "participations": [{"category": "C2a", "protocol": "P-TAB", "detection_unit": "row"}],
            "fault_operators": {"unit_level": {"P-TAB": ["null"]}, "temporal_batch": []},
            "detectors": {"temporal_batch": [], "unit_level": []},
            "natural_labels": False,
            "label_origin": ["controlled_injection"],
            "previous_exposure": False,
            "paths": [
                {"path": "temporal_batch", "status": "registered", "dry_run": "not_applicable"},
                {"path": "unit_level", "status": "pending_unit_approval", "dry_run": "ok"},
            ],
            "readiness": _readiness(True, False),
            "stages": _stages(False),
            "evidence_level": "metadata_only",
        },
        "g_small": {
            "categories": ["C4"],
            "cluster": "c_small",
            "views": ["v_small"],
            "protocols": ["P-SEQ"],
            "participations": [
                {"category": "C4", "protocol": "P-SEQ", "detection_unit": "event_sequence"}
            ],
            "fault_operators": {"unit_level": {"P-SEQ": ["order"]}, "temporal_batch": []},
            "detectors": {"temporal_batch": [], "unit_level": []},
            "natural_labels": False,
            "label_origin": ["controlled_injection"],
            "previous_exposure": False,
            "paths": [
                {"path": "temporal_batch", "status": "registered", "dry_run": "not_applicable"},
                {"path": "unit_level", "status": "pending_unit_approval", "dry_run": "ok"},
            ],
            "readiness": _readiness(True, False),
            "stages": _stages(False),
            "evidence_level": "metadata_only",
        },
    }
    tax_counts = {
        k: sum(1 for g in groups.values() if g["readiness"][k])
        for k in groups["g_pilot"]["readiness"]
    }
    (ev / "utilization_ledger.json").write_text(
        json.dumps(
            {
                "groups": groups,
                "summary": {
                    "readiness_taxonomy": {"total": {"groups": tax_counts, "clusters": tax_counts}}
                },
            }
        )
    )
    (ev / "structural_dry_run.json").write_text(
        json.dumps(
            {
                "groups": {
                    "g_pilot": [
                        {
                            "category": "C3",
                            "protocol": "P-TS",
                            "ok": True,
                            "code": "",
                            "reason": "",
                            "facts": {"time_column": "ts", "rows": 500},
                        }
                    ],
                    "g_holdout": [
                        {
                            "category": "C5",
                            "protocol": "P-REL",
                            "ok": True,
                            "code": "",
                            "reason": "",
                            "facts": {"tables": 2, "relationships": 1},
                        },
                        {
                            "category": "C6",
                            "protocol": "P-NEST",
                            "ok": False,
                            "code": "no_table",
                            "reason": "no jsonl",
                            "facts": {},
                        },
                    ],
                    "g_exposed": [
                        {
                            "category": "C1",
                            "protocol": "P-TAB",
                            "ok": True,
                            "code": "",
                            "reason": "",
                            "facts": {},
                        }
                    ],
                    "g_tech": [
                        {
                            "category": "C2a",
                            "protocol": "P-TAB",
                            "ok": True,
                            "code": "",
                            "reason": "",
                            "facts": {},
                        }
                    ],
                    "g_small": [
                        {
                            "category": "C4",
                            "protocol": "P-SEQ",
                            "ok": True,
                            "code": "",
                            "reason": "",
                            "facts": {"order_column": "seq"},
                        }
                    ],
                }
            }
        )
    )
    (ev / "detector_applicability.json").write_text(
        json.dumps(
            {
                "matrix": [
                    {
                        "protocol": "P-TS",
                        "detector": "zscore",
                        "status": "supported_existing_adapter",
                    },
                    {
                        "protocol": "P-REL",
                        "detector": "fk_integrity",
                        "status": "adapter_implemented_pending_approval",
                    },
                    {
                        "protocol": "P-REL",
                        "detector": "great_expectations",
                        "status": "scientifically_inappropriate",
                    },
                ]
            }
        )
    )
    (ev / "source_attributes.json").write_text(
        json.dumps(
            {
                "g_pilot": {
                    "generating_system": "Sensor",
                    "curator": "zenodo",
                    "domain": "energy",
                    "schema_family": "telemetry",
                    "structure": {"C3": "hourly series"},
                }
            }
        )
    )
    (ev / "exposure_inventory.json").write_text(
        json.dumps(
            {
                "inventory": {
                    "outcome_exposed_clusters": ["c_exposed"],
                    "classes": {"outcome": ["g_exposed"]},
                },
                "scenarios": {"plus_outcome_studies": {"exposed_clusters": 1}},
            }
        )
    )
    (ev / "pilot_panel_alternatives.json").write_text(
        json.dumps(
            {
                "panels": {"24": {"balanced": {"cluster_ids": ["c_pilot", "c_exposed"]}}},
                "technical_validation_panel": {"clusters": ["c_tech"]},
            }
        )
    )
    (ev / "readiness.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {"id": "d1", "stratum": "C3"},
                    {"id": "d2", "stratum": "C5"},
                    {"id": "d3", "stratum": "C1"},
                    {"id": "d4", "stratum": "C2a"},
                    {"id": "d5", "stratum": "C4"},
                ]
            }
        )
    )
    (ev / "readiness_facts.json").write_text(
        json.dumps(
            {
                "facts": {
                    "d1": {"independent_group": "g_pilot", "units": 5000, "min_units": 1000},
                    "d2": {"independent_group": "g_holdout", "units": 3000, "min_units": 1000},
                    "d3": {"independent_group": "g_exposed", "units": 4000, "min_units": 1000},
                    "d4": {"independent_group": "g_tech", "units": 50, "min_units": 1000},
                    "d5": {"independent_group": "g_small", "units": 100, "min_units": 1000},
                }
            }
        )
    )
    (ev / "relational_keys.json").write_text(
        json.dumps({"v_holdout": {"status": "ok", "keys": [{"key": "a.id -> b.id"}]}})
    )
    return ev


def test_build_assigns_all_five_allocation_roles_and_excludes_exposed_from_pilot(tmp_path):
    ev = _make_evidence(tmp_path)
    audit = cu.build(ev)
    assert sorted(audit) == ["allocation_strategy", "groups", "summary"]
    assert audit["summary"] == {
        "clusters_total": 5,
        "groups_executed": 0,
        "groups_scientifically_approved": 1,
        "groups_technically_executable": 5,
        "groups_total": 5,
        "participations_dry_run_failed": 1,
        "participations_dry_run_passed": 5,
        "participations_total": 6,
        "readiness_taxonomy": {
            "total": {
                "clusters": {
                    "acquired": 5,
                    "adapter_ready": 5,
                    "evaluated": 0,
                    "excluded": 0,
                    "executed": 0,
                    "included": 0,
                    "runner_ready": 5,
                    "scientifically_approved": 1,
                    "scientifically_authorized": 0,
                    "structurally_compatible": 5,
                    "technically_assessed": 5,
                    "technically_executable": 5,
                },
                "groups": {
                    "acquired": 5,
                    "adapter_ready": 5,
                    "evaluated": 0,
                    "excluded": 0,
                    "executed": 0,
                    "included": 0,
                    "runner_ready": 5,
                    "scientifically_approved": 1,
                    "scientifically_authorized": 0,
                    "structurally_compatible": 5,
                    "technically_assessed": 5,
                    "technically_executable": 5,
                },
            }
        },
    }
    assert audit["allocation_strategy"] == {
        "cohorts": {
            "below_floor_descriptive_or_sensitivity": {
                "clusters": 1,
                "groups": 1,
                "temporal_batch_overlap_groups": 0,
            },
            "outcome_exposed_exploratory": {
                "clusters": 1,
                "groups": 1,
                "temporal_batch_overlap_groups": 0,
            },
            "strict_confirmatory_holdout": {
                "clusters": 1,
                "groups": 1,
                "temporal_batch_overlap_groups": 0,
            },
            "technical_plumbing_calibration": {
                "clusters": 1,
                "groups": 1,
                "temporal_batch_overlap_groups": 0,
            },
            "unit_pilot_candidate": {
                "clusters": 1,
                "groups": 1,
                "temporal_batch_overlap_groups": 1,
            },
        },
        "exposure_inventory_scenarios": {"exposed_clusters": 1},
        "policy": (
            "Option A balanced unit-level pilot (excluding outcome-exposed clusters) paired "
            "with strict unexposed confirmatory holdout, disjoint technical plumbing panel, "
            "and separate outcome-exposed external-validity cohort."
        ),
    }
    assert audit["groups"]["g_pilot"] == {
        "applicable_detectors": {
            "temporal_batch_approved": ["zscore"],
            "unit_level_approved": [],
            "unit_level_technical": ["zscore"],
        },
        "applicable_mechanisms": {
            "temporal_batch": ["drift"],
            "unit_level": {"P-TS": ["drift"]},
        },
        "applicable_units": ["temporal_batch", "time_window"],
        "categories": ["C3"],
        "cluster_id": "c_pilot",
        "confirmatory_eligibility": {
            "allocation_rationale": (
                "Unexposed, unit-floor-met cluster in the balanced 24-cluster Option A pilot panel."
            ),
            "allocation_role": "unit_pilot_candidate",
            "eligible_strict_unexposed": True,
        },
        "curator": "zenodo",
        "data_modalities": ["time_series"],
        "data_structure": {"C3": "hourly series"},
        "domain": "energy",
        "execution_pathways": {
            "protocols": ["P-TS"],
            "temporal_batch": {"dry_run": "ok", "path": "temporal_batch", "status": "registered"},
            "unit_level": {
                "dry_run": "ok",
                "path": "unit_level",
                "status": "pending_unit_approval",
            },
        },
        "exposure_restrictions": {
            "exposure_class": "unexposed",
            "outcome_exposed": False,
            "plumbing_exposed": False,
        },
        "generating_system": "Sensor",
        "group_id": "g_pilot",
        "native_labels": {"available": False, "origin": ["controlled_injection"]},
        "nested_structure": {"checks": [], "has_nested": False},
        "relational_structure": {"has_relational": False, "verified_views": []},
        "schema": [{"category": "C3", "code": "", "ok": True, "protocol": "P-TS", "rows": 500}],
        "schema_family": "telemetry",
        "scientific_authorization_blockers": [
            "Active scientific experiment freeze",
            "S03 unit-level amendment approval pending (#154 / D-13)",
            "Independent methodological review pending (#153)",
        ],
        "structural_eligibility": {
            "structurally_compatible": True,
            "unit_floor_met": True,
            "units_by_category": {"C3": {"min_units": 1000, "units": 5000}},
        },
        "technical_blockers": [],
        "temporal_characteristics": {
            "batch_eligible": True,
            "temporal_protocols": ["P-TS"],
            "time_axes": [{"category": "C3", "ok": True, "protocol": "P-TS", "time_column": "ts"}],
        },
        "utilization_status": {
            "evidence_level": "adapter_dry_run",
            "readiness": {
                "acquired": True,
                "adapter_ready": True,
                "evaluated": False,
                "excluded": False,
                "executed": False,
                "included": False,
                "runner_ready": True,
                "scientifically_approved": True,
                "scientifically_authorized": False,
                "structurally_compatible": True,
                "technically_assessed": True,
                "technically_executable": True,
            },
            "stages": {
                "acquired": "yes",
                "evaluated": "no",
                "excluded": "no",
                "executable": "yes",
                "executed": "no",
                "included": "no",
                "structurally_compatible": "yes",
            },
        },
        "views": ["v_pilot"],
    }
    assert audit["groups"]["g_holdout"]["nested_structure"] == {
        "checks": [{"category": "C6", "code": "no_table", "ok": False, "reason": "no jsonl"}],
        "has_nested": True,
    }
    assert audit["groups"]["g_holdout"]["relational_structure"] == {
        "has_relational": True,
        "verified_views": [{"keys": 1, "status": "ok", "view": "v_holdout"}],
    }
    assert audit["groups"]["g_holdout"]["schema"] == [
        {
            "category": "C5",
            "code": "",
            "ok": True,
            "protocol": "P-REL",
            "relationships": 1,
            "tables": 2,
        },
        {"category": "C6", "code": "no_table", "ok": False, "protocol": "P-NEST"},
    ]
    assert audit["groups"]["g_holdout"]["technical_blockers"] == ["C6/P-NEST: no_table (no jsonl)"]
    assert audit["groups"]["g_holdout"]["applicable_detectors"]["unit_level_technical"] == [
        "fk_integrity"
    ]
    assert audit["groups"]["g_holdout"]["confirmatory_eligibility"] == {
        "allocation_rationale": (
            "Unexposed, unit-floor-met cluster reserved for strict post-freeze confirmatory runs."
        ),
        "allocation_role": "strict_confirmatory_holdout",
        "eligible_strict_unexposed": True,
    }
    assert audit["groups"]["g_exposed"]["confirmatory_eligibility"]["allocation_rationale"] == (
        "Outcome-exposed in historical benchmark studies; excluded from strict unexposed "
        "confirmatory inference and reserved for exploratory/external-validity comparison."
    )
    assert audit["groups"]["g_tech"]["confirmatory_eligibility"]["allocation_rationale"] == (
        "Below unit floor; assigned to the disjoint technical plumbing calibration panel."
    )
    assert audit["groups"]["g_small"]["confirmatory_eligibility"]["allocation_rationale"] == (
        "Unexposed cluster below the statistical unit floor; usable for technical/sensitivity "
        "checks and descriptive profiling rather than primary confirmatory power."
    )
    assert audit["groups"]["g_small"]["temporal_characteristics"]["time_axes"] == [
        {"category": "C4", "ok": True, "protocol": "P-SEQ", "time_column": "seq"}
    ]
    assert audit["groups"]["g_exposed"]["exposure_restrictions"] == {
        "exposure_class": "outcome",
        "outcome_exposed": True,
        "plumbing_exposed": True,
    }


def test_main_writes_json_and_markdown_report(tmp_path):
    args = cu.build_parser().parse_args([])
    assert args.evidence == cu.EVIDENCE
    assert args.json_output == cu.DEFAULT_JSON
    assert args.md_output == cu.DEFAULT_MD
    ev = _make_evidence(tmp_path)
    out_json = tmp_path / "audit.json"
    out_md = tmp_path / "audit.md"
    assert (
        cu.main(["--evidence", str(ev), "--json-output", str(out_json), "--md-output", str(out_md)])
        == 0
    )
    text = out_json.read_text()
    data = json.loads(text)
    assert text == json.dumps(data, indent=1, sort_keys=True) + "\n"
    md = out_md.read_text()
    lines = md.splitlines()
    assert lines[:10] == [
        "# Corpus-Wide Technical Audit and Scientific Allocation Strategy",
        "",
        (
            "Authoritative audit generated by `research/corpus_utilization.py` from committed "
            "registry v2 evidence (`corpus_technical_audit.json`). All counts reflect read-only "
            "structural validation under the active scientific freeze; zero acquired groups have "
            "been executed for benchmark inference."
        ),
        "",
        "## 1. Twelve-State Readiness Summary",
        "",
        "| Readiness state | Provenance groups | Provenance clusters |",
        "| --- | ---: | ---: |",
        "| `acquired` | 5 | 5 |",
        "| `structurally_compatible` | 5 | 5 |",
    ]
    assert (
        "Structural dry-run participations: **5 / 6 passed** (1 failed: "
        "`openalex` in `C6 / P-NEST`, whose frozen view holds relational CSVs without JSONL; "
        "`openalex` passes `C5 / P-REL`)."
    ) in md
    assert "## 2. Corpus-Wide Scientific Allocation Strategy" in md
    assert "| Allocation cohort | Groups | Clusters | `temporal_batch` overlap |" in md
    assert "| `unit_pilot_candidate` | 1 | 1 | 1 |" in md
    assert (
        "| Group | Cluster | Categories | Protocols | Tech Exec | "
        "Batch Approved | Exposure | Allocation Role | Technical Blockers |"
    ) in md
    assert (
        "| `g_pilot` | `c_pilot` | C3 | P-TS | yes | yes | unexposed | "
        "`unit_pilot_candidate` | none |"
    ) in md
    assert (
        "| `g_holdout` | `c_holdout` | C5, C6 | P-NEST, P-REL | yes | no | unexposed | "
        "`strict_confirmatory_holdout` | C6/P-NEST: no_table (no jsonl) |"
    ) in md
    assert md.endswith("\n")


def test_build_uses_unit_pilot_panel_when_present(tmp_path, monkeypatch):
    ev = _make_evidence(tmp_path)
    (ev / "exposure_inventory.json").write_text(
        json.dumps(
            {
                "seed": 42,
                "inventory": {
                    "outcome_exposed_clusters": ["c_exposed"],
                    "outcome_exposed_groups": ["g_exposed"],
                    "classes": {"outcome": ["g_exposed"]},
                },
                "scenarios": {"plus_outcome_studies": {"exposed_clusters": 1}},
            }
        )
    )
    table = {
        "g_pilot": {
            "cluster": "c_pilot",
            "categories": ["C3"],
            "floor": True,
            "exposed": False,
            "curator": "a",
            "domain": "d1",
            "schema_family": "s1",
        },
        "g_holdout": {
            "cluster": "c_holdout",
            "categories": ["C5"],
            "floor": True,
            "exposed": False,
            "curator": "b",
            "domain": "d2",
            "schema_family": "s2",
        },
        "g_exposed": {
            "cluster": "c_exposed",
            "categories": ["C1"],
            "floor": True,
            "exposed": False,
            "curator": "c",
            "domain": "d3",
            "schema_family": "s3",
        },
        "g_tech": {
            "cluster": "c_tech",
            "categories": ["C2a"],
            "floor": False,
            "exposed": False,
            "curator": "d",
            "domain": "d4",
            "schema_family": "s4",
        },
        "g_small": {
            "cluster": "c_small",
            "categories": ["C4"],
            "floor": False,
            "exposed": False,
            "curator": "e",
            "domain": "d5",
            "schema_family": "s5",
        },
    }
    (ev / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    monkeypatch.setattr(cu.ppd, "balanced_panel", lambda _m, _n, _s: {"groups": ["g_pilot"]})
    audit = cu.build(ev)
    assert (
        audit["groups"]["g_pilot"]["confirmatory_eligibility"]["allocation_role"]
        == "unit_pilot_candidate"
    )
    assert (
        audit["groups"]["g_holdout"]["confirmatory_eligibility"]["allocation_role"]
        == "strict_confirmatory_holdout"
    )
    assert audit["groups"]["g_small"]["structural_eligibility"]["unit_floor_met"] is False


def test_schema_summary_all_keys_missing_optional_files_and_non_exec_markdown(
    tmp_path, monkeypatch
):
    # Cover every schema fact key and None omission in _schema_summary
    recs = [
        {
            "category": "C1",
            "protocol": "P-TAB",
            "ok": True,
            "code": "",
            "facts": {
                "table": "t.csv",
                "file": "t.csv",
                "rows": 100,
                "columns": 5,
                "continuous_columns": 3,
                "numeric_columns": 4,
                "events": 50,
                "tables": 2,
                "relationships": 1,
                "documents_probed": 10,
                "paths": 20,
                "nested_paths": 15,
                "ignored_key": 999,
            },
        },
        {
            "category": "C6",
            "protocol": "P-NEST",
            "ok": False,
            "code": "no_table",
            "facts": {"rows": None},
        },
    ]
    assert cu._schema_summary(recs) == [
        {
            "category": "C1",
            "code": "",
            "columns": 5,
            "continuous_columns": 3,
            "documents_probed": 10,
            "events": 50,
            "file": "t.csv",
            "nested_paths": 15,
            "numeric_columns": 4,
            "ok": True,
            "paths": 20,
            "protocol": "P-TAB",
            "relationships": 1,
            "rows": 100,
            "table": "t.csv",
            "tables": 2,
        },
        {"category": "C6", "code": "no_table", "ok": False, "protocol": "P-NEST"},
    ]

    # Exercise missing relational_keys.json, seed passing, and tech_exec=False in md
    ev = _make_evidence(tmp_path)
    (ev / "relational_keys.json").unlink()
    ledger = json.loads((ev / "utilization_ledger.json").read_text())
    ledger["groups"]["g_small"]["readiness"]["technically_executable"] = False
    (ev / "utilization_ledger.json").write_text(json.dumps(ledger))
    captured: list[tuple[int, int]] = []

    def fake_panel(_m, n, seed):
        captured.append((n, seed))
        return {"groups": ["g_pilot"]}

    (ev / "exposure_inventory.json").write_text(
        json.dumps(
            {
                "seed": 77,
                "inventory": {
                    "outcome_exposed_clusters": [],
                    "outcome_exposed_groups": ["g_exposed"],
                    "classes": {"outcome": ["g_exposed"]},
                },
                "scenarios": {"plus_outcome_studies": {"exposed_clusters": 1}},
            }
        )
    )
    table = {
        "g_pilot": {
            "cluster": "c_pilot",
            "categories": ["C3"],
            "floor": True,
            "exposed": False,
            "curator": "a",
            "domain": "d1",
            "schema_family": "s1",
        },
        "g_holdout": {
            "cluster": "c_holdout",
            "categories": ["C5"],
            "floor": True,
            "exposed": False,
            "curator": "b",
            "domain": "d2",
            "schema_family": "s2",
        },
        "g_exposed": {
            "cluster": "c_exposed",
            "categories": ["C1"],
            "floor": True,
            "exposed": False,
            "curator": "c",
            "domain": "d3",
            "schema_family": "s3",
        },
        "g_tech": {
            "cluster": "c_tech",
            "categories": ["C2a"],
            "floor": False,
            "exposed": False,
            "curator": "d",
            "domain": "d4",
            "schema_family": "s4",
        },
        "g_small": {
            "cluster": "c_small",
            "categories": ["C4"],
            "floor": False,
            "exposed": False,
            "curator": "e",
            "domain": "d5",
            "schema_family": "s5",
        },
    }
    (ev / "unit_pilot_panel.json").write_text(json.dumps({"table": table}))
    monkeypatch.setattr(cu.ppd, "balanced_panel", fake_panel)
    audit = cu.build(ev)
    assert captured == [(24, 77)]
    assert audit["groups"]["g_holdout"]["relational_structure"]["verified_views"] == []
    assert audit["groups"]["g_exposed"]["exposure_restrictions"]["outcome_exposed"] is True
    assert audit["groups"]["g_small"]["data_modalities"] == ["event_sequence"]
    assert audit["groups"]["g_tech"]["data_modalities"] == ["tabular"]
    assert audit["groups"]["g_holdout"]["data_modalities"] == [
        "nested_documents",
        "relational_tables",
    ]
    md = cu.render_markdown(audit)
    assert (
        "| `g_small` | `c_small` | C4 | P-SEQ | no | no | unexposed | "
        "`below_floor_descriptive_or_sensitivity` | none |"
    ) in md
    assert "| `outcome_exposed_exploratory` | 1 | 1 | 0 |" in md
    assert "| `strict_confirmatory_holdout` | 1 | 1 | 0 |" in md
    assert "| `technical_plumbing_calibration` | 1 | 1 | 0 |" in md
    assert "| `below_floor_descriptive_or_sensitivity` | 1 | 1 | 0 |" in md


def test_helper_edge_cases_exposure_facts_floor_equality_and_unmodelled_rel_keys(tmp_path):
    # _exposure_maps with empty and multi-class inventory
    assert cu._exposure_maps({}) == (set(), {})
    clusters, gmap = cu._exposure_maps(
        {
            "inventory": {
                "outcome_exposed_clusters": ["c1", "c2"],
                "classes": {"outcome": ["g1"], "plumbing": ["g2"]},
            }
        }
    )
    assert clusters == {"c1", "c2"} and gmap == {"g1": "outcome", "g2": "plumbing"}

    # _facts_by_group skips facts without independent_group and defaults missing stratum to ""
    fm = cu._facts_by_group(
        {
            "facts": {
                "f1": {"independent_group": "g1", "units": 1000, "min_units": 1000},
                "f2": {"units": 500},
                "f3": {"independent_group": "g2", "units": 10},
            }
        },
        {"datasets": [{"id": "f1", "stratum": "C1"}]},
    )
    assert set(fm) == {"g1", "g2"}
    assert fm["g1"] == [
        {"id": "f1", "category": "C1", "independent_group": "g1", "units": 1000, "min_units": 1000}
    ]
    assert fm["g2"] == [{"id": "f3", "category": "", "independent_group": "g2", "units": 10}]

    # Exact floor equality (units == min_units) & non-dict entry in relational_keys
    ev = _make_evidence(tmp_path)
    rf = json.loads((ev / "readiness_facts.json").read_text())
    rf["facts"]["d5"]["units"] = 1000  # equals min_units=1000
    (ev / "readiness_facts.json").write_text(json.dumps(rf))
    (ev / "relational_keys.json").write_text(
        json.dumps(
            {
                "_unmodelled": ["x"],
                "v_holdout": {"status": "ok", "keys": [{"key": "a.id -> b.id"}]},
            }
        )
    )
    audit = cu.build(ev)
    assert audit["groups"]["g_small"]["structural_eligibility"]["unit_floor_met"] is True
    assert (
        audit["groups"]["g_small"]["confirmatory_eligibility"]["eligible_strict_unexposed"] is True
    )
    assert audit["groups"]["g_holdout"]["relational_structure"]["verified_views"] == [
        {"view": "v_holdout", "status": "ok", "keys": 1}
    ]
