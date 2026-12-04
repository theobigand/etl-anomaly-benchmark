"""Pilot runner: schedule, derived seeds, bound authorizations, isolated resumable execution."""

from __future__ import annotations

import json

import pilot_runner as pr
import pytest
import unit_executor as ex

LEDGER = {
    "a": {"categories": ["C2a"], "protocols": ["P-TAB"]},
    "multi": {"categories": ["C2b", "C5", "C6"], "protocols": ["P-TAB", "P-REL", "P-NEST"]},
    "ts": {"categories": ["C3"], "protocols": ["P-TS"]},
}


def test_schedule_has_one_category_per_participation_and_all_family_members():
    rows = pr.schedule(["a", "multi", "ts"], LEDGER)
    parts = {(r["group"], r["protocol"]): r["category"] for r in rows}
    assert parts[("multi", "P-TAB")] == "C2b"
    assert parts[("multi", "P-REL")] == "C5" and parts[("multi", "P-NEST")] == "C6"
    assert len(parts) == 5  # no category cross product
    detectors = {r["detector"] for r in rows if r["group"] == "a"}
    assert detectors == {"zscore", "iqr", *pr.ML_FAMILY}
    rel = {r["detector"] for r in rows if r["protocol"] == "P-REL"}
    assert rel == {"rule_baseline", *pr.ML_FAMILY}


def test_primary_protocols_are_scheduled_first():
    order = [r["protocol"] for r in pr.schedule(["multi", "ts", "a"], LEDGER)]
    first_other = next(i for i, p in enumerate(order) if p not in ("P-TAB", "P-TS"))
    assert all(p in ("P-TAB", "P-TS") for p in order[:first_other])
    assert all(p not in ("P-TAB", "P-TS") for p in order[first_other:])


def test_seed_is_derived_deterministically_and_shared_by_detectors():
    s1 = pr.derive_seed(207645263, "a", "P-TAB")
    assert s1 == pr.derive_seed(207645263, "a", "P-TAB")
    assert s1 != pr.derive_seed(207645263, "a", "P-TS") != pr.derive_seed(1, "a", "P-TS")
    rows = pr.schedule(["a"], LEDGER, seed=207645263)
    assert {r["seed"] for r in rows} == {s1}


def test_authorization_is_bound_to_the_configuration(tmp_path):
    row = pr.schedule(["a"], LEDGER, seed=5)[0]
    config = pr.config_for(row, study="pilot-2026-12-04")
    path = pr.write_authorization(tmp_path, config)
    record = json.loads(path.read_text())
    assert record["config_sha256"] == config.digest() and record["groups"] == ["a"]
    assert record["unit"] == "row" and record["detectors"] == [row["detector"]]
    assert config.mode == "real" and config.purpose == "pilot"
    assert config.faults == 0 and config.budget == ex.REAL_BUDGET


def test_run_one_logs_every_attempt_and_classifies_timeout(tmp_path, monkeypatch):
    row = pr.schedule(["a"], LEDGER, seed=5)[0]
    config = pr.config_for(row, study="s")

    def fake(cmd, **kw):
        raise pr.subprocess.TimeoutExpired(cmd, kw["timeout"])

    monkeypatch.setattr(pr.subprocess, "run", fake)
    log = tmp_path / "attempts.jsonl"
    outcome = pr.run_one(
        config, tmp_path / "out", tmp_path / "ev", tmp_path / "views", log, timeout=1
    )
    assert outcome["status"] == "timeout"
    assert json.loads(log.read_text().splitlines()[0])["status"] == "timeout"
    with pytest.raises(ValueError):
        pr.derive_seed(1, "", "P-TAB")


def test_manifest_records_commit_seed_and_panel_digest_once(tmp_path):
    panel = {"panel_sha256": "abc", "groups": ["a"]}
    path = pr.write_manifest(tmp_path, panel, 5, "deadbeef")
    first = json.loads(path.read_text())
    assert first["commit"] == "deadbeef" and first["panel_sha256"] == "abc"
    pr.write_manifest(tmp_path, panel, 6, "other")
    assert json.loads(path.read_text()) == first


def test_select_keeps_only_listed_participations():
    rows = pr.schedule(["a", "multi", "ts"], LEDGER, seed=1)
    picked = pr.select(rows, [["a", "P-TAB"], ["ts", "P-TS"]])
    assert {(r["group"], r["protocol"]) for r in picked} == {("a", "P-TAB"), ("ts", "P-TS")}
    assert len(picked) == 18
    assert pr.select(rows, []) == []
