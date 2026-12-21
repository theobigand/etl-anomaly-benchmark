"""The machine-readable detector inventory: complete, classified and equal to its generator."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT))

import detector_registry as dr  # noqa: E402

from tools import detector_inventory as inv  # noqa: E402

COMMITTED = ROOT / "verification/evidence/detector_inventory_2026-12-20/inventory.json"


def test_every_registered_detector_is_listed_and_every_other_class_is_classified():
    built = inv.build()
    assert set(built["registered"]) == set(dr.names())
    assert {c for c, e in built["other_classes"].items() if e["role"] == "unclassified"} == set()


def test_the_committed_inventory_equals_the_generator_output():
    assert json.loads(COMMITTED.read_text()) == json.loads(json.dumps(inv.build(), sort_keys=True))


def test_discovery_finds_inherited_fit_and_score_and_skips_classes_without_them():
    found = inv.discover()
    assert {
        "AutoencoderDetector",
        "ZScoreDetector",
        "LSTMAutoencoder",
        "TemporalDriftDetector",
    } <= set(found)
    assert "DetectorSpec" not in found and "ExecutionConfig" not in found
    assert found["AutoencoderDetector"]["defaults"]["max_iter"] == "300"


def test_a_study_without_analysis_is_not_evidence(tmp_path):
    spec = {
        "study": "s",
        "participations": [{"group": "g", "protocol": "P-TAB", "category": "C1"}],
        "arms": [{"protocol": "P-TAB", "operator": "registered", "severity": 0.0}],
        "detectors": ["zscore", "iforest_tuned"],
    }
    folder = tmp_path / "verification/evidence/study"
    folder.mkdir(parents=True)
    (folder / "study_spec.json").write_text(json.dumps(spec))
    assert inv.executor_evidence(tmp_path) == {}
    (folder / "analysis").mkdir()
    evidence = inv.executor_evidence(tmp_path)
    assert [r["variant"] for r in evidence["iforest"]] == ["tuned"]
    assert evidence["zscore"][0]["variant"] == "default" and evidence["zscore"][0]["tables"] == 1


def test_a_gap_is_reported_for_a_detector_with_no_tuning_space_or_fit_cap():
    gaps = inv.build()["registered"]["pca"]["gaps"]
    assert "no registered tuning space" in gaps
    assert "never run with a fit cap in the unit executor" in gaps
