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

    def fake(config, output, ev, views, log, timeout, **limits):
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
    monkeypatch.setattr(pr, "run_one", lambda *a, **k: seen.append(a) or {"status": "resumed"})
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
    monkeypatch.setattr(pr, "run_one", lambda *a, **k: {"status": "failed"})
    monkeypatch.setattr(pr, "_head", lambda: "cafe")
    out = tmp_path / "x" / "y"
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "v", "--output"]
    assert pr.main([*argv, str(out), "--limit", "2"]) == 0
    assert capsys.readouterr().out == '{"failed": 2, "scheduled": 18}\n'
    assert pr.main([*argv, str(out), "--limit", "1"]) == 0  # an existing directory is reused


def test_attempt_log_lines_have_sorted_keys(tmp_path, monkeypatch):
    _fake_executor(tmp_path, monkeypatch, "exit 0\n")
    log = tmp_path / "l.jsonl"
    pr.run_one(_config(), tmp_path / "o", tmp_path, tmp_path, log, limits=_limits(tmp_path))
    keys = list(json.loads(log.read_text()))
    assert keys == sorted(keys)


# ---- bounded execution through tools.scratch (resource controls) ------------------------------


def _limits(tmp_path, **overrides):
    from contracts.resources import ResourceBudget

    budget = ResourceBudget(
        min_free_disk_gb=0.001,
        min_available_ram_gb=0.001,
        max_workers=2,
        worker_memory_gb=0.001,
        scratch_budget_gb=0.001,
    )
    values = {"budget": budget, "scratch_base": tmp_path / "scratch"} | overrides
    return pr.Limits(**values)


def _fake_executor(tmp_path, monkeypatch, body):
    """A stand-in 'python' that receives the real executor command line."""
    script = tmp_path / "fake_python"
    script.write_text("#!/bin/sh\n" + body)
    script.chmod(0o755)
    monkeypatch.setattr(pr.sys, "executable", str(script))
    return script


def _config():
    return pr.config_for(pr.schedule(["a"], LEDGER, seed=5)[0], study="s")


def test_a_successful_run_gets_its_own_scratch_as_tmpdir_and_leaves_none_behind(
    tmp_path, monkeypatch
):
    seen = tmp_path / "seen.txt"
    _fake_executor(tmp_path, monkeypatch, f'echo "$TMPDIR" > {seen}\nexit 0\n')
    config = _config()
    log = tmp_path / "log.jsonl"
    out = pr.run_one(
        config, tmp_path / "o", tmp_path / "e", tmp_path / "v", log, limits=_limits(tmp_path)
    )
    area = Path(seen.read_text().strip())
    assert area.parent == tmp_path / "scratch" and area.name.startswith(
        f"etlb-{config.digest()[:16]}-"
    )
    assert not area.exists()
    assert out["status"] == "completed" and out["returncode"] == 0 and out["stderr"] == ""
    assert "scratch_kept" not in out and "resource" not in out
    entry = json.loads(log.read_text())
    assert entry["digest"] == config.digest() and entry["status"] == "completed"
    assert entry["peak_scratch_bytes"] >= 0
    assert (tmp_path / "o" / "authorizations" / f"{config.digest()[:16]}.json").is_file()


def test_a_failed_run_keeps_its_scratch_and_the_stderr_tail(tmp_path, monkeypatch):
    _fake_executor(
        tmp_path,
        monkeypatch,
        'echo "$TMPDIR" > "$TMPDIR/marker"\n'
        "python3 -c \"import sys; print('x' * 500, file=sys.stderr)\"\nexit 3\n",
    )
    log = tmp_path / "log.jsonl"
    log.write_text("previous\n")
    out = pr.run_one(_config(), tmp_path / "o", tmp_path, tmp_path, log, limits=_limits(tmp_path))
    assert out["status"] == "failed" and out["returncode"] == 3 and out["stderr"] == "x" * 400
    kept = Path(out["scratch_kept"])
    assert kept.parent == tmp_path / "scratch" and (kept / "marker").is_file()
    assert log.read_text().splitlines()[0] == "previous" and len(log.read_text().splitlines()) == 2


def test_a_timeout_stops_the_process_group_and_is_logged_without_a_return_code(
    tmp_path, monkeypatch
):
    pidfile = tmp_path / "child.pid"
    _fake_executor(tmp_path, monkeypatch, f"sleep 60 &\necho $! > {pidfile}\nwait\n")
    log = tmp_path / "l.jsonl"
    out = pr.run_one(
        _config(), tmp_path / "o", tmp_path, tmp_path, log, timeout=1, limits=_limits(tmp_path)
    )
    assert out["status"] == "timeout" and "returncode" not in out and "stderr" not in out
    assert json.loads(log.read_text())["status"] == "timeout"
    import os
    import time

    child = int(pidfile.read_text())
    for _ in range(50):
        try:
            os.kill(child, 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        raise AssertionError("the background child of the run survived the timeout")


def test_a_run_that_overflows_the_scratch_budget_is_stopped_and_flagged(tmp_path, monkeypatch):
    _fake_executor(
        tmp_path,
        monkeypatch,
        'dd if=/dev/zero of="$TMPDIR/big" bs=1m count=8 2>/dev/null\nsleep 30\n',
    )
    from contracts.resources import ResourceBudget

    budget = ResourceBudget(
        min_free_disk_gb=0.001,
        min_available_ram_gb=0.001,
        scratch_budget_gb=0.001,
    )
    log = tmp_path / "l.jsonl"
    out = pr.run_one(
        _config(),
        tmp_path / "o",
        tmp_path,
        tmp_path,
        log,
        timeout=60,
        limits=_limits(tmp_path, budget=budget),
    )
    assert out["status"] == "failed" and out["resource"] == "scratch_over_budget"
    assert out["peak_scratch_bytes"] > 1_000_000 and Path(out["scratch_kept"]).exists()


def test_a_run_the_host_cannot_admit_is_deferred_and_not_logged(tmp_path, monkeypatch):
    from contracts.resources import ResourceBudget

    _fake_executor(tmp_path, monkeypatch, "echo should-not-run > " + str(tmp_path / "ran") + "\n")
    budget = ResourceBudget(min_free_disk_gb=10**9, min_available_ram_gb=0.001)
    log = tmp_path / "l.jsonl"
    out = pr.run_one(
        _config(), tmp_path / "o", tmp_path, tmp_path, log, limits=_limits(tmp_path, budget=budget)
    )
    assert out["status"] == "deferred" and out["digest"] == _config().digest()
    assert "free disk" in out["reasons"][0]
    assert not log.exists() and not (tmp_path / "ran").exists()
    assert not (tmp_path / "o" / "authorizations").exists()


def test_a_finished_run_is_resumed_without_scratch_or_log(tmp_path, monkeypatch):
    config = _config()
    done = tmp_path / config.digest()[:16]
    done.mkdir()
    (done / "result.json").write_text("{}")
    monkeypatch.setattr(pr.scratch, "run_bounded", lambda *a, **k: pytest.fail("must not run"))
    log = tmp_path / "log.jsonl"
    limits = _limits(tmp_path)
    assert pr.run_one(config, tmp_path, tmp_path, tmp_path, log, limits=limits) == {
        "status": "resumed",
        "digest": config.digest(),
    }
    assert not log.exists() and not (tmp_path / "scratch").exists()


def test_the_executor_command_line_is_exact_and_carries_the_timeout(tmp_path, monkeypatch):
    base = _config()
    calls = []

    def fake(command, area, budget_bytes, keep_ok, keep_failed, **kw):
        calls.append((command, budget_bytes, keep_ok, keep_failed, kw))
        return pr.scratch.Outcome(0, area, 0, False, False)

    monkeypatch.setattr(pr.scratch, "run_bounded", fake)
    limits = _limits(tmp_path)
    pr.run_one(
        base, tmp_path / "o", tmp_path / "e", tmp_path / "v", tmp_path / "l", 11, limits=limits
    )
    auth = tmp_path / "o" / "authorizations" / f"{base.digest()[:16]}.json"
    executor = str(Path(pr.__file__).with_name("unit_executor.py"))
    assert calls[0][0] == [
        sys.executable, executor,
        "--mode", "real", "--purpose", "pilot", "--study", "s",
        "--protocol", "P-TAB", "--detector", base.detector,
        "--seed", str(base.seed), "--faults", "0", "--budget", "0.01",
        "--groups", "a", "--category", "C2a",
        "--output", str(tmp_path / "o"), "--authorization", str(auth),
        "--evidence", str(tmp_path / "e"), "--views", str(tmp_path / "v"),
    ]  # fmt: skip
    assert calls[0][1:4] == (1073741, False, True)
    assert calls[0][4]["timeout_seconds"] == 11
    assert calls[0][4]["stdout"] is pr.subprocess.DEVNULL


def test_operator_profile_and_default_timeout_flags(tmp_path, monkeypatch):
    base = _config()
    calls = []

    def fake(command, area, budget_bytes, keep_ok, keep_failed, **kw):
        calls.append((command, kw))
        return pr.scratch.Outcome(0, area, 0, False, False)

    monkeypatch.setattr(pr.scratch, "run_bounded", fake)
    limits = _limits(tmp_path)

    def run(config, auth_dir=None):
        pr.run_one(
            config, tmp_path, tmp_path, tmp_path, tmp_path / "l", auth_dir=auth_dir, limits=limits
        )

    run(base)
    assert "--operator" not in calls[0][0] and "--profile" not in calls[0][0]
    assert calls[0][1]["timeout_seconds"] == pr.REGISTERED_TIMEOUT == 900
    run(ex.ExecutionConfig(**{**base.__dict__, "operator": "shift", "severity": 2.0}))
    assert calls[1][0][-6:] == [
        "--operator",
        "shift",
        "--severity",
        "2.0",
        "--preprocessing",
        "pooled",
    ]
    run(ex.ExecutionConfig(**{**base.__dict__, "preprocessing": "series_scaled"}))
    assert calls[2][0][-6:] == [
        "--operator", "registered", "--severity", "0.0", "--preprocessing", "series_scaled",
    ]  # fmt: skip
    run(dataclasses.replace(base, profile="small_source"), auth_dir=tmp_path / "auth")
    assert calls[3][0][-2:] == ["--profile", "small_source"]
    assert (
        tmp_path
        / "auth"
        / f"{dataclasses.replace(base, profile='small_source').digest()[:16]}.json"
    ).is_file()
    assert len(list((tmp_path / "auth").glob("*.json"))) == 1  # only this run used the given one


def test_worker_count_follows_the_budget_and_refuses_when_no_worker_fits():
    from contracts.resources import GIB, ResourceBudget

    budget = ResourceBudget(min_available_ram_gb=2, max_workers=3, worker_memory_gb=2)
    assert pr.worker_count("1", budget, None, 8) == 1
    assert pr.worker_count("auto", budget, 20 * GIB, 8) == 3
    assert pr.worker_count("auto", budget, 5 * GIB, 8) == 1
    assert pr.worker_count("auto", budget, 20 * GIB, 2) == 1
    with pytest.raises(RuntimeError, match="not enough available memory"):
        pr.worker_count("auto", budget, 1 * GIB, 8)
    for bad in ("0", "-1", "two", ""):
        with pytest.raises(ValueError, match="--workers"):
            pr.worker_count(bad, budget, 20 * GIB, 8)


def test_run_rows_counts_statuses_and_bounds_the_concurrency():
    import threading
    import time

    active, peak, lock = 0, 0, threading.Lock()

    def run(row):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        time.sleep(0.05)
        with lock:
            active -= 1
        return {"status": "failed" if row["n"] % 3 == 0 else "completed"}

    counts = pr.run_rows([{"n": n} for n in range(9)], run, workers=2)
    assert counts == {"failed": 3, "completed": 6} and peak == 2
    assert pr.run_rows([], run, workers=1) == {}


def test_concurrent_attempts_are_logged_one_valid_json_line_each(tmp_path, monkeypatch):
    _fake_executor(tmp_path, monkeypatch, "exit 0\n")
    rows = pr.schedule(["a"], LEDGER, seed=5)[:6]
    log = tmp_path / "attempts.jsonl"
    limits = _limits(tmp_path)
    counts = pr.run_rows(
        rows,
        lambda row: pr.run_one(
            pr.config_for(row), tmp_path / "o", tmp_path, tmp_path, log, limits=limits
        ),
        workers=3,
    )
    assert counts == {"completed": 6}
    lines = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(lines) == 6 and len({e["digest"] for e in lines}) == 6


def test_main_passes_the_limits_and_uses_the_requested_workers(tmp_path, monkeypatch, capsys):
    panel, evidence = _panel_and_evidence(tmp_path)
    seen = []
    monkeypatch.setattr(pr, "run_one", lambda *a, **k: seen.append(k) or {"status": "completed"})
    monkeypatch.setattr(pr, "_head", lambda: "cafe")
    monkeypatch.setattr(pr.resource_guard, "available_ram", lambda: 64 * pr.GIB)
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "v", "--limit", "3"]
    assert pr.main([*argv, "--output", str(tmp_path / "o"), "--workers", "auto"]) == 0
    assert len(seen) == 3 and all(isinstance(k["limits"], pr.Limits) for k in seen)
    assert json.loads(capsys.readouterr().out) == {"completed": 3, "scheduled": 18}


def test_main_refuses_to_start_when_no_worker_fits(tmp_path, monkeypatch):
    panel, evidence = _panel_and_evidence(tmp_path)
    monkeypatch.setattr(pr, "run_one", lambda *a, **k: pytest.fail("must not run"))
    monkeypatch.setattr(pr.resource_guard, "available_ram", lambda: 1 * pr.GIB)
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "v", "--workers", "auto"]
    with pytest.raises(RuntimeError, match="not enough available memory"):
        pr.main([*argv, "--output", str(tmp_path / "o")])
    assert not (tmp_path / "o").exists()


# ---- pinned behaviour of the resource wiring (survivors of the focused mutation run) ---------


def test_default_limits_carry_the_layered_settings_and_the_environment(monkeypatch, tmp_path):
    import types

    seen = {}

    def fake_load(root, env):
        seen["args"] = (root, env)
        return types.SimpleNamespace(
            resources="budget",
            scratch_dir=str(tmp_path / "s"),
            keep_scratch_on_success=True,
            keep_scratch_on_failure=False,
        )

    monkeypatch.setattr(pr, "load", fake_load)
    limits = pr.default_limits(tmp_path, "ci")
    assert seen["args"] == (tmp_path, "ci")
    assert limits == pr.Limits("budget", tmp_path / "s", True, False)
    assert isinstance(limits.scratch_base, Path)
    monkeypatch.setattr(
        pr,
        "load",
        lambda root, env: types.SimpleNamespace(
            resources="b",
            scratch_dir="",
            keep_scratch_on_success=False,
            keep_scratch_on_failure=True,
        ),
    )
    assert pr.default_limits(tmp_path).scratch_base is None


def test_worker_count_refusal_message_is_exact():
    from contracts.resources import ResourceBudget

    with pytest.raises(RuntimeError) as error:
        pr.worker_count("auto", ResourceBudget(), 1 * pr.GIB, 8)
    assert str(error.value) == "not enough available memory to start a worker; nothing was run"


def test_an_unregistered_protocol_is_refused_by_the_registered_order():
    ledger = {"a": {"categories": ["C1"], "protocols": ["P-XXX"]}}
    with pytest.raises((ValueError, KeyError)) as error:
        pr.schedule(["a"], ledger)
    assert isinstance(error.value, ValueError)


def test_run_one_creates_a_nested_output_directory(tmp_path, monkeypatch):
    _fake_executor(tmp_path, monkeypatch, "exit 0\n")
    out = pr.run_one(
        _config(),
        tmp_path / "x" / "y",
        tmp_path,
        tmp_path,
        tmp_path / "l",
        limits=_limits(tmp_path),
    )
    assert out["status"] == "completed" and (tmp_path / "x" / "y").is_dir()


def test_a_host_below_the_memory_budget_defers_the_run(tmp_path, monkeypatch):
    from contracts.resources import ResourceBudget

    _fake_executor(tmp_path, monkeypatch, "exit 0\n")
    monkeypatch.setattr(pr.resource_guard, "available_ram", lambda: 1)
    budget = ResourceBudget(min_free_disk_gb=0.001, min_available_ram_gb=1.0)
    out = pr.run_one(
        _config(), tmp_path / "o", tmp_path, tmp_path, tmp_path / "l",
        limits=_limits(tmp_path, budget=budget),
    )  # fmt: skip
    assert out["status"] == "deferred" and "available memory" in out["reasons"][0]


def test_optional_flags_extend_the_command_instead_of_replacing_it(tmp_path, monkeypatch):
    calls = []

    def fake(command, area, budget_bytes, keep_ok, keep_failed, **kw):
        calls.append(command)
        return pr.scratch.Outcome(0, area, 0, False, False)

    monkeypatch.setattr(pr.scratch, "run_bounded", fake)
    base = _config()
    for config in (
        ex.ExecutionConfig(**{**base.__dict__, "operator": "shift", "severity": 2.0}),
        dataclasses.replace(base, profile="small_source"),
    ):
        pr.run_one(config, tmp_path, tmp_path, tmp_path, tmp_path / "l", limits=_limits(tmp_path))
    for command in calls:
        assert command[0] == pr.sys.executable and command[2:4] == ["--mode", "real"]
        assert "--protocol" in command and "--authorization" in command


def test_the_logged_entry_carries_the_exact_configuration(tmp_path, monkeypatch):
    _fake_executor(tmp_path, monkeypatch, "exit 0\n")
    config = _config()
    log = tmp_path / "l.jsonl"
    pr.run_one(config, tmp_path / "o", tmp_path, tmp_path, log, limits=_limits(tmp_path))
    entry = json.loads(log.read_text())
    assert entry["config"] == json.loads(json.dumps(config.__dict__))
    assert entry["digest"] == config.digest()


def test_a_short_stderr_is_kept_whole(tmp_path, monkeypatch):
    _fake_executor(tmp_path, monkeypatch, "echo abc >&2\nexit 1\n")
    out = pr.run_one(
        _config(), tmp_path / "o", tmp_path, tmp_path, tmp_path / "l", limits=_limits(tmp_path)
    )
    assert out["status"] == "failed" and out["stderr"] == "abc"


def test_help_documents_each_option(capsys):
    with pytest.raises(SystemExit):
        pr.main(["--help"])
    text = " ".join(capsys.readouterr().out.split())
    for phrase in (
        "JSON list of [group, protocol] pairs",
        "stop after N runs (0 = all)",
        "parallel runs: a number or 'auto'",
        "settings environment (config/environments)",
    ):
        assert phrase in text


def test_main_passes_the_environment_and_the_host_cpu_count(tmp_path, monkeypatch):
    panel, evidence = _panel_and_evidence(tmp_path)
    seen = {}
    real = pr.default_limits

    def fake_limits(env=None):
        seen.setdefault("env", env)
        return real()

    monkeypatch.setattr(pr, "default_limits", fake_limits)
    monkeypatch.setattr(pr, "run_one", lambda *a, **k: {"status": "completed"})
    monkeypatch.setattr(pr, "_head", lambda: "cafe")
    cpus = []

    def fake_workers(spec, budget, ram, cpu):
        cpus.append(cpu)
        return 1

    monkeypatch.setattr(pr, "worker_count", fake_workers)
    argv = ["--panel", str(panel), "--evidence", str(evidence), "--views", "v", "--limit", "1"]
    monkeypatch.setattr(pr.os, "cpu_count", lambda: 8)
    assert pr.main([*argv, "--output", str(tmp_path / "o"), "--env", "ci"]) == 0
    monkeypatch.setattr(pr.os, "cpu_count", lambda: None)
    assert pr.main([*argv, "--output", str(tmp_path / "o2")]) == 0
    assert seen["env"] == "ci" and cpus == [8, 1]


def test_an_error_in_one_run_cancels_the_pending_ones_and_is_raised():
    started = []

    def run(row):
        started.append(row["n"])
        if row["n"] == 0:
            raise RuntimeError("boom")
        import time

        time.sleep(0.2)
        return {"status": "completed"}

    with pytest.raises(RuntimeError, match="boom"):
        pr.run_rows([{"n": n} for n in range(8)], run, workers=1)
    assert started == [0]


def test_every_non_default_option_appends_its_flag_and_interrupts_stop_the_run(
    tmp_path, monkeypatch
):
    calls = []

    def fake(command, area, budget_bytes, keep_ok, keep_failed, **kw):
        calls.append((command, kw))
        return pr.scratch.Outcome(0, area, 0, False, False)

    monkeypatch.setattr(pr.scratch, "run_bounded", fake)

    def run(config):
        auth = tmp_path / "auth"
        pr.run_one(
            config, tmp_path, tmp_path, tmp_path, tmp_path / "l",
            auth_dir=auth, limits=_limits(tmp_path),
        )  # fmt: skip
        command = calls[-1][0]
        cut = command.index("--authorization") + 1
        return command[:cut] + command[cut + 1 :]  # the record name follows the digest

    base = _config()
    plain = run(base)
    factors = {name: 0.25 for name, _ in ex.FACTOR_DEFAULTS}
    changed = dataclasses.replace(
        base, fit_cap=100, representation="encoded", rule_set="other", **factors
    )
    expected = ["--fit-cap", "100", "--representation", "encoded", "--rule-set", "other"]
    for name, _ in ex.FACTOR_DEFAULTS:
        expected += ["--" + name.replace("_", "-"), "0.25"]
    assert any("_" in name for name, _ in ex.FACTOR_DEFAULTS)
    assert run(changed) == plain + expected
    assert calls[-1][1]["stop_on_interrupt"] is True
