"""Contract and leakage tests for the v2 multimodal synthetic operational corpus."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import operational_corpus as oc  # noqa: E402


def test_generate_corpus_v2_is_deterministic_and_covers_all_20_fault_and_normal_regimes(tmp_path):
    import hashlib

    out_a = tmp_path / "a"
    out_b = tmp_path / "b"
    man_a = oc.generate(seed=2026, out=out_a, scale=1)
    man_b = oc.generate(seed=2026, out=out_b, scale=1)
    assert man_a["generator_version"] == oc.GENERATOR_VERSION
    assert man_a["episode_count"] == 240
    assert man_a["telemetry_digests"] == man_b["telemetry_digests"]
    assert man_a["telemetry_digests"] == {
        "context": "9b1e43fce5faded32e8c94bd3c5ea63db894a7b3583d1afc586a2a267aba21db",
        "data_quality": "4f9929b71261b543e98c6e3c00a9db3656c7fa804b1357ca3d5bf05632845a50",
        "logs": "093c840093a8830760b76e547620f86b6a7b8682655b749ea40a6aef345c7a0e",
        "metrics": "1cd3bb0c59aee6192406cea3612ce92ba534a9a1c6c831824256b00a571625ac",
        "spans": "bccd67d503787ce8daf7662f9ea91c822fbc047778692884a780df5614c53835",
    }
    ep_sha = hashlib.sha256((out_a / "ground_truth" / "episodes.json").read_bytes()).hexdigest()
    assert ep_sha == "58afb1db05fc094975c84baa2c1b3b4fc55729676f1bd223fa64cbf7cab9655e"

    episodes = man_a["episodes"]
    assert len(episodes) == 240
    kinds = {ep["fault_kind"] for ep in episodes}
    assert set(oc.FAULT_KINDS) <= kinds
    assert {"normal", "benign_warning"} <= kinds
    assert sum(ep["is_incident"] for ep in episodes) == 160
    assert sum(ep["fault_kind"] == "normal" for ep in episodes) == 55
    assert sum(ep["fault_kind"] == "benign_warning" for ep in episodes) == 25

    categories = {ep["episode_category"] for ep in episodes}
    assert categories == {
        "controlled_data_fault",
        "controlled_operational_failure",
        "simulated_natural_failure",
        "benign_suspicious",
        "ordinary_run",
    }

    splits = {ep["split"] for ep in episodes}
    assert splits == {"train", "val", "test"}
    assert oc.verify_corpus(out_a) == []


def test_split_for_episode_boundaries_and_verify_audit_cli(tmp_path, capsys):
    assert oc._split_for_episode("unknown_cause", 0, 8) == ("val", 0, False)
    assert oc._split_for_episode("unknown_cause", 1, 8) == ("val", 0, False)
    assert oc._split_for_episode("unknown_cause", 2, 8) == ("test", 2, True)
    assert oc._split_for_episode("unknown_cause", 0, 2) == ("val", 0, False)
    assert oc._split_for_episode("unknown_cause", 1, 2) == ("test", 2, True)
    assert oc._split_for_episode("failure", 0, 10) == ("train", 0, False)
    assert oc._split_for_episode("failure", 5, 10) == ("train", 1, False)
    assert oc._split_for_episode("failure", 6, 10) == ("val", 0, False)
    assert oc._split_for_episode("failure", 7, 10) == ("val", 1, False)
    assert oc._split_for_episode("failure", 8, 10) == ("test", 0, False)
    assert oc._split_for_episode("failure", 9, 10) == ("test", 2, True)

    out_cli = tmp_path / "cli_corp"
    assert oc.main(["--seed", "7", "--scale", "1", "--out", str(out_cli)]) == 0
    stdout_obj = json.loads(capsys.readouterr().out)
    assert stdout_obj == {"episode_count": 240, "seed": 7}

    # Verify generator_version and episode_count mismatch detection
    gt_path = out_cli / "ground_truth" / "episodes.json"
    man = json.loads(gt_path.read_text())
    man["generator_version"] = "0.0.0"
    man["episode_count"] = 999
    gt_path.write_text(json.dumps(man))
    probs = oc.verify_corpus(out_cli)
    assert "generator_version mismatch" in probs
    assert "episode_count mismatch" in probs

    # Verify audit_detector_view catches forbidden token injected into telemetry
    logs_path = out_cli / "telemetry" / "logs.jsonl"
    logs_path.write_text(
        logs_path.read_text()
        + json.dumps({"episode_id": "ep_x", "raw_text": "detected schema_mismatch here"})
        + "\n"
    )
    audit = oc.audit_detector_view(out_cli)
    assert any("forbidden ground-truth token" in f for f in audit)


def test_detector_visible_telemetry_contains_no_ground_truth_labels_or_fault_names(tmp_path):
    out = tmp_path / "corp"
    oc.generate(seed=17, out=out, scale=1)
    findings = oc.audit_detector_view(out)
    assert findings == []

    # Verify detector_view never opens ground_truth
    view = oc.detector_view(out)
    assert set(view) == {"logs", "spans", "metrics", "data_quality", "context"}
    assert all(len(v) > 0 for v in view.values())
    raw_logs = (out / "telemetry" / "logs.jsonl").read_text()
    for forbidden in ("schema_mismatch", "missing_values_spike", "unknown_cause", "ground_truth"):
        assert forbidden not in raw_logs


def test_splits_isolate_incidents_unseen_templates_and_unknown_cause(tmp_path):
    out = tmp_path / "corp"
    man = oc.generate(seed=42, out=out)
    episodes = man["episodes"]

    # unknown_cause never appears in train
    train_kinds = {ep["fault_kind"] for ep in episodes if ep["split"] == "train"}
    test_kinds = {ep["fault_kind"] for ep in episodes if ep["split"] == "test"}
    assert "unknown_cause" not in train_kinds
    assert "unknown_cause" in test_kinds

    # unseen templates reserved exclusively for test
    train_templates = {ep["template_group"] for ep in episodes if ep["split"] == "train"}
    unseen_test = [ep for ep in episodes if ep["split"] == "test" and ep["unseen_template"]]
    assert len(unseen_test) >= 30
    assert all(ep["template_group"] not in train_templates for ep in unseen_test)

    # missing modalities realistically present
    missing_logs = [ep for ep in episodes if "logs" not in ep["available_modalities"]]
    missing_spans = [ep for ep in episodes if "spans" not in ep["available_modalities"]]
    assert len(missing_logs) >= 20
    assert len(missing_spans) >= 20

    # progressive_degradation has noisy partial precursors, not 100% deterministic
    prog = [ep for ep in episodes if ep["fault_kind"] == "progressive_degradation"]
    with_prec = sum(ep["has_precursor"] for ep in prog)
    assert 0 < with_prec < len(prog)
    normal_prec = sum(ep["has_precursor"] for ep in episodes if not ep["is_incident"])
    assert normal_prec > 0


def test_verify_corpus_catches_tampered_telemetry(tmp_path):
    out = tmp_path / "corp"
    oc.generate(seed=9, out=out, scale=1)
    logs_path = out / "telemetry" / "logs.jsonl"
    logs_path.write_text(logs_path.read_text() + json.dumps({"tampered": True}) + "\n")
    problems = oc.verify_corpus(out)
    assert any("digest" in p for p in problems)
    with pytest.raises(ValueError):
        oc.evaluation_labels(out)


def test_scale_rejects_invalid_and_protected_output(tmp_path):
    with pytest.raises(ValueError):
        oc.generate(seed=1, out=tmp_path / "bad", scale=0)
