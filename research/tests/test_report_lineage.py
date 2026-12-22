"""The lineage index names exactly the runs a published arm aggregates, or fails (#341)."""

import csv
import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import report_lineage as rl  # noqa: E402

ARM = "P-TAB|shift|2.0|pooled"


def run(**changes):
    row = {
        "protocol": "P-TAB",
        "operator": "shift",
        "severity": "2",
        "preprocessing": "pooled",
        "group": "g1",
        "detector": "zscore",
        "directory": "d",
        "run": "r1",
        "digest": "x1",
        "superseded": "False",
    }
    return {**row, **changes}


def report(clusters=("c1",), completed=1, analysis=True):
    body = {
        "differences": dict.fromkeys(clusters, 0.1),
        "analysis": {"mean": 1} if analysis else None,
    }
    return {"completed_runs": completed, "arms": {ARM: body}}


def test_a_run_counts_only_with_the_arm_family_and_cluster_of_the_estimate():
    wanted = [run(), run(detector="knn", run="r2")]
    other = [
        run(detector="rule_baseline", run="r3"),
        run(group="g9", run="r4"),
        run(group="g2", run="r5"),
        run(severity="3.0", run="r6"),
    ]
    found = rl.select(report(completed=6), wanted + other, {"g1": "c1", "g2": "c2"})
    assert [(a, c, r["run"]) for a, c, r in found] == [(ARM, "c1", "r1"), (ARM, "c1", "r2")]
    # an arm without a published estimate is not indexed
    assert rl.select(report(analysis=False), [run()], {"g1": "c1"}) == []


def test_a_selection_that_does_not_reproduce_the_report_fails():
    with pytest.raises(rl.LineageError, match="1 stored runs, the report aggregates 2"):
        rl.select(report(completed=2), [run()], {"g1": "c1"})
    with pytest.raises(rl.LineageError, match=r"clusters \['c2'\] differ"):
        rl.select(report(clusters=("c1", "c2")), [run()], {"g1": "c1"})
    assert len(rl.select(report(), [run(), run(run="r2")], {"g1": "c1"}, extra=1)) == 2


def test_the_command_writes_a_reproducible_index_from_the_store(tmp_path, monkeypatch, capsys):
    root, store = tmp_path / "repo", tmp_path / "store"
    evidence = root / rl.EVIDENCE
    (evidence / "s/analysis").mkdir(parents=True)
    (evidence / "s/analysis/report.json").write_text(json.dumps(report()))
    (evidence / "s/mapping.json").write_text(json.dumps({"clusters": {"g1": "c1"}}))
    study = rl.Study(("d",), "s/mapping.json", rl.REPLAY)
    monkeypatch.setattr(rl, "REPORTS", {"s/analysis/report.json": study})
    rows = [run(run="r2"), run(), run(run="old", superseded="True"), run(run="x", directory="e")]
    text = io.StringIO()
    writer = csv.DictWriter(text, list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    (store / rl.LEDGER).parent.mkdir(parents=True)
    (store / rl.LEDGER).write_bytes(gzip.compress(text.getvalue().encode()))
    for name in ("r1", "r2"):
        (store / "d" / name).mkdir(parents=True)
        (store / "d" / name / "result.json").write_text("{}")
    (evidence / "s/analysis/report.json").write_text(json.dumps(report(completed=2)))
    out = tmp_path / "new/lineage.csv.gz"
    index = rl.index
    monkeypatch.setattr(rl, "index", lambda artifacts: index(artifacts, root))
    assert rl.main(["--artifacts", str(store), "--out", str(out)]) == 0
    assert capsys.readouterr().out == '{"runs": 2, "reports": 1}\n'
    first = out.read_bytes()
    report_sha = hashlib.sha256((evidence / "s/analysis/report.json").read_bytes()).hexdigest()
    result_sha = hashlib.sha256(b"{}").hexdigest()
    text = "".join(
        f"{rl.EVIDENCE}/s/analysis/report.json,{report_sha},{ARM},c1,g1,zscore,d,"
        f"replay_reproduction,{name},x1,{result_sha}\n"
        for name in ("r1", "r2")
    )
    header = (
        "report_path,report_sha256,arm,cluster,group_id,detector,directory,run_origin,run,"
        "digest,result_sha256\n"
    )
    assert first == gzip.compress((header + text).encode(), mtime=0)
    assert rl.main(["--artifacts", str(store), "--out", str(out)]) == 0
    assert out.read_bytes() == first


def test_the_committed_index_matches_the_committed_reports():
    path = rl.ROOT / rl.EVIDENCE / "report_lineage_2026-12-22/lineage.csv.gz"
    with gzip.open(path, "rt", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["report_path"] for r in rows} == {f"{rl.EVIDENCE}/{n}" for n in rl.REPORTS}
    for name, digest in {(r["report_path"], r["report_sha256"]) for r in rows}:
        content = (rl.ROOT / name).read_bytes()
        assert hashlib.sha256(content).hexdigest() == digest
        for arm, body in json.loads(content)["arms"].items():
            if body.get("analysis"):
                got = {r["cluster"] for r in rows if r["report_path"] == name and r["arm"] == arm}
                assert got == set(body["differences"]), (name, arm)


def test_the_command_requires_its_two_paths_and_describes_them(monkeypatch, capsys, tmp_path):
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit):
        rl.main(["--help"])
    text = capsys.readouterr().out
    assert "Which stored runs each published arm estimate aggregates (#341)." in text
    assert "durable artifact store\n" in text and "XX" not in text
    for given in (["--out", str(tmp_path / "o")], ["--artifacts", str(tmp_path)]):
        with pytest.raises(SystemExit):
            rl.main(given)
        assert "required" in capsys.readouterr().err


def test_the_reports_the_index_covers_are_the_published_five():
    assert [(n, s.origin, s.extra, len(s.directories)) for n, s in rl.REPORTS.items()] == [
        ("exploratory-e1-2026-12-04/analysis/report.json", "replay_reproduction", 0, 1),
        (
            "exploratory-e1-2026-12-04/analysis/report_e1_plus_e1b.json",
            "replay_reproduction",
            0,
            2,
        ),
        ("exploratory-e2-structural-2026-12-04/analysis/report.json", "replay_reproduction", 4, 1),
        ("exploratory-e5-non-uci-2026-12-19/analysis/campaign_report_best_case.json",
         "original", 0, 1),
        ("exploratory-e5-non-uci-2026-12-19/analysis/campaign_report_worst_case.json",
         "original", 0, 1),
    ]  # fmt: skip
    assert rl.LineageError.__mro__[1] is ValueError
