"""Pilot runner: schedule, derived seeds, bound authorizations, isolated resumable execution."""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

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


class _Done:
    def __init__(self, returncode=0, stderr="", stdout=""):
        self.returncode, self.stderr, self.stdout = returncode, stderr, stdout


def test_schedule_rows_are_exact_and_ordered_for_one_group():
    rows = pr.schedule(["a"], LEDGER, seed=3)
    seed = pr.derive_seed(3, "a", "P-TAB")
    assert rows[0] == {
        "group": "a",
        "category": "C2a",
        "protocol": "P-TAB",
        "detector": "copod",
        "seed": seed,
    }
    assert [r["detector"] for r in rows] == sorted((*pr.pa.RULE_FAMILY["P-TAB"], *pr.ML_FAMILY))


def test_category_falls_back_to_the_first_sorted_category_when_none_is_registered():
    assert pr._category(["C9", "C7"], "P-TS") == "C7"
    assert pr._category(["C2b", "C2a"], "P-TAB") == "C2a"


def test_seed_is_the_first_eight_hex_digits_of_the_registered_hash():
    import hashlib

    digest = hashlib.sha256(b"207645263:g:P-TAB").hexdigest()
    assert pr.derive_seed(207645263, "g", "P-TAB") == int(digest[:8], 16)
    with pytest.raises(ValueError, match="^group and protocol are required$"):
        pr.derive_seed(1, "", "P-TAB")
    with pytest.raises(ValueError, match="^group and protocol are required$"):
        pr.derive_seed(1, "g", "")


def test_config_for_is_the_exact_real_configuration_of_the_pilot():
    row = {"group": "g", "category": "C3", "protocol": "P-TS", "detector": "hbos", "seed": 9}
    assert pr.config_for(row) == ex.ExecutionConfig(
        protocol="P-TS",
        detector="hbos",
        mode="real",
        purpose="pilot",
        study="unit-pilot-2026-12-04",
        seed=9,
        faults=0,
        budget=ex.REAL_BUDGET,
        groups=("g",),
        category="C3",
    )
    assert pr.config_for(row, study="other").study == "other"


def test_authorization_file_name_and_content_are_exact(tmp_path):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=1)[0], study="s")
    path = pr.write_authorization(tmp_path / "new" / "dir", config)
    assert path == tmp_path / "new" / "dir" / f"{config.digest()[:16]}.json"
    record = {
        "protocol": "P-TAB",
        "unit": "row",
        "groups": ["a"],
        "study": "s",
        "purpose": "pilot",
        "detectors": [config.detector],
        "config_sha256": config.digest(),
    }
    assert path.read_text() == json.dumps(record, indent=1, sort_keys=True) + "\n"


def test_run_one_runs_the_executor_with_the_exact_command_and_logs_the_attempt(
    tmp_path, monkeypatch
):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    seen = {}

    def fake(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        return _Done(0, "")

    monkeypatch.setattr(pr.subprocess, "run", fake)
    log = tmp_path / "log.jsonl"
    out = pr.run_one(config, tmp_path / "o", tmp_path / "e", tmp_path / "v", log, timeout=11)
    auth = tmp_path / "o" / "authorizations" / f"{config.digest()[:16]}.json"
    executor = str(Path(pr.__file__).with_name("unit_executor.py"))
    assert seen["cmd"] == [
        sys.executable, executor,
        "--mode", "real", "--purpose", "pilot", "--study", "s",
        "--protocol", "P-TAB", "--detector", config.detector,
        "--seed", str(config.seed), "--faults", "0", "--budget", "0.01",
        "--groups", "a", "--category", "C2a",
        "--output", str(tmp_path / "o"), "--authorization", str(auth),
        "--evidence", str(tmp_path / "e"), "--views", str(tmp_path / "v"),
    ]  # fmt: skip
    assert seen["kw"] == {"capture_output": True, "text": True, "timeout": 11, "check": False}
    assert out["status"] == "completed" and out["returncode"] == 0 and out["stderr"] == ""
    assert json.loads(log.read_text()) == {
        "digest": config.digest(),
        "config": json.loads(json.dumps(config.__dict__)),
        "status": "completed",
        "returncode": 0,
        "stderr": "",
    }
    assert log.read_text().endswith("\n") and auth.is_file()


def test_run_one_names_a_non_registered_profile_on_the_executor_command_line(tmp_path, monkeypatch):
    base = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    commands = []

    def fake(cmd, **kw):
        commands.append(cmd)
        return _Done(0, "")

    monkeypatch.setattr(pr.subprocess, "run", fake)
    for index, profile in enumerate(("registered", "small_source")):
        config = dataclasses.replace(base, profile=profile)
        pr.run_one(
            config, tmp_path / "o", tmp_path / "e", tmp_path / "v", tmp_path / f"{index}.jsonl"
        )
    assert "--profile" not in commands[0]
    assert commands[1][-2:] == ["--profile", "small_source"]
    # the authorization file name carries the digest, which depends on the profile
    plain = [part for part in commands[0] if "authorizations" not in part]
    assert [part for part in commands[1][:-2] if "authorizations" not in part] == plain


def test_run_one_marks_failures_keeps_the_stderr_tail_and_appends_to_the_log(tmp_path, monkeypatch):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    monkeypatch.setattr(pr.subprocess, "run", lambda cmd, **kw: _Done(3, " " + "x" * 500 + " \n"))
    log = tmp_path / "log.jsonl"
    log.write_text("previous\n")
    out = pr.run_one(config, tmp_path, tmp_path, tmp_path, log)
    assert out["status"] == "failed" and out["returncode"] == 3
    assert out["stderr"] == "x" * 400
    assert log.read_text().splitlines()[0] == "previous" and len(log.read_text().splitlines()) == 2


def test_run_one_uses_the_registered_timeout_and_a_custom_authorization_directory(
    tmp_path, monkeypatch
):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    seen = {}
    monkeypatch.setattr(pr.subprocess, "run", lambda cmd, **kw: seen.update(kw) or _Done(0))
    pr.run_one(config, tmp_path, tmp_path, tmp_path, tmp_path / "l", auth_dir=tmp_path / "auth")
    assert seen["timeout"] == pr.REGISTERED_TIMEOUT == 900
    assert (tmp_path / "auth" / f"{config.digest()[:16]}.json").is_file()
    assert not (tmp_path / "authorizations").exists()


def test_run_one_skips_a_finished_run_without_logging(tmp_path, monkeypatch):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    done = tmp_path / config.digest()[:16]
    done.mkdir()
    (done / "result.json").write_text("{}")
    monkeypatch.setattr(pr.subprocess, "run", lambda *a, **k: pytest.fail("must not run"))
    log = tmp_path / "log.jsonl"
    assert pr.run_one(config, tmp_path, tmp_path, tmp_path, log) == {
        "status": "resumed",
        "digest": config.digest(),
    }
    assert not log.exists() and not (tmp_path / "authorizations").exists()


def test_run_one_passes_operator_flags_only_for_non_default_arms(tmp_path, monkeypatch):
    base = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    cmds = []
    monkeypatch.setattr(pr.subprocess, "run", lambda cmd, **kw: cmds.append(cmd) or _Done(0))
    pr.run_one(base, tmp_path, tmp_path, tmp_path, tmp_path / "l")
    assert "--operator" not in cmds[0]
    arm = ex.ExecutionConfig(**{**base.__dict__, "operator": "shift", "severity": 2.0})
    pr.run_one(arm, tmp_path, tmp_path, tmp_path, tmp_path / "l")
    assert cmds[1][-6:] == ["--operator", "shift", "--severity", "2.0", "--preprocessing", "pooled"]
    scaled = ex.ExecutionConfig(**{**base.__dict__, "preprocessing": "series_scaled"})
    pr.run_one(scaled, tmp_path, tmp_path, tmp_path, tmp_path / "l")
    assert cmds[2][-6:] == [
        "--operator", "registered", "--severity", "0.0", "--preprocessing", "series_scaled",
    ]  # fmt: skip


def test_timeout_is_logged_with_its_status_and_no_return_code(tmp_path, monkeypatch):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")

    def boom(cmd, **kw):
        raise pr.subprocess.TimeoutExpired(cmd, 1)

    monkeypatch.setattr(pr.subprocess, "run", boom)
    log = tmp_path / "l.jsonl"
    out = pr.run_one(config, tmp_path, tmp_path, tmp_path, log)
    assert out["status"] == "timeout" and "returncode" not in out
    assert json.loads(log.read_text())["status"] == "timeout"


def test_manifest_is_written_once_with_exact_fields(tmp_path):
    panel = {"panel_sha256": "abc", "groups": ["g1", "g2"]}
    path = pr.write_manifest(tmp_path, panel, 5, "deadbeef")
    assert path == tmp_path / "manifest.json"
    record = {
        "commit": "deadbeef",
        "owner_seed": 5,
        "panel_sha256": "abc",
        "study": pr.STUDY,
        "groups": ["g1", "g2"],
    }
    assert path.read_text() == json.dumps(record, indent=1, sort_keys=True) + "\n"
    pr.write_manifest(tmp_path, {"panel_sha256": "zzz", "groups": []}, 9, "other")
    assert path.read_text() == json.dumps(record, indent=1, sort_keys=True) + "\n"


def test_head_returns_the_stripped_commit_of_the_repository(monkeypatch):
    seen = {}

    def fake(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        return _Done(0, "", "abc123\n")

    monkeypatch.setattr(pr.subprocess, "run", fake)
    assert pr._head() == "abc123"
    assert seen["cmd"] == ["git", "rev-parse", "HEAD"]
    assert seen["kw"] == {"capture_output": True, "text": True, "check": True}


def _panel_and_evidence(tmp_path):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    ledger = {"groups": LEDGER}
    (evidence / "utilization_ledger.json").write_text(json.dumps(ledger))
    panel = tmp_path / "panel.json"
    panel.write_text(json.dumps({"groups": ["a", "ts"], "panel_sha256": "pp"}))
    return panel, evidence


def test_main_schedules_the_panel_and_reports_counts(tmp_path, monkeypatch, capsys):
    panel, evidence = _panel_and_evidence(tmp_path)
    calls = []

    def fake(config, output, ev, views, log, timeout):
        calls.append((config, output, ev, views, log, timeout))
        return {"status": "completed" if len(calls) % 3 else "failed"}

    monkeypatch.setattr(pr, "run_one", fake)
    monkeypatch.setattr(pr, "_head", lambda: "cafe")
    out = tmp_path / "out"
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "vw"]
    assert pr.main([*argv, "--output", str(out), "--seed", "5", "--timeout", "42"]) == 0
    rows = pr.schedule(["a", "ts"], LEDGER, 5)
    assert [c[0] for c in calls] == [pr.config_for(r) for r in rows]
    assert calls[0][1:] == (out, evidence, Path("vw"), out / "attempts.jsonl", 42)
    expected = {"completed": 12, "failed": 6, "scheduled": 18}
    assert json.loads(capsys.readouterr().out) == expected
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["commit"] == "cafe" and manifest["owner_seed"] == 5


def test_main_limit_only_default_seed_and_timeout(tmp_path, monkeypatch, capsys):
    panel, evidence = _panel_and_evidence(tmp_path)
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a: seen.append(a) or {"status": "resumed"})
    monkeypatch.setattr(pr, "_head", lambda: "cafe")
    only = tmp_path / "only.json"
    only.write_text(json.dumps([["a", "P-TAB"]]))
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "v", "--output"]
    pr.main([*argv, str(tmp_path / "o1"), "--only", str(only)])
    assert len(seen) == 9 and {a[0].groups for a in seen} == {("a",)}
    assert {a[0].seed for a in seen} == {pr.derive_seed(207645263, "a", "P-TAB")}
    assert {a[5] for a in seen} == {900}
    seen.clear()
    pr.main([*argv, str(tmp_path / "o2"), "--limit", "4"])
    assert len(seen) == 4


def test_main_requires_its_paths_and_documents_itself(capsys):
    full = ["--panel", "p", "--evidence", "e", "--views", "v", "--output", "o"]
    for drop in range(0, 8, 2):
        with pytest.raises(SystemExit) as stopped:
            pr.main(full[:drop] + full[drop + 2 :])
        assert stopped.value.code == 2
    with pytest.raises(SystemExit):
        pr.main(["--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert pr.__doc__.splitlines()[0] in text
    assert "JSON list of [group, protocol] pairs" in text
    assert "stop after N runs (0 = all)" in text


def test_default_seed_is_the_owner_seed_and_protocols_follow_the_registered_order():
    ledger = {
        "zz": {"categories": ["C2a", "C6", "C5"], "protocols": ["P-NEST", "P-TAB", "P-REL"]},
        "aa": {"categories": ["C4"], "protocols": ["P-SEQ"]},
    }
    rows = pr.schedule(["zz", "aa"], ledger)
    assert rows == pr.schedule(["zz", "aa"], ledger, 207645263)
    order = []
    for r in rows:
        if (r["group"], r["protocol"]) not in order:
            order.append((r["group"], r["protocol"]))
    assert order == [("zz", "P-TAB"), ("aa", "P-SEQ"), ("zz", "P-REL"), ("zz", "P-NEST")]


def test_main_prints_sorted_counts_creates_nested_output_and_stops_at_the_limit(
    tmp_path, monkeypatch, capsys
):
    panel, evidence = _panel_and_evidence(tmp_path)
    monkeypatch.setattr(pr, "run_one", lambda *a: {"status": "failed"})
    monkeypatch.setattr(pr, "_head", lambda: "cafe")
    out = tmp_path / "x" / "y"
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "v", "--output"]
    assert pr.main([*argv, str(out), "--limit", "2"]) == 0
    assert capsys.readouterr().out == '{"failed": 2, "scheduled": 18}\n'
    assert pr.main([*argv, str(out), "--limit", "1"]) == 0  # an existing directory is reused


def test_attempt_log_lines_have_sorted_keys(tmp_path, monkeypatch):
    config = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    monkeypatch.setattr(pr.subprocess, "run", lambda cmd, **kw: _Done(0))
    log = tmp_path / "l.jsonl"
    pr.run_one(config, tmp_path, tmp_path, tmp_path, log)
    keys = list(json.loads(log.read_text()))
    assert keys == sorted(keys)


def test_operator_flags_extend_the_base_command(tmp_path, monkeypatch):
    base = pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")
    cmds = []
    monkeypatch.setattr(pr.subprocess, "run", lambda cmd, **kw: cmds.append(cmd) or _Done(0))
    pr.run_one(base, tmp_path, tmp_path, tmp_path, tmp_path / "l")
    arm = ex.ExecutionConfig(**{**base.__dict__, "operator": "shift", "severity": 2.0})
    pr.run_one(arm, tmp_path, tmp_path, tmp_path, tmp_path / "l")
    assert cmds[1][: len(cmds[0])][:3] == cmds[0][:3]
    assert "--protocol" in cmds[1] and "--authorization" in cmds[1]
