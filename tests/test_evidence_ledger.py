import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import evidence_ledger as el  # noqa: E402


def run(root, directory, name, *, recall, rule_set=None, study="s"):
    path = root / directory / name
    path.mkdir(parents=True)
    config = {"study": study, "protocol": "P-TAB", "detector": "knn", "groups": ["g"]}
    if rule_set:
        config |= {"detector": "rule_baseline", "rule_set": rule_set}
    (path / "result.json").write_text(
        json.dumps({"config": config, "config_sha256": name, "recall_at_k": recall})
    )
    (path / "ground_truth.json").write_text(json.dumps({"truth": ["a", "b"], "alerts": ["a"]}))
    (path / "scores.csv").write_text("unit,score\na,3\nb,2\nc,1\n")


def test_runs_are_listed_checked_and_replays_and_aborts_are_kept_apart(tmp_path):
    run(tmp_path, "study", "d1", recall=0.5)
    run(tmp_path, "study", "d2", recall=1.0, rule_set="ge_generic")
    run(tmp_path, "pilot_rule_v1_2026-12-04", "d1", recall=0.5)
    run(tmp_path, "pilot_rule_v1_2026-12-04", "d7", recall=0.5)
    (tmp_path / el.MERGED_VIEW).mkdir()
    (tmp_path / el.MERGED_VIEW / "d7").symlink_to(tmp_path / "pilot_rule_v1_2026-12-04" / "d7")
    run(tmp_path, "aborted_study", "d9", recall=0.5)
    (tmp_path / "study" / "d3").mkdir()
    (tmp_path / "study" / "d3" / "result.json").write_text("{}")
    log = [
        {"digest": "d1", "status": "completed"},
        {"digest": "d4", "status": "failed", "stderr": "InapplicableFailure: x"},
        {"digest": "d5", "status": "timeout"},
    ]
    (tmp_path / "study" / "attempts.jsonl").write_text("\n".join(map(json.dumps, log)) + "\n")
    (tmp_path / "measure").mkdir()
    table, summary = el.build(tmp_path, workers=1)
    assert sorted(table["method"]) == ["knn", "knn", "knn", "rules:ge_generic"]
    assert set(table["auroc"]) == {1.0}
    assert summary["stored_results"] == 4 and summary["stored_results_used"] == 3
    assert summary["unreadable"] == 1 and summary["recall_mismatches"] == 1
    study = next(s for s in summary["studies"] if s["directory"] == "study")
    assert study["attempts"] == 3
    assert study["last"] == {"completed": 1, "not_applicable": 1, "timeout": 1}
    assert summary["directories_without_run_results"] == ["measure", el.MERGED_VIEW]


def test_origin_comes_from_the_coverage_matrix_or_is_stated_as_assumed():
    coverage = {"g": {"cluster": "c", "curator": "zenodo", "domain": "d"}}
    assert el.origin("g", coverage)["cluster_basis"] == "coverage matrix"
    assert el.origin("openml_1", coverage) == {
        "cluster": "openml_1",
        "curator": "openml",
        "domain": "",
        "cluster_basis": "own table",
    }
    assert el.origin("zzz", coverage)["cluster"] == ""
