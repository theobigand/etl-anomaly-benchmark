"""Derived MLflow copies: digests, no duplicates, parity with the report (#355)."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mlflow_import as mi  # noqa: E402


class Client:
    """An in-memory MLflow with the calls the importer makes; pages hold one run each."""

    def __init__(self):
        self.experiments, self.runs, self.ended = {}, [], []

    def experiment(self, name):
        return self.experiments.setdefault(name, str(len(self.experiments)))

    def create_run(self, experiment_id, name, started_ms):
        self.runs.append({"experiment": experiment_id, "name": name, "start": started_ms,
                          "info": {"run_id": len(self.runs)},
                          "data": {"tags": [], "params": [], "metrics": []}})  # fmt: skip
        return len(self.runs) - 1

    def log_batch(self, run_id, tags, params, metrics, at_ms):
        data = self.runs[run_id]["data"]
        for key, values in (("tags", tags), ("params", params), ("metrics", metrics)):
            kept = {e["key"]: e["value"] for e in data[key]} | dict(values)
            data[key] = [{"key": k, "value": v} for k, v in kept.items()]

    def end_run(self, run_id, status, ended_ms):
        self.ended.append((run_id, status, ended_ms))

    def _call(self, method, path, body):
        assert (method, path, body["max_results"]) == ("POST", "runs/search", 1000)
        mine = [r for r in self.runs if [r["experiment"]] == body["experiment_ids"]]
        at = int(body.get("page_token", 0))
        more = {"next_page_token": str(at + 1)} if at + 1 < len(mine) else {}
        return {"runs": mine[at : at + 1], **more}


def campaign(root, detectors=("knn", "iqr")):
    for i, detector in enumerate(detectors):
        directory = root / f"run{i}"
        directory.mkdir(parents=True)
        result = {
            "config": {"detector": detector, "study": "s", "seed": i, "groups": ["a", "b"]},
            "recall_at_k": 0.25 * (i + 1),
            "max_recall": None,
            "runtime": {"seconds": 2},
            "config_sha256": "c",
            "authorization_sha256": "a",
            "evidence_class": "exploratory",
            "status": "completed",
        }
        (directory / "result.json").write_text(json.dumps(result))
    return root


def test_a_sealed_run_is_copied_by_digest_once_and_left_as_it_was(tmp_path, monkeypatch):
    monkeypatch.setattr(mi.time, "time", lambda: 5.0)
    root = campaign(tmp_path / "c")
    before = (root / "run0" / "result.json").read_bytes()
    digest = hashlib.sha256(before).hexdigest()
    client = Client()
    assert mi.publish(client, "x", mi.sealed_runs(root), "scientific") == {
        "imported": 2,
        "already_present": 0,
    }
    run = client.runs[0]
    assert (run["name"], run["start"]) == ("run0", 5000)
    assert client.ended == [(0, "FINISHED", 5000), (1, "FINISHED", 5000)]
    flat = {k: {e["key"]: e["value"] for e in v} for k, v in run["data"].items()}
    assert flat == {
        "params": {"detector": "knn", "study": "s", "seed": "0", "group": "a,b"},
        "metrics": {"recall_at_k": 0.25, "seconds": 2.0},
        "tags": {
            "etl.source_sha256": digest,
            "etl.source_run": "c/run0/result.json",
            "etl.campaign": "c",
            "etl.config_sha256": "c",
            "etl.authorization_sha256": "a",
            "etl.evidence_class": "exploratory",
            "etl.status": "completed",
            "etl.import_key": digest,
            "etl.kind": "scientific",
            "etl.notice": mi.NOTICE,
        },
    }
    assert mi.publish(client, "x", mi.sealed_runs(root), "scientific") == {
        "imported": 0,
        "already_present": 2,
    }
    assert (root / "run0" / "result.json").read_bytes() == before


def test_tuning_records_and_model_versions_name_their_source(tmp_path):
    cell = {"best_params": {"n": 3}}
    for name in ("auc", "fit_seconds", "score_seconds", "peak_mb"):
        cell |= {f"{name}_default": 1, f"{name}_tuned": 2}
    path = tmp_path / "study.json"
    path.write_text(json.dumps({"cells": {"z": {"cluster": [cell]}}}))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    default, tuned = mi.tuning_records(path)
    assert default == {
        "key": f"{digest}:z:0:default",
        "name": "z-0-default",
        "params": {"detector": "z", "cluster_index": "0", "variant": "default"},
        "metrics": {"auc": 1.0, "fit_seconds": 1.0, "score_seconds": 1.0, "peak_mb": 1.0},
        "tags": {"etl.source_sha256": digest, "etl.source_file": "study.json"},
    }
    assert tuned["params"]["best.n"] == "3" and tuned["metrics"]["auc"] == 2.0
    history = [
        {"action": "promote", "champion": "v1", "evidence": {"reason": "first"}},
        {"action": "promote", "champion": "v2",
         "evidence": {"challenger": {"version": "v2", "conditions": {"normal": {"recall": 1}}}}},
        {"action": "rollback", "champion": "v1"},
    ]  # fmt: skip
    (tmp_path / "registry.json").write_text(json.dumps({"history": history}))
    records = list(mi.model_versions(tmp_path))
    assert [r["key"] for r in records] == ["v1:0:promote", "v2:1:promote", "v1:2:rollback"]
    assert records[1] == {
        "key": "v2:1:promote",
        "name": "1-promote-v2",
        "params": {"action": "promote", "model_version": "v2"},
        "metrics": {"normal.recall": 1.0},
        "tags": {"etl.source_sha256": "v2"},
    }


def test_comparison_reads_the_tracked_runs_and_must_match_the_report(tmp_path, monkeypatch, capsys):
    client = Client()
    monkeypatch.setattr(mi.mlflow_link, "MlflowRest", lambda url: client)
    root = campaign(tmp_path / "c", ("knn", "iqr", "knn"))
    assert mi.main(["sealed", str(root)]) == 0
    assert json.loads(capsys.readouterr().out) == {"already_present": 0, "imported": 3}
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"completed_runs": 3}))
    out = tmp_path / "compare.json"
    assert mi.main(["compare", "s", str(report), "--out", str(out)]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed == json.loads(out.read_text())
    assert printed["recall_at_k"] == {
        "iqr": {"runs": 1, "mean": 0.5},
        "knn": {"runs": 2, "mean": 0.5},
    }
    assert (printed["study"], printed["runs"], printed["report_completed_runs"]) == ("s", 3, 3)
    assert "not the registered estimand" in printed["note"]
    report.write_text(json.dumps({"completed_runs": 4}))
    with pytest.raises(ValueError, match="^3 tracked runs, the report aggregates 4$"):
        mi.compare(client, "s", report)
    (tmp_path / "study.json").write_text(json.dumps({"cells": {}}))
    assert mi.main(["tuning", str(tmp_path / "study.json")]) == 0
    (tmp_path / "registry.json").write_text(json.dumps({"history": []}))
    assert mi.main(["--url", "u", "models", str(tmp_path)]) == 0
    assert set(client.experiments) == {mi.SCIENTIFIC, mi.TUNING, mi.OPERATIONAL}


def test_a_missing_campaign_is_an_error_not_an_empty_import(tmp_path):
    with pytest.raises(ValueError, match="^no sealed run below "):
        list(mi.sealed_runs(tmp_path / "absent"))


def test_every_parameter_and_measure_of_a_run_is_kept(tmp_path):
    config = {name: f"v-{name}" for name in mi.PARAMS}
    directory = tmp_path / "c" / "r"
    directory.mkdir(parents=True)
    result = {
        "config": {**config, "unlisted": "x"},
        "recall_at_k": 0,
        "max_recall": 0.5,
        "runtime": {"seconds": 2, "peak_rss_mb": 3},
        "evidence_class": "pilot",
    }
    (directory / "result.json").write_text(json.dumps(result))
    (record,) = mi.sealed_runs(tmp_path / "c")
    assert record["params"] == {**config, "group": ""}
    assert list(record["params"])[:-1] == [
        "protocol", "detector", "variant", "preprocessing", "operator", "severity", "budget",
        "category", "faults", "seed", "mode", "study", "purpose",
    ]  # fmt: skip
    assert record["metrics"] == {
        "recall_at_k": 0.0,
        "max_recall": 0.5,
        "seconds": 2.0,
        "peak_rss_mb": 3.0,
    }
    assert record["tags"] == {
        "etl.source_sha256": record["key"],
        "etl.config_sha256": "",
        "etl.authorization_sha256": "",
        "etl.source_run": "c/r/result.json",
        "etl.campaign": "c",
        "etl.evidence_class": "pilot",
        "etl.status": "",
    }
    (directory / "result.json").write_text(
        json.dumps({"config": {}, "evidence_class": "sensitivity"})
    )
    (record,) = mi.sealed_runs(tmp_path / "c")
    assert record["params"] == {"group": ""} and record["metrics"] == {}


def test_the_command_names_its_server_and_requires_its_inputs(monkeypatch, capsys, tmp_path):
    urls = []

    def connect(url):
        urls.append(url)
        return Client()

    monkeypatch.setattr(mi.mlflow_link, "MlflowRest", connect)
    (tmp_path / "registry.json").write_text(json.dumps({"history": []}))
    assert mi.main(["models", str(tmp_path)]) == 0
    assert capsys.readouterr().out == '{\n "already_present": 0,\n "imported": 0\n}\n'
    assert mi.main(["--url", "http://other", "models", str(tmp_path)]) == 0
    assert urls == ["http://127.0.0.1:55000", "http://other"]
    client = Client()
    monkeypatch.setattr(mi.mlflow_link, "MlflowRest", lambda url: client)
    root = campaign(tmp_path / "c")
    assert mi.main(["sealed", str(root)]) == 0
    assert mi.SCIENTIFIC == "scientific/sealed-runs" and mi.TUNING == "scientific/tuning-records"
    assert mi.OPERATIONAL == "operational/incident-model"
    tags = {t["key"]: t["value"] for t in client.runs[0]["data"]["tags"]}
    assert (tags["etl.kind"], tags["etl.notice"]) == (
        "scientific",
        "derived copy for exploration; the sealed record is authoritative",
    )
    cell = {"best_params": {}}
    for name in ("auc", "fit_seconds", "score_seconds", "peak_mb"):
        cell |= {f"{name}_default": 1, f"{name}_tuned": 1}
    study = tmp_path / "study.json"
    study.write_text(json.dumps({"cells": {"z": {"cluster": [cell]}}}))
    assert mi.main(["tuning", str(study)]) == 0
    assert client.runs[-1]["data"]["tags"][-2] == {"key": "etl.kind", "value": "scientific"}
    (tmp_path / "registry.json").write_text(
        json.dumps({"history": [{"action": "promote", "champion": "v"}]})
    )
    assert mi.main(["models", str(tmp_path)]) == 0
    assert {"key": "etl.kind", "value": "synthetic"} in client.runs[-1]["data"]["tags"]
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"completed_runs": 2}))
    capsys.readouterr()
    assert mi.main(["compare", "s", str(report)]) == 0
    printed = capsys.readouterr().out
    assert printed == json.dumps(json.loads(printed), indent=1, sort_keys=True) + "\n"
    for missing in ([], ["sealed"], ["compare", "s"]):
        with pytest.raises(SystemExit):
            mi.main(missing)
    monkeypatch.setenv("COLUMNS", "200")
    capsys.readouterr()
    with pytest.raises(SystemExit):
        mi.main(["--help"])
    text = capsys.readouterr().out
    assert "Derived MLflow copy of sealed runs" in text and "XX" not in text


def test_a_confirmatory_or_unclassified_record_is_refused(tmp_path):
    for i, evidence_class in enumerate(("confirmatory", None)):
        directory = tmp_path / str(i) / "r"
        directory.mkdir(parents=True)
        result = {"config": {}} | ({"evidence_class": evidence_class} if evidence_class else {})
        (directory / "result.json").write_text(json.dumps(result))
        with pytest.raises(ValueError, match="^r: evidence class is not importable$"):
            list(mi.sealed_runs(tmp_path / str(i)))


def test_only_completed_campaigns_are_copied_and_their_files_match_the_manifest(
    tmp_path, monkeypatch, capsys
):
    for name in ("b_study", "a_study", "aborted_x", "replay-src-x"):
        campaign(tmp_path / name, ("knn",))
    (tmp_path / "empty").mkdir()
    (tmp_path / "file").write_text("")
    assert [d.name for d in mi.campaigns(tmp_path)] == ["a_study", "b_study"]
    digest = hashlib.sha256((tmp_path / "a_study/run0/result.json").read_bytes()).hexdigest()
    manifest = tmp_path / "MANIFEST.sha256"
    manifest.write_text(f"{digest}  ./a_study/run0/result.json\n")
    assert mi.verify(tmp_path) == {"manifest": 1, "copy": 1, "unverified": 0}
    other = tmp_path / "MANIFEST-b.sha256"
    second = hashlib.sha256((tmp_path / "b_study/run0/result.json").read_bytes()).hexdigest()
    other.write_text(f"{second}  b_study/run0/result.json\n")
    assert mi.verify(tmp_path) == {"manifest": 2, "copy": 0, "unverified": 0}
    other.write_text(f"{'0' * 64}  a_study/run0/result.json\n")
    with pytest.raises(ValueError, match="differs from a manifest"):
        mi.verify(tmp_path)
    other.unlink()
    client = Client()
    monkeypatch.setattr(mi.mlflow_link, "MlflowRest", lambda url: client)
    assert mi.main(["stores", str(tmp_path)]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["manifest"] == {"manifest": 1, "copy": 1, "unverified": 0}
    assert printed["b_study"] == {"imported": 0, "already_present": 0}
    assert printed["a_study"] == {"imported": 1, "already_present": 0}
    assert set(printed) == {"manifest", "a_study", "b_study", "reconciliation"}
    assert set(client.experiments) == {mi.SCIENTIFIC}
    manifest.write_text(f"{'0' * 64}  ./a_study/run0/result.json\n")
    with pytest.raises(ValueError, match="^a_study/run0/result.json differs from a manifest$"):
        mi.main(["stores", str(tmp_path)])


def test_copies_count_once_and_unverifiable_runs_are_marked_and_left_out(tmp_path, monkeypatch):
    campaign(tmp_path / "a_merged", ("knn",))  # the same bytes as b_listed, under another path
    campaign(tmp_path / "b_listed", ("knn",))
    campaign(tmp_path / "c_unlisted", ("iqr",))
    digest = hashlib.sha256((tmp_path / "b_listed/run0/result.json").read_bytes()).hexdigest()
    (tmp_path / "MANIFEST.sha256").write_text(f"{digest}  ./b_listed/run0/result.json\n")
    client = Client()
    monkeypatch.setattr(mi.mlflow_link, "MlflowRest", lambda url: client)
    before = sorted(p.read_bytes() for p in tmp_path.rglob("*") if p.is_file())
    assert mi.main(["stores", str(tmp_path)]) == 0
    tags = [{t["key"]: t["value"] for t in r["data"]["tags"]} for r in client.runs]
    assert [(t["etl.campaign"], t["etl.verification"]) for t in tags] == [
        ("b_listed", "manifest"),
        ("c_unlisted", "unverified"),
    ]
    assert tags[0]["etl.manifest_path"] == "b_listed/run0/result.json"
    assert tags[0]["etl.unlisted_copies"] == "a_merged/run0/result.json"
    assert "etl.manifest_path" not in tags[1] and "etl.unlisted_copies" not in tags[1]
    assert mi.reconcile(client, tmp_path) == {
        "result_files": 3,
        "distinct_contents": 2,
        "copies_of_listed_files": 1,
        "tracked_runs": 2,
        "tracked_verified": 1,
        "tracked_unverified": 1,
        "marked_now": 0,
    }
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"completed_runs": 1}))
    compared = mi.compare(client, "s", report)
    assert (compared["runs"], compared["excluded_unverified"]) == (1, 1)
    report.unlink()
    assert sorted(p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()) == before


def test_an_operational_evaluation_is_tracked_apart_per_method_pool_and_budget(
    tmp_path, monkeypatch, capsys
):
    found = {"recall": 1, "false_per_1000_healthy_runs": 2, "alert_precision": 0.5, "x": 9}
    budgets = {"primary": {"test": found, "against_best_simple": {}}}
    path = tmp_path / "diagnosis.json"
    path.write_text(json.dumps({"detection": {"methods": {"cusum": budgets}}}))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert list(mi.evaluation_records(tmp_path)) == [
        {
            "key": f"{digest}:cusum:primary:test",
            "name": "cusum-primary-test",
            "params": {"method": "cusum", "budget": "primary", "pool": "test"},
            "metrics": {"recall": 1.0, "false_per_1000_healthy_runs": 2.0, "alert_precision": 0.5},
            "tags": {"etl.source_sha256": digest},
        }
    ]
    client = Client()
    monkeypatch.setattr(mi.mlflow_link, "MlflowRest", lambda url: client)
    assert mi.main(["evaluation", str(tmp_path)]) == 0
    assert mi.EVALUATION == "operational/incident-evaluation"
    assert set(client.experiments) == {mi.EVALUATION}
    assert {"key": "etl.kind", "value": "synthetic"} in client.runs[0]["data"]["tags"]
