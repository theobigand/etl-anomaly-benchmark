"""Tests for public-safe static website data export (#260)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import site_export as se  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("token", se.FORBIDDEN_PATTERNS)
def test_assert_public_safe_rejects_every_forbidden_token(token):
    with pytest.raises(ValueError, match=r"forbidden public-export token .* found in sample\.json"):
        se.assert_public_safe(f"safe prefix {token} suffix", "sample.json")
    with pytest.raises(ValueError, match="found in payload"):
        se.assert_public_safe(f"leak {token}")
    se.assert_public_safe('{"safe": true}', "sample.json")


def test_technologies_payload_defaults_when_summary_missing():
    assert se._technologies_payload({}, {}) == {
        "stack": se.TECHNOLOGY_STACK,
        "backend_benchmark": [],
        "telemetry_overhead": {},
    }


def test_parse_adrs_and_parse_runbooks_extract_structured_entries(tmp_path):
    assert se.parse_adrs(tmp_path / "missing") == []
    assert se.parse_runbooks(tmp_path / "missing.md") == []

    adr_dir = tmp_path / "adr"
    adr_dir.mkdir()
    long_dec = " ".join(f"word{i}" for i in range(90))
    (adr_dir / "ADR-0001-demo.md").write_text(
        f"# ADR-0001: Demo Title  \n\n## Status\n\nAccepted \n\n## Decision\n\n{long_dec}\n"
    )
    (adr_dir / "ADR-0002-bare.md").write_text("Plain body without headings\n")
    adrs = se.parse_adrs(adr_dir)
    assert len(adrs[0]["decision"]) == 360
    assert adrs[0]["decision"] == long_dec[:360]
    assert adrs == [
        {
            "decision": long_dec[:360],
            "id": "ADR-0001",
            "slug": "ADR-0001-demo",
            "source_path": "docs/architecture/adr/ADR-0001-demo.md",
            "status": "Accepted",
            "title": "ADR-0001: Demo Title",
        },
        {
            "decision": "",
            "id": "ADR-0002",
            "slug": "ADR-0002-bare",
            "source_path": "docs/architecture/adr/ADR-0002-bare.md",
            "status": "not recorded",
            "title": "ADR-0002-bare",
        },
    ]

    rb = tmp_path / "RUNBOOKS.md"
    long_line = "x" * 350
    rb.write_text(
        "# Runbooks\n\n"
        "### 1. Alert One  \n# ignored heading\nLine A.\n\nLine B.\nLine C ignored\n\n"
        f"## 2. Alert Two\n{long_line}\n"
    )
    parsed_rb = se.parse_runbooks(rb)
    assert parsed_rb == [
        {"number": 1, "summary": "Line A. Line B.", "title": "Alert One"},
        {"number": 2, "summary": "x" * 320, "title": "Alert Two"},
    ]
    assert len(parsed_rb[1]["summary"]) == 320


def test_copy_glob_handles_missing_dir_and_subdirectories(tmp_path):
    se._copy_glob(tmp_path / "missing", tmp_path / "dst", "*")
    assert not (tmp_path / "dst").exists()
    src = tmp_path / "src"
    (src / "nested").mkdir(parents=True)
    (src / "a.png").write_bytes(b"img")
    se._copy_glob(src, tmp_path / "dst", "*.png")
    assert (tmp_path / "dst/a.png").read_bytes() == b"img"
    assert not (tmp_path / "dst/nested").exists()


def test_datasets_payload_projects_exact_fields():
    audit = {
        "summary": {"groups": 1},
        "allocation_strategy": {"cohorts": {}},
        "groups": {
            "g1": {
                "cluster_id": "c1",
                "generating_system": "sys1",
                "curator": "cur1",
                "domain": "dom1",
                "schema_family": "flat",
                "categories": ["C1"],
                "execution_pathways": {"protocols": ["P-TAB"]},
                "data_modalities": ["numeric"],
                "applicable_units": ["row"],
                "native_labels": {"available": True, "origin": "native"},
                "exposure_restrictions": {"outcome_exposed": False, "exposure_class": "unexposed"},
                "structural_eligibility": {"unit_floor_met": True},
                "confirmatory_eligibility": {
                    "allocation_role": "strict_confirmatory_holdout",
                    "eligible_strict_unexposed": True,
                },
                "utilization_status": {
                    "readiness": {
                        "technically_executable": True,
                        "scientifically_approved": False,
                        "executed": False,
                    }
                },
                "technical_blockers": [],
                "schema": {"columns": 5},
            }
        },
    }
    res = se._datasets_payload(audit)
    assert res == {
        "summary": {"groups": 1},
        "allocation_strategy": {"cohorts": {}},
        "groups": [
            {
                "group_id": "g1",
                "cluster_id": "c1",
                "generating_system": "sys1",
                "curator": "cur1",
                "domain": "dom1",
                "schema_family": "flat",
                "categories": ["C1"],
                "protocols": ["P-TAB"],
                "modalities": ["numeric"],
                "applicable_units": ["row"],
                "natural_labels": True,
                "label_origin": "native",
                "outcome_exposed": False,
                "exposure_class": "unexposed",
                "unit_floor_met": True,
                "allocation_role": "strict_confirmatory_holdout",
                "eligible_strict_unexposed": True,
                "technically_executable": True,
                "scientifically_approved": False,
                "executed": False,
                "technical_blockers": [],
                "schema_summary": {"columns": 5},
            }
        ],
    }


def test_export_all_on_committed_evidence_is_public_safe_and_complete(tmp_path, capsys):
    pub = tmp_path / "public"
    args = se.build_parser().parse_args([])
    assert (args.root, args.public_dir, args.no_media, args.copy_publications) == (
        se.ROOT,
        se.DEFAULT_PUBLIC,
        False,
        False,
    )
    assert se.main(["--root", str(ROOT), "--public-dir", str(pub), "--copy-publications"]) == 0
    raw_out = capsys.readouterr().out
    out = json.loads(raw_out)
    assert raw_out == json.dumps(out, indent=1, sort_keys=True) + "\n"
    # Re-running onto an existing directory succeeds (exist_ok=True)
    written_direct = se.export_all(ROOT, pub, copy_media=True, copy_publications=True)
    assert written_direct == out["exported"]
    assert sorted(p.name for p in (pub / "media").glob("*.png")) == [
        "grafana_data_observability.png",
        "grafana_pipeline_overview.png",
        "grafana_pipeline_reliability_alerting.png",
    ]
    expected_files = {
        "facts.json",
        "datasets.json",
        "architecture.json",
        "technologies.json",
        "benchmark_results.json",
        "observability_lab.json",
        "aiops_lab.json",
        "exploratory_program.json",
    }
    assert set(out["exported"]) == expected_files
    for name in expected_files:
        raw = (pub / "data" / name).read_text()
        assert out["exported"][name] == len(raw)
        se.assert_public_safe(raw, name)
        parsed = json.loads(raw)
        assert raw == json.dumps(parsed, indent=1, sort_keys=True) + "\n"

    program = json.loads((pub / "data/exploratory_program.json").read_text())
    assert program["matrix"]["groups"] == 235 and program["matrix"]["clusters"] == 231
    assert sum(program["matrix"]["counts"].values()) == 235
    assert program["matrix"]["counts"]["exploratory_evaluation_e3"] == 15
    assert len(program["matrix"]["rows"]) == 235
    arms = program["e3_recurrence"]
    assert [a["arm"] for a in arms] == [
        "P-TAB|registered|0.0|pooled",
        "P-TAB|scale|3.0|pooled",
        "P-TAB|scale|30.0|pooled",
        "P-TAB|shift|2.0|pooled",
        "P-TAB|shift|8.0|pooled",
    ]
    assert sum(a["same_sign"] for a in arms) == 4
    pilot = program["batch_pilot"]
    assert pilot["clusters"] == 12 and pilot["clusters_left"] == 34
    assert 0.5 < pilot["mean"] < 0.7
    assert pilot["confirmatory_supported"] is False
    assert pilot["mean_interval"][0] < pilot["mean"] < pilot["mean_interval"][1]
    assert pilot["unexposed_clusters"] == 7 and pilot["unexposed_mean"] < pilot["mean"]
    assert pilot["required_at_upper"] > pilot["required_at_estimate"] > pilot["clusters_left"]
    assert pilot["sigma_interval"][0] < pilot["sigma"] < pilot["sigma_interval"][1]
    assert set(pilot["false_alert_rate"]) >= {"constraint_rules", "isolation_forest"}
    other = program["other_sources_recurrence"]
    assert [a["arm"] for a in other] == [a["arm"] for a in arms]
    assert {a["n_new"] for a in other} == {25}
    assert sum(a["same_sign"] for a in other) == 4
    assert arms[0]["n_new"] == 14 and arms[0]["n_old"] == 21
    assert set(arms[0]) == {
        "arm",
        "mean_old",
        "mean_new",
        "ci_old",
        "ci_new",
        "n_old",
        "n_new",
        "same_sign",
    }

    facts = json.loads((pub / "data/facts.json").read_text())
    assert facts["scientific_freeze_active"] is True
    assert facts["readiness"]["groups_acquired"] == 235
    assert facts["readiness"]["groups_technically_executable"] == 235
    assert facts["readiness"]["groups_executable"] == 47
    assert facts["readiness"]["groups_executed"] == 0
    counts = program["matrix"]["counts"]
    assert facts["readiness"]["groups_exploratory_evaluated"] == counts["pilot_evidence"] + sum(
        v for k, v in counts.items() if k.startswith("exploratory_evaluation_")
    )
    assert facts["fault_inventory"]["evaluated"] <= facts["fault_inventory"]["leaves"]
    assert facts["readiness"]["participations_dry_run_passed"] == 245
    assert facts["readiness"]["relational_views_verified"] == 37
    assert facts["fingerprints"] == se.PINNED_FINGERPRINTS

    datasets = json.loads((pub / "data/datasets.json").read_text())
    assert len(datasets["groups"]) == 235
    assert datasets["summary"]["participations_dry_run_passed"] == 245
    assert len(datasets["allocation_strategy"]["cohorts"]) == 5

    arch = json.loads((pub / "data/architecture.json").read_text())
    assert arch["planes"] == se.ARCHITECTURE_PLANES
    assert arch["edges"] == se.ARCHITECTURE_EDGES
    assert len(arch["adrs"]) == 17

    tech = json.loads((pub / "data/technologies.json").read_text())
    assert tech["stack"] == se.TECHNOLOGY_STACK
    assert tech["backend_benchmark"] and tech["telemetry_overhead"]

    bench = json.loads((pub / "data/benchmark_results.json").read_text())
    assert set(bench["tables"]) == set(se.BENCHMARK_CSV_FILES)
    assert len(bench["tables"]["credit_card"]) > 0
    assert "data" in bench["recall_matrix"]
    assert "datasets" in bench["pr_curves"]
    assert len(bench["detector_applicability"]["matrix"]) == 88
    assert bench["pilot_capacity"]["options"] == se.PILOT_OPTIONS

    obs = json.loads((pub / "data/observability_lab.json").read_text())
    assert len(obs["e2e_report"]["steps"]) == 11
    assert len(obs["runbooks"]) == 11
    assert obs["screenshots"] == se.OBSERVABILITY_SCREENSHOTS
    for shot in obs["screenshots"]:
        assert (pub / shot["file"]).is_file()

    aiops = json.loads((pub / "data/aiops_lab.json").read_text())
    assert aiops["nlp"]["corpus_version"] == "2.0.0"
    assert len(aiops["fusion"]["configurations"]) == 5

    assert (pub / "publications/main.pdf").is_file()
    # the exporter still names the earlier deck files; they are copied only when they exist
    assert (pub / "publications/deck.html").is_file() and (pub / "publications/deck.pdf").is_file()

    # --no-media skips copying media and omitted --copy-publications skips publications/
    pub2 = tmp_path / "public2"
    assert se.main(["--root", str(ROOT), "--public-dir", str(pub2), "--no-media"]) == 0
    assert not (pub2 / "media").exists()
    assert not (pub2 / "publications").exists()


def test_a_status_line_is_read_up_to_its_first_clause(tmp_path):
    (tmp_path / "ADR-0001-a.md").write_text("# A\n\nStatus: superseded on 2026-12-21; removed.\n")
    assert se.parse_adrs(tmp_path)[0]["status"] == "superseded on 2026-12-21"
