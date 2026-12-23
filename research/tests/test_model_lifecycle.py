"""The run-incident model: gate, registry, monitoring, adaptation, lifecycle (#355, #359)."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import model_lifecycle as ml  # noqa: E402
import numpy as np  # noqa: E402

GOLDEN = Path(__file__).parent / "golden" / "incident" / "lifecycle.json"


@pytest.fixture(scope="module")
def corpora(tmp_path_factory):
    root = tmp_path_factory.mktemp("corpora")
    cache = {}
    real = ml.corpus

    def cached(_root, seed):
        if seed not in cache:
            cache[seed] = real(root, seed)
        return cache[seed]

    return cached


def row(episode="e", split="train", **values):
    groups = {}
    for group, name in ml.FEATURES:
        groups.setdefault(group, {"present": 1.0})[name] = float(values.get(name, 0.0))
    return {"episode_id": episode, "split": split, "payload_digest": episode, **groups}


def labelled(incident_retries=5, n=40):
    rows, labels = [], {}
    for i in range(2 * n):
        hit = i % 2 == 0
        name = f"e{i:03d}"
        rows.append(row(name, retries=incident_retries + i % 3 if hit else i % 2))
        labels[name] = {"is_incident": hit, "fault_kind": "retry_storm" if hit else "normal"}
    return rows, labels


def test_a_model_is_its_content_and_scores_without_a_pickle(tmp_path):
    rows, labels = labelled()
    model = ml.train("logistic", rows, rows, labels)
    assert model["version"] == ml.version_of(model) and len(model["version"]) == 16
    assert ml.version_of({**model, "threshold": 0.9}) != model["version"]
    assert json.loads(json.dumps(model)) == model
    assert ml.matrix([row(retries=3, span_error=1)]).tolist() == [
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0, 0, 1, 0, 0, 0]
    ]
    found = ml.evaluate(model, rows, labels)
    assert found == {
        "version": model["version"],
        "incidents": 40,
        "normal": 40,
        "recall": 1.0,
        "false_alert_rate": 0.0,
        "ms_per_run": found["ms_per_run"],
    }
    assert 0 < found["ms_per_run"] < ml.MAX_MS_PER_RUN
    assert ml.evaluate(model, [], labels)["recall"] == 0.0
    rules = ml.train("rules", rows, rows, labels)
    assert rules["kind"] == "rules" and "coef" not in rules
    assert ml.score(rules, [row(retries=5), row()]).tolist() == [3.0, 0.0]
    with pytest.raises(ValueError, match="^unknown model kind: forest$"):
        ml.train("forest", rows, rows, labels)
    incidents = [r for r in rows if labels[r["episode_id"]]["is_incident"]]
    with pytest.raises(ValueError, match="^no normal run to set the threshold on$"):
        ml.train("rules", rows, incidents, labels)


def evaluation(version, recall=0.9, far=0.05, incidents=40, ms=1.0):
    return {
        "version": version,
        "recall": recall,
        "false_alert_rate": far,
        "incidents": incidents,
        "ms_per_run": ms,
    }


@pytest.mark.parametrize(
    "change,failed",
    [
        ({}, []),
        ({"recall": 0.9, "far": 0.04}, []),
        ({"recall": 0.9}, ["better"]),
        ({"incidents": 29}, ["enough_incidents"]),
        ({"incidents": 30}, []),
        ({"far": 0.1}, []),
        ({"far": 0.11}, ["false_alerts_within_budget"]),
        ({"ms": 5.0}, []),
        ({"ms": 5.1}, ["latency_within_limit"]),
        ({"recall": 0.8, "far": 0.0}, ["not_worse"]),
    ],
)
def test_every_promotion_criterion_is_required(change, failed):
    values = {"recall": 0.95, **change}
    challenger = evaluation("b", **values)
    decision = ml.gate(evaluation("a"), challenger)
    assert [k for k, v in decision["checks"].items() if not v] == failed
    assert decision["passed"] is (not failed)
    assert decision["challenger"] == challenger and decision["champion"] == evaluation("a")


def test_the_registry_promotes_only_through_the_gate_and_fails_safe(tmp_path, monkeypatch):
    monkeypatch.setattr(ml.time, "time", lambda: 7.0)
    rows, labels = labelled()
    first = ml.train("rules", rows, rows, labels)
    second = ml.train("logistic", rows, rows, labels)
    registry = ml.Registry(tmp_path / "a" / "registry")
    assert registry.state() == {"champion": None, "previous": None, "history": []}
    assert registry.serving(first) == (first, "fallback")
    with pytest.raises(ValueError, match="^the version does not match the model content$"):
        registry.add({**first, "threshold": 9.0})
    assert registry.add(first) == first["version"]
    registry.add(second)
    registry.promote(first["version"], {"reason": "first"})
    with pytest.raises(ValueError, match="^there is no previous champion to return to$"):
        registry.rollback("none")
    good = ml.gate(
        evaluation(first["version"], recall=0.5), evaluation(second["version"], recall=1.0)
    )
    for refused in (
        {"reason": "no gate"},
        {**good, "passed": False},
        {**good, "champion": evaluation("other")},
        {**good, "challenger": evaluation("other")},
    ):
        with pytest.raises(ValueError, match="^promotion needs a passed gate against"):
            registry.promote(second["version"], refused)
    registry.promote(second["version"], good)
    assert registry.serving(first) == (second, "champion")
    champion_file = registry.root / "versions" / f"{second['version']}.json"
    champion_file.write_text(json.dumps({**second, "threshold": 0.5}))
    with pytest.raises(ValueError, match=f"^model {second['version']} was altered$"):
        registry.load(second["version"])
    assert registry.serving(second) == (first, "previous")
    champion_file.unlink()
    assert registry.serving(second) == (first, "previous")
    (registry.root / "versions" / f"{first['version']}.json").write_text("{}")
    assert registry.serving(second) == (second, "fallback")
    registry.add(first)
    registry.add(second)
    assert registry.rollback("bad") == first["version"]
    state = registry.state()
    assert (state["champion"], state["previous"]) == (first["version"], second["version"])
    assert [(h["action"], h["champion"], h["at"]) for h in state["history"]] == [
        ("promote", first["version"], 7.0),
        ("promote", second["version"], 7.0),
        ("rollback", first["version"], 7.0),
    ]
    assert state["history"][-1]["reason"] == "bad"
    assert state["history"][1]["evidence"] == good
    assert registry.index.read_text().endswith("\n") and not list(registry.root.rglob("*.tmp"))
    assert ml.Registry(registry.root).state() == state


def test_the_stability_index_is_zero_for_the_same_shape_and_grows_with_a_shift():
    reference = np.arange(100.0)
    assert ml.psi(reference, reference) == 0.0
    assert ml.psi(reference, reference + 10) == pytest.approx(0.759399, abs=1e-6)
    assert ml.psi(reference, reference + 1000) == pytest.approx(8.283089, abs=1e-6)
    assert ml.psi(np.zeros(10), np.zeros(10)) == 0.0
    assert ml.psi(np.zeros(10), np.ones(10)) > 10


def test_monitoring_names_each_drift_and_adaptation_needs_a_trigger_and_a_gate(tmp_path):
    rows, labels = labelled()
    model = ml.train("rules", rows, rows, labels)
    same = ml.monitor(model, rows, rows, labels, ml.evaluate(model, rows, labels))
    assert same["retrain_reasons"] == [] and same["prediction_psi"] == 0.0
    assert same["model"] == model["version"] and same["runs"] == 80 and same["alert_rate"] == 0.5
    assert same["quality"]["recall"] == 1.0 and same["ms_per_run"] == same["quality"]["ms_per_run"]
    blind = ml.monitor(model, rows, [row(f"n{i}", retries=50) for i in range(10)])
    assert blind["quality"] is None and blind["alert_rate"] == 1.0 and "ms_per_run" not in blind
    assert blind["retrain_reasons"] == ["input drift: metrics.retries", "prediction drift"]
    quiet = [row(r["episode_id"], retries=0) for r in rows]
    fell = ml.monitor(model, rows, quiet, labels, {"recall": 1.0})
    assert "quality: recall fell" in fell["retrain_reasons"]
    loud = [row(r["episode_id"], retries=50) for r in rows]
    noisy = ml.monitor(model, rows, loud, labels, {"recall": 1.0})
    assert noisy["retrain_reasons"][-1] == "quality: false alerts above twice the budget"
    assert "quality: recall fell" not in noisy["retrain_reasons"]

    registry = ml.Registry(tmp_path)
    registry.add(model)
    registry.promote(model["version"], {})
    assert ml.adapt(registry, rows, labels, same) == {"action": "none", "reason": "no trigger"}
    kept = ml.adapt(registry, rows, labels, noisy)
    assert (kept["action"], kept["reason"], kept["gate"]["passed"]) == (
        "kept",
        "gate failed",
        False,
    )
    assert registry.state()["champion"] == model["version"]
    # outcomes that the champion no longer matches: incidents now show as memory use, not retries
    changed = [row(r["episode_id"], cpu_pct=90 + i % 3 if i % 2 == 0 else 40)
               for i, r in enumerate(rows * 3)]  # fmt: skip
    promoted = ml.adapt(registry, changed, labels, fell)
    assert promoted["action"] == "promoted" and registry.state()["champion"] == promoted["version"]
    assert registry.state()["previous"] == model["version"]
    check = ml.verify_deployment(registry, changed, labels)
    assert check["rolled_back"] is False and check["current"]["recall"] == 1.0
    back = ml.verify_deployment(registry, rows, labels)
    assert back["rolled_back"] is True and back["previous"]["recall"] == 1.0
    assert registry.state()["champion"] == model["version"]
    assert registry.state()["history"][-1]["reason"] == (
        "the previous champion does better on fresh runs"
    )


def test_seeded_drift_changes_only_its_own_signals():
    rows = [row(duration_s=2, span_duration_s=3, span_error=1, error_events=2)]
    slow = ml.drifted(rows, "slower_platform")[0]
    assert (slow["metrics"]["duration_s"], slow["traces"]["span_duration_s"]) == (6, 9)
    assert slow["traces"]["span_error"] == 1
    silent = ml.drifted(rows, "silent_failures")[0]
    assert (silent["traces"]["span_error"], silent["logs_structured"]["error_events"]) == (0, 0)
    assert silent["metrics"]["duration_s"] == 2
    assert rows[0]["metrics"]["duration_s"] == 2 and rows[0]["traces"]["span_error"] == 1
    with pytest.raises(ValueError, match="^unknown drift: other$"):
        ml.drifted(rows, "other")


def normalised(report):
    """The report without what differs between machines: digests and timings."""
    names = {report["rules"]: "rules", report["logistic"]: "logistic"}

    def walk(value):
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items() if k != "ms_per_run"}
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, float):
            return round(value, 4)
        if isinstance(value, str) and len(value) == 16 and set(value) <= set("0123456789abcdef"):
            return names.get(value, "retrained")
        return value

    return walk(report)


def test_the_lifecycle_on_generated_corpora(tmp_path, monkeypatch, corpora, capsys):
    monkeypatch.setattr(ml, "corpus", corpora)
    log = tmp_path / "shared.log"
    log.write_text("kept\n")
    assert ml.main(["--out", str(tmp_path), "--log", str(log)]) == 0
    first, *lines = log.read_text().splitlines()
    assert first == "kept"
    seen = {x["window"]: x for x in map(json.loads, lines)}
    assert seen["no_change"] == {
        "event": "model.monitored",
        "level": "info",
        "window": "no_change",
        "model_version": seen["no_change"]["model_version"],
        "prediction_psi": 0.025,
        "recall": 0.997,
        "false_alert_rate": 0.062,
        "triggers": "none",
        "action": "none",
    }
    assert seen["slower_platform"]["level"] == "warning"
    assert seen["slower_platform"]["triggers"].startswith("input drift: metrics.duration_s; ")
    report = json.loads((tmp_path / "lifecycle.json").read_text())
    assert json.loads(capsys.readouterr().out) == {
        "serving": report["serving"],
        "test": report["test"],
    }
    found = normalised(report)
    if os.environ.get("REGENERATE_GOLDEN"):
        GOLDEN.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n")
    assert found == json.loads(GOLDEN.read_text())
    # the rules stay deployed: the challenger only ties on validation
    assert found["serving"] == "rules" and found["first_gate"]["passed"] is False
    actions = {k: v["adaptation"]["action"] for k, v in found["windows"].items()}
    assert actions == {
        "no_change": "none",
        "silent_failures": "promoted",
        "slower_platform": "promoted",
    }
    # a second run over the same directory adds no version and keeps the champion
    ml.lifecycle(tmp_path)
    assert len(ml.Registry(tmp_path / "registry").state()["history"]) == 1
