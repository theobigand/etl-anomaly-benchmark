"""A run ends sealed: a manifest of file hashes plus a status, verifiable later."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import run_seal


def make_run(root: Path) -> Path:
    run = root / "run-1"
    (run / "sub").mkdir(parents=True)
    (run / "scores.csv").write_text("a,b\n1,2\n")
    (run / "sub" / "log.txt").write_text("done\n")
    return run


def test_seal_writes_manifest_and_status(tmp_path):
    run = make_run(tmp_path)
    run_seal.seal(run, "ok")
    manifest = (run / run_seal.MANIFEST).read_text().splitlines()
    assert [line.split("  ", 1)[1] for line in manifest] == ["scores.csv", "sub/log.txt"]
    assert json.loads((run / run_seal.STATUS).read_text())["status"] == "ok"
    assert run_seal.verify(run) == []


def test_verify_reports_changed_missing_and_extra_files(tmp_path):
    run = make_run(tmp_path)
    run_seal.seal(run, "ok")
    (run / "scores.csv").write_text("a,b\n9,9\n")
    (run / "sub" / "log.txt").unlink()
    (run / "new.txt").write_text("x")
    problems = run_seal.verify(run)
    assert "changed: scores.csv" in problems
    assert "missing: sub/log.txt" in problems
    assert "extra: new.txt" in problems


def test_failed_run_is_sealed_and_keeps_diagnostics(tmp_path):
    run = make_run(tmp_path)
    run_seal.seal(run, "failed", reason="exit 3")
    status = json.loads((run / run_seal.STATUS).read_text())
    assert status == {"status": "failed", "reason": "exit 3"}
    assert (run / "sub" / "log.txt").is_file()
    assert run_seal.verify(run) == []


def test_sealed_run_cannot_be_sealed_again(tmp_path):
    run = make_run(tmp_path)
    run_seal.seal(run, "ok")
    with pytest.raises(run_seal.SealError, match="already sealed"):
        run_seal.seal(run, "ok")


def test_unknown_status_and_missing_directory_are_refused(tmp_path):
    run = make_run(tmp_path)
    with pytest.raises(run_seal.SealError, match="status"):
        run_seal.seal(run, "weird")
    with pytest.raises(run_seal.SealError, match="not a directory"):
        run_seal.seal(tmp_path / "nope", "ok")


def test_verify_of_unsealed_run_is_a_problem(tmp_path):
    assert run_seal.verify(make_run(tmp_path)) == ["not sealed: no manifest"]


def test_main_returns_nonzero_on_a_tampered_run(tmp_path, capsys):
    run = make_run(tmp_path)
    assert run_seal.main(["seal", str(run), "--status", "ok"]) == 0
    assert run_seal.main(["verify", str(run)]) == 0
    (run / "scores.csv").write_text("tampered")
    assert run_seal.main(["verify", str(run)]) == 1
    assert "changed: scores.csv" in capsys.readouterr().out
