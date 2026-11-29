"""Replay of archived synthetic telemetry, tracked without a live service (#184)."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aiops_replay as ar  # noqa: E402
import incident_catalog as ic  # noqa: E402
import mlflow_link as ml  # noqa: E402


@pytest.fixture
def run(tmp_path):
    catalog = tmp_path / "catalog"
    ic.generate(2, ic.KINDS * 2, catalog)
    table = ml.LinkTable(tmp_path / "links.db")
    client = ml.MlflowRest("http://127.0.0.1:9", timeout=0.5)  # nothing listens: no live service
    result = ar.replay(catalog, tmp_path / "out", client, table)
    return tmp_path, catalog, table, result


def test_the_replay_completes_without_any_live_service_and_writes_both_files(run):
    tmp, _, _, result = run
    assert sorted(p.name for p in (tmp / "out").iterdir()) == ["evaluation.json", "replay.json"]
    assert json.loads((tmp / "out" / "replay.json").read_text()) == json.loads(
        json.dumps(result["replay"], sort_keys=True)
    )


def test_the_replay_record_never_contains_the_manifest_or_scenario_ids(run):
    tmp, _, _, _ = run
    text = (tmp / "out" / "replay.json").read_text()
    assert "scenario_id" not in text and "ground_truth" not in text and '"kind"' not in text


def test_the_timeline_grows_in_time_order_and_each_record_appears_once(run):
    _, _, _, result = run
    timeline = result["replay"]["timeline"]
    assert [t["at_ns"] for t in timeline] == sorted(t["at_ns"] for t in timeline)
    new = [i for t in timeline for i in t["new"]]
    assert len(new) == len(set(new)) and len(set(new)) >= len(result["replay"]["incidents"])
    known = [t["incidents_known"] for t in timeline]
    assert known[0] == 1 and known[-1] == len(result["replay"]["incidents"])
    assert all(a <= b + 1 for a, b in zip(known, known[1:], strict=False))


def test_the_evaluation_is_separate_and_matches_the_grouping_and_diagnosis_scores(run):
    _, _, _, result = run
    evaluation = result["evaluation"]
    assert evaluation["grouping"]["injected"] == 14 and evaluation["grouping"]["predicted"] == 12
    assert evaluation["diagnosis"]["diagnosed"] == 12 and evaluation["grouping"]["pure"]


def test_the_run_is_tracked_as_synthetic_and_untracked_when_mlflow_is_unreachable(run):
    tmp, catalog, table, result = run
    (row,) = table.rows()
    assert (
        row["kind"] == "synthetic" and row["status"] == "UNTRACKED" and row["mlflow_run_id"] is None
    )
    digests = row["artifact_digests"]
    assert (
        digests["replay"] == hashlib.sha256((tmp / "out" / "replay.json").read_bytes()).hexdigest()
    )
    assert (
        digests["evaluation"]
        == hashlib.sha256((tmp / "out" / "evaluation.json").read_bytes()).hexdigest()
    )
    assert (
        result["replay"]["telemetry_sha256"]
        == hashlib.sha256((catalog / "telemetry" / "events.jsonl").read_bytes()).hexdigest()
    )


def test_replaying_the_same_archive_gives_identical_files(tmp_path):
    catalog = tmp_path / "catalog"
    ic.generate(5, ic.KINDS, catalog)
    client = ml.MlflowRest("http://127.0.0.1:9", timeout=0.5)
    ar.replay(catalog, tmp_path / "a", client, ml.LinkTable(tmp_path / "a.db"))
    ar.replay(catalog, tmp_path / "b", client, ml.LinkTable(tmp_path / "b.db"))
    for name in ("replay.json", "evaluation.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_a_catalog_whose_manifest_does_not_match_its_telemetry_is_refused(tmp_path):
    catalog = tmp_path / "catalog"
    ic.generate(2, ic.KINDS, catalog)
    path = catalog / "telemetry" / "events.jsonl"
    path.write_text(path.read_text() + "\n")
    client = ml.MlflowRest("http://127.0.0.1:9", timeout=0.5)
    with pytest.raises(ValueError, match="digest differs"):
        ar.replay(catalog, tmp_path / "out", client, ml.LinkTable(tmp_path / "l.db"))


class Fake:
    def __init__(self):
        self.calls = []

    def experiment(self, name):
        self.calls.append(("experiment", name))
        return "7"

    def create_run(self, experiment_id, name, start_ms):
        self.calls.append(("create_run", experiment_id, name))
        return "run-1"

    def log_batch(self, run_id, tags, params, metrics, end_ms):
        self.calls.append(("log_batch", run_id, tags, params, metrics))

    def end_run(self, run_id, status, end_ms):
        self.calls.append(("end_run", run_id, status))


def test_a_reachable_tracking_server_gets_the_experiment_run_name_params_and_metrics(tmp_path):
    catalog = tmp_path / "catalog"
    ic.generate(2, ic.KINDS * 2, catalog)
    client = Fake()
    table = ml.LinkTable(tmp_path / "l.db")
    result = ar.replay(catalog, tmp_path / "nested" / "out", client, table)
    digest = result["replay"]["telemetry_sha256"]
    kinds = [c[0] for c in client.calls]
    assert kinds == ["experiment", "create_run", "log_batch", "end_run"]
    assert client.calls[0] == ("experiment", "aiops-replay")
    assert client.calls[1] == ("create_run", "7", f"replay-{digest[:8]}")
    _, run_id, tags, params, metrics = client.calls[2]
    assert run_id == "run-1" and tags["etl.kind"] == "synthetic"
    assert params["gap_s"] == "30.0" and params["telemetry_sha256"] == digest[:16]
    assert {"digest.replay", "digest.evaluation"} <= set(params)
    assert metrics == {"scenarios_total": 14.0, "incidents_recorded": 12.0, "diagnosed": 12.0}
    assert client.calls[3] == ("end_run", "run-1", "FINISHED")
    assert table.rows()[0]["status"] == "FINISHED" and table.rows()[0]["mlflow_run_id"] == "run-1"


def test_the_files_are_sorted_indented_json_with_a_final_newline_and_the_documented_keys(run):
    tmp, _, _, result = run
    replay_text = (tmp / "out" / "replay.json").read_text()
    evaluation_text = (tmp / "out" / "evaluation.json").read_text()
    for text in (replay_text, evaluation_text):
        assert text.endswith("}\n") and text.startswith('{\n "')
        assert text == json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"
    record = json.loads(replay_text)
    assert set(record) == {"config", "diagnoses", "incidents", "telemetry_sha256", "timeline"}
    assert record["config"] == {"gap_s": 30.0, "margin": 0.1, "min_score": 0.5}
    evaluation = json.loads(evaluation_text)
    assert set(evaluation) == {"diagnosis", "grouping", "telemetry_sha256"}
    assert evaluation["telemetry_sha256"] == record["telemetry_sha256"]


def test_the_gap_is_a_parameter_that_changes_the_grouping_and_is_recorded(tmp_path):
    catalog = tmp_path / "catalog"
    ic.generate(2, ic.KINDS * 2, catalog)
    client = ml.MlflowRest("http://127.0.0.1:9", timeout=0.5)
    narrow = ar.replay(catalog, tmp_path / "a", client, ml.LinkTable(tmp_path / "a.db"), gap_s=0.1)
    wide = ar.replay(
        catalog, tmp_path / "b", client, ml.LinkTable(tmp_path / "b.db"), gap_s=100000.0
    )
    assert (
        narrow["replay"]["config"]["gap_s"] == 0.1 and wide["replay"]["config"]["gap_s"] == 100000.0
    )
    assert len(wide["replay"]["incidents"]) < len(narrow["replay"]["incidents"])


def test_the_timeline_groups_with_the_same_gap_as_the_final_records(tmp_path):
    catalog = tmp_path / "catalog"
    ic.generate(2, ic.KINDS * 2, catalog)
    client = ml.MlflowRest("http://127.0.0.1:9", timeout=0.5)
    wide = ar.replay(
        catalog, tmp_path / "w", client, ml.LinkTable(tmp_path / "w.db"), gap_s=100000.0
    )
    assert wide["replay"]["timeline"][-1]["incidents_known"] == len(wide["replay"]["incidents"])
