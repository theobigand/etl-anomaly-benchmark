"""Coverage matrix: a dataset counts as evaluated only when a result holds a measurement."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coverage_matrix as cm  # noqa: E402


def test_adbench_twins_share_the_independent_source_of_their_uci_original():
    assert cm.source_key("adbench:satellite") == cm.source_key("adbench:landsat") == "uci:146"
    assert cm.source_key("uci:146") == "uci:146"
    assert cm.source_key("adbench:fraud") == "adbench:fraud"


def test_missing_detector_scores_are_absent_not_zero():
    runs = {
        "a": [{"metrics": {"pr_auc": 0.5}}, {"metrics": {"pr_auc": 0.3}}],
        "b": [{"metrics": {}}],
        "c": [{}],
    }
    assert cm._mean_metric(runs, "pr_auc") == {"a": 0.4}


def test_absent_cells_carry_a_status_and_a_reason():
    row = {"has_labels": False, "time_candidates": []}
    cell = cm._absent(
        "typed_injection_classical",
        row,
        {"eligible": False, "reason": "only 0 continuous columns"},
        {},
    )
    assert cell["status"] == cm.UNSUITABLE and "continuous" in cell["reason"]
    assert cm._absent("chronological", row, None, {})["status"] == cm.UNSUITABLE
    assert (
        cm._absent("labelled_deep", row, None, {"label_refused": "fewer than 2 classes"})["status"]
        == cm.UNSUITABLE
    )


def test_summary_separates_timing_only_datasets_from_detector_quality_evidence():
    def ds(i, ok):
        return {
            "id": i,
            "source_family": "uci",
            "has_labels": False,
            "independent_source": i,
            "valid_measurements": ok,
            "decision": "retained",
            "protocols": {
                p: {"status": cm.OK if p in ok else cm.NOT_EVALUATED} for p in cm.PROTOCOLS
            },
        }

    s = cm.summarise(
        [
            ds("uci:1", ["etl_pipeline"]),
            ds("uci:2", ["etl_pipeline", "labelled_classical"]),
            ds("uci:3", []),
        ]
    )
    assert s["with_any_valid_measurement"] == 2
    assert s["with_detector_quality_measurement"] == 1
    assert s["etl_pipeline_only_ids"] == ["uci:1"]
    assert s["without_detector_quality_measurement"] == ["uci:1", "uci:3"]


def test_archived_evidence_yields_one_row_per_catalog_dataset():
    matrix = cm.build()
    assert len(matrix["datasets"]) == 152
    assert all(set(d["protocols"]) == set(cm.PROTOCOLS) for d in matrix["datasets"])
    assert all(
        c["status"] in cm.STATUSES for d in matrix["datasets"] for c in d["protocols"].values()
    )


def test_a_repaired_etl_run_supersedes_the_archived_failure_and_keeps_it_as_history(tmp_path):
    import json

    v1 = tmp_path / "pool_extension" / "etl"
    v2 = tmp_path / "pool_extension_v2" / "etl_repair"
    v1.mkdir(parents=True)
    v2.mkdir(parents=True)
    fail = {"id": "uci:3", "method": "zscore", "status": "FAIL", "reason": "all-missing"}
    (v1 / "pool_etl.json").write_text(json.dumps([fail, {**fail, "id": "uci:1", "status": "OK"}]))
    (v2 / "pool_etl.json").write_text(json.dumps([{**fail, "status": "OK"}]))
    cells = cm._etl(tmp_path)
    assert cells["uci:3"]["status"] == cm.OK and cells["uci:3"]["repaired_from"] == "all-missing"
    assert cells["uci:3"]["run"].startswith("pool_extension_v2")
    assert cells["uci:1"]["status"] == cm.OK


def test_decisions_distinguish_retired_repaired_adapted_and_retained():
    def row(ident, valid, etl=None):
        cells = {p: {"status": cm.NOT_EVALUATED} for p in cm.PROTOCOLS}
        cells["etl_pipeline"] = etl or {"status": cm.OK}
        return {"id": ident, "valid_measurements": valid, "protocols": cells}

    assert cm.decision(row("uci:467", ["etl_pipeline"]))[0] == "retired"
    assert (
        cm.decision(
            row("uci:3", ["etl_pipeline"], {"status": cm.OK, "repaired_from": "all-missing"})
        )[0]
        == "repaired"
    )
    assert cm.decision(row("uci:9", ["etl_pipeline", "typed_mixed_classical"]))[0] == "adapted"
    assert cm.decision(row("uci:2", ["etl_pipeline", "labelled_classical"]))[0] == "retained"


def test_a_dataset_without_any_valid_measurement_is_marked_unmeasured():
    cells = {p: {"status": cm.NOT_EVALUATED} for p in cm.PROTOCOLS}
    row = {"id": "uci:1", "valid_measurements": [], "protocols": cells}
    assert cm.decision(row) == ("unmeasured", "no valid measurement in any protocol")


def test_supplementary_report_formats_aliases_supplementary_synthetic_and_natural_temporal():
    assert cm.supplementary_report(None) == []
    assert cm.supplementary_report({}) == []
    block = {
        "aliases": [
            {
                "id": "alias:1",
                "same_as": "uci:1",
                "source_identity": "src:1",
                "path": "data/a.csv",
            }
        ],
        "supplementary_datasets": [
            {
                "id": "supp:1",
                "name": "Water Quality",
                "source_identity": "kaggle:wq",
                "labels": "binary potability",
            }
        ],
        "synthetic": [
            {
                "id": "syn:1",
                "name": "Customers",
                "relationship": "seeded Faker generator",
            }
        ],
        "independent_sources": {"pool": 120, "added_by_supplementary": 2},
        "natural_temporal": {
            "series_catalogued": 10,
            "evaluated": 7,
            "detectors": 11,
            "excluded": 3,
            "source_groups": {"nab": ["s1", "s2"], "yahoo": ["s3"]},
            "exclusion_reasons": {"too short": 2, "no anomalies": 1},
        },
    }
    lines = cm.supplementary_report(block)
    assert lines[0] == "## Outside the pool"
    assert lines[1] == ""
    assert (
        "Duplicate representations (no independent source added, not counted as datasets):" in lines
    )
    assert "- `alias:1` is `uci:1` (source `src:1`), file `data/a.csv`" in lines
    assert (
        "Supplementary real datasets (evaluated separately, never pooled with the catalog):"
        in lines
    )
    assert "- `supp:1` (Water Quality), source `kaggle:wq`: binary potability" in lines
    assert "Synthetic data (generated, not an independent real-world source):" in lines
    assert "- `syn:1` (Customers): seeded Faker generator" in lines
    assert "Independent real sources: 120 in the pool plus 2 supplementary." in lines
    assert (
        "Naturally labelled time series (producer-annotated anomalies, chronological protocol):"
        in lines
    )
    assert (
        "- 10 series catalogued, 7 evaluated with 11 detectors, 3 not evaluated; "
        "2 independent source groups." in lines
    )
    assert "  - `nab`: 2 series" in lines
    assert "  - `yahoo`: 1 series" in lines
    assert "- not evaluated, 2 series: too short" in lines
    assert "- not evaluated, 1 series: no anomalies" in lines
    assert lines[-1] == ""

    nat_only = cm.supplementary_report({"natural_temporal": block["natural_temporal"]})
    assert "Duplicate representations" not in "\n".join(nat_only)
    assert (
        "- 10 series catalogued, 7 evaluated with 11 detectors, 3 not evaluated; "
        "2 independent source groups." in nat_only
    )


def test_supplementary_collects_natural_temporal_and_catalog_entries(tmp_path):
    import json

    assert cm.supplementary(tmp_path, None, set()) == {}
    nat_dir = tmp_path / "natural_temporal" / "results"
    nat_dir.mkdir(parents=True)
    (nat_dir / "a.json").write_text(
        json.dumps({"id": "s2", "group": "g1", "chronological": {"zscore": {}, "iqr": {}}})
    )
    (nat_dir / "b.json").write_text(
        json.dumps({"id": "s1", "group": "g1", "chronological": {"zscore": {}, "iqr": {}}})
    )
    (nat_dir / "c.json").write_text(json.dumps({"id": "s3", "group": "g2", "excluded": "short"}))
    got = cm.supplementary(tmp_path, None, set())
    assert got == {
        "natural_temporal": {
            "series_catalogued": 3,
            "evaluated": 2,
            "excluded": 1,
            "source_groups": {"g1": ["s1", "s2"]},
            "exclusion_reasons": {"short": 1},
            "detectors": 2,
        }
    }
    empty_done = tmp_path / "empty_done"
    ed_dir = empty_done / "natural_temporal" / "results"
    ed_dir.mkdir(parents=True)
    (ed_dir / "x.json").write_text(json.dumps({"id": "s0", "group": "g0", "excluded": "none"}))
    assert cm.supplementary(empty_done, None, set())["natural_temporal"]["detectors"] == 0

    with_cat = cm.supplementary(tmp_path, cm.dc.CATALOG, {"uci:1"})
    assert with_cat["aliases"] and all("same_as" in a for a in with_cat["aliases"])
    assert with_cat["supplementary_datasets"] and all(
        "licence" in s for s in with_cat["supplementary_datasets"]
    )
    assert with_cat["synthetic"] and all("relationship" in s for s in with_cat["synthetic"])
    assert with_cat["independent_sources"]["pool"] == 1


def test_main_writes_coverage_artifacts_and_prints_headline(tmp_path, capsys):
    import json

    out = tmp_path / "cov_out"
    rc = cm.main(["--out", str(out)])
    assert rc == 0
    assert (out / cm.COVERAGE_JSON).exists()
    assert (out / cm.COVERAGE_MD).exists()
    assert (out / cm.INVENTORY_CSV).exists()
    headline = json.loads(capsys.readouterr().out)
    assert headline["datasets"] == 152
    assert "by_protocol" not in headline
