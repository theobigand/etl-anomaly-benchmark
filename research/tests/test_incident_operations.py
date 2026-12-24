"""Simulator, detection, correlation, diagnosis, prediction and model gates (#356, #359-#361)."""

import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import incident_detect as idt  # noqa: E402
import incident_diagnosis as diag  # noqa: E402
import incident_rca as rca  # noqa: E402
import incident_world as iw  # noqa: E402
import model_lifecycle as ml  # noqa: E402

GOLDEN = Path(__file__).parent / "golden" / "operations"
TIMINGS = ("ms_per_run", "at", "environment")  # what differs between runs and machines


def plain(value):
    """Rounded and without timings, so a golden file is stable."""
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items() if k not in TIMINGS}
    if isinstance(value, (list, tuple, set)):
        return [plain(v) for v in (sorted(value) if isinstance(value, set) else value)]
    if isinstance(value, (float, np.floating)):
        return None if np.isnan(value) else round(float(value), 6)
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    return value


def golden(name, value):
    path = GOLDEN / f"{name}.json"
    found = plain(value)
    if os.environ.get("WRITE_GOLDEN"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n")
    assert by_model(found) == by_model(json.loads(path.read_text()))


def by_model(value):
    """Model versions digest raw floats, whose last bits differ between machines: number them by
    first appearance, which still tells which model is which."""
    names = {}
    text = json.dumps(value, sort_keys=True)
    return re.sub(
        r'"[0-9a-f]{16}"', lambda m: names.setdefault(m[0], f'"model {len(names)}"'), text
    )


@pytest.fixture(scope="module")
def pools():
    return {
        "train": iw.generate("development", 1, 44),
        "validation": iw.generate("development", 2, 44),
        "test": iw.generate("development", 3, 44),
        "transfer": iw.generate("transfer", 4, 20),
    }


def test_a_period_is_reproducible_and_its_truth_comes_from_the_twin(pools):
    again = iw.generate("development", 1, 44)
    for a, b in zip(pools["train"], again, strict=True):
        assert a.pid == b.pid and a.family == b.family and a.incidents == b.incidents
        assert np.array_equal(a.observed, b.observed, equal_nan=True)
    assert sum(p.family == "healthy" for p in pools["train"]) == 13
    assert all(not p.incidents for p in pools["train"] if p.family == "healthy")
    assert not any(p.family in p.pid for p in pools["train"])
    every = [p for v in pools.values() for p in v]
    golden(
        "world",
        {
            p.pid: {
                "family": p.family,
                "incidents": p.incidents,
                "seen": np.nansum(p.observed, axis=0),
                "missing": int(np.isnan(p.observed).sum()),
            }
            for p in every
        },
    )


def test_backpressure_shows_upstream_of_its_cause():
    noise = iw._noise(np.random.default_rng(1), "normal", False)
    fault = iw.Fault("lock", "warehouse", 50, 40, 1.0)
    lock = iw._truth(iw.simulate([fault], noise), iw.simulate([], noise), [fault], True)
    assert lock["roots"] == ["warehouse"]
    assert ("processor", "broker") in lock["edges"] and ("warehouse", "processor") in lock["edges"]


def test_signals_are_late_or_missing_but_never_invented():
    healthy = iw.period("x", "healthy", 5)
    assert healthy.incidents == [] and np.isnan(healthy.observed).any()
    late = [i for i, s in enumerate(iw.SIGNALS) if s[2] == "quality"]
    assert np.isnan(healthy.observed[:2, late]).all()
    blind = iw.period("y", "blind_spot", 6)
    (incident,) = blind.incidents
    assert not incident["identifiable"]
    lost = [i for i, s in enumerate(iw.SIGNALS) if s[0] in ("processor", "warehouse")]
    assert np.isnan(blind.observed[incident["start"] + 2 :, lost]).all()


@pytest.mark.parametrize("condition", iw.CONDITIONS)
def test_each_condition_changes_the_load_only_where_it_says(condition):
    found = iw.period("x", "healthy", 7, condition).observed
    base = iw.period("x", "healthy", 7).observed
    rate = iw.INDEX["source.rate"]
    changed = np.nan_to_num(found[:, rate] - base[:, rate])
    golden(f"condition_{condition}", {"first": changed[:60].sum(), "rest": changed[60:].sum()})


def test_reserved_families_and_pools_cannot_be_generated():
    for pool in ("reserved", "other"):
        with pytest.raises(PermissionError, match="needs an authorization record"):
            iw.generate(pool, 1, 4)
    for family in iw.RESERVED:
        with pytest.raises(PermissionError, match="is reserved for an authorized campaign"):
            iw.period("x", family, 1)
    with pytest.raises(ValueError, match="^unknown family: nothing$"):
        iw.period("x", "nothing", 1)
    noise = iw._noise(np.random.default_rng(1), "normal", False)
    with pytest.raises(ValueError, match="^unknown fault: melt on host$"):
        iw.simulate([iw.Fault("melt", "host", 0, 5, 1.0)], noise)


def test_alerts_join_small_gaps_and_outcomes_count_the_right_denominators():
    flags = np.zeros(20, bool)
    flags[[1, 2, 5, 9, 15]] = True
    assert idt.alerts(flags) == [(1, 5), (9, 9), (15, 15)]
    period = iw.Period(
        "p",
        "f",
        np.zeros((20, len(iw.SIGNALS))),
        [{"start": 4, "end": 8}, {"start": 17, "end": 19}],
    )
    assert idt.outcome(period, flags) == {
        "family": "f",
        "runs": 20,
        "healthy": 12,
        "flagged_healthy": 4,
        "alerts": 3,
        "false": 2,
        "incidents": [{"hit": True, "delay": 0}, {"hit": False, "delay": None}],
    }
    other = idt.outcome(period, np.zeros(20, bool))
    summary = idt.summary([idt.outcome(period, flags), other])
    assert summary["false_per_1000_healthy_runs"] == pytest.approx(1000 * 2 / 24)
    assert summary["false_per_healthy_hour"] == pytest.approx(1000 * 2 / 24 * 60 / 1000)
    assert summary["recall"] == 0.25 and summary["missed_by_family"] == {"f": 3}
    golden("summary", summary)


def test_an_alert_that_never_clears_cannot_be_calibrated_in(pools):
    periods = pools["validation"]
    # every run scores alike except the first of each period: low thresholds flag all of them
    scores = [np.r_[0.0, np.ones(len(p.observed) - 1)] for p in periods]
    threshold = idt.calibrate(scores, periods, budget=1000.0)
    assert not any((s > threshold).any() for s in scores)


def test_every_detector_stays_near_its_budget_and_is_scored_alike(pools):
    report, models = idt.study(
        pools["train"],
        pools["validation"],
        {"test": pools["test"], "transfer": pools["transfer"]},
    )
    golden("detection", report)
    golden("models", {k: {"threshold": m["threshold"]} for k, m in models.items()})
    with pytest.raises(ValueError, match="^unknown model kind: forest$"):
        idt.fit("forest", pools["train"], pools["validation"])


def test_correlation_and_grouping(pools):
    items = [("source", 0, 5), ("broker", 6, 9), ("marts", 7, 9), ("host", 40, 41)]
    assert idt.group(items, "none") == [[0], [1], [2], [3]]
    assert idt.group(items, "time") == [[0, 1, 2], [3]]
    assert idt.group(items, "topology") == [[0, 1], [2], [3]]
    ref = idt.reference(pools["train"])
    golden("correlation", idt.correlation(pools["test"], ref))


def test_decisions_abstain_when_nothing_or_two_things_score():
    assert rca.decide({}) == {"order": [], "named": False, "scores": {}}
    assert rca.decide({"a": 0.0})["order"] == []
    assert rca.decide({"a": 0.5})["named"]
    assert not rca.decide({"a": 0.5, "b": 0.45})["named"]
    assert rca.decide({"b": 0.5, "a": 0.6}) == {
        "order": ["a", "b"],
        "named": True,
        "scores": {"a": 0.6, "b": 0.5},
    }


def test_diagnosis_tasks_are_scored_apart(pools):
    model = ml.train("rules", pools["train"], pools["validation"])
    ref = idt.reference(pools["train"])
    golden("diagnosis", rca.diagnosis(pools["train"], pools["test"], model, ref))
    golden(
        "prediction",
        rca.prediction(
            pools["train"], pools["validation"], pools["test"], ref, horizons=(15,), resamples=20
        ),
    )
    lines = diag.console_lines(pools["test"], model, ref, "advisory")
    assert {r["model_version"] for r in lines} == {model["version"]}
    golden("console", lines)
    text = json.dumps(lines)
    assert not any(word in text for word in (*iw.DEVELOPMENT, "identifiable", "roots"))


def test_the_evaluation_writes_report_and_records(tmp_path, capsys):
    report, lines = diag.analyse(tmp_path, seed=1, transfer=True, scale=0.15)
    assert set(report["diagnosis"]) == set(report["prediction"]) == {"test", "transfer"}
    assert report["serving"]["source"] == "fallback" and lines


def test_a_model_is_advisory_unless_its_lifecycle_run_qualified_it(tmp_path):
    assert diag.model_status(tmp_path, "a").startswith("advisory")
    serving = {"version": "a", "qualified": True}
    (tmp_path / "lifecycle.json").write_text(json.dumps({"serving": serving}))
    assert diag.model_status(tmp_path, "a") == "qualified"
    assert diag.model_status(tmp_path, "b").startswith("advisory")


def test_qualification_and_gate_apply_every_criterion():
    good = {
        "incidents": 30,
        "healthy_runs": 2000,
        "false_per_1000_healthy_runs": 5.0,
        "false_per_1000_upper95": 7.5,
        "recall": 0.8,
        "false_positive_rate": 0.05,
        "ms_per_run": 5.0,
    }
    assert all(ml.requirement(good).values())
    worse = {
        "incidents": 29,
        "healthy_runs": 1999,
        "false_per_1000_healthy_runs": 5.01,
        "false_per_1000_upper95": 7.51,
        "recall": 0.79,
        "false_positive_rate": 0.051,
        "ms_per_run": 5.01,
    }
    assert not any(ml.requirement(worse).values())


def test_promotion_needs_the_gate_and_a_damaged_champion_falls_back(tmp_path):
    registry = ml.Registry(tmp_path / "r")
    models = []
    for kind, limit in (("rules", 1.0), ("rules", 2.0)):
        model = {"kind": kind, "threshold": limit, "schema": ml.SCHEMA}
        model["version"] = ml.version_of(model)
        registry.add(model)
        models.append(model)
    first, second = models
    assert registry.serving(first)[1] == "fallback"
    registry.promote(first["version"], {"reason": "first"})
    with pytest.raises(ValueError, match="needs a passed gate"):
        registry.promote(second["version"], {"passed": False})
    with pytest.raises(ValueError, match="no previous champion"):
        registry.rollback("x")
    old = {"kind": "rules", "threshold": 1.0}
    old["version"] = registry.add({**old, "version": ml.version_of(old)})
    with pytest.raises(ValueError, match="written for other scoring code"):
        registry.load(old["version"])
    with pytest.raises(ValueError, match="does not match"):
        registry.add({**first, "threshold": 3.0})
    found = ml.drills(tmp_path / "drill", first, second)
    assert found == {
        "failed_deployment_raised": True,
        "champion_unchanged_by_it": True,
        "damaged_champion_served": {"version": first["version"], "source": "previous"},
    }


def test_drift_without_outcomes_asks_a_person(tmp_path):
    report = {"retrain_reasons": ["input drift: x"], "quality": None}
    assert ml.adapt(None, report, [], {}, {}) == {
        "action": "investigate",
        "reason": "inputs drifted and no outcome is known",
    }
    assert ml.adapt(None, {"retrain_reasons": []}, [], {}, {}) == {
        "action": "none",
        "reason": "no trigger",
    }
    assert ml.psi(np.arange(100.0), np.arange(100.0)) == 0.0
    assert ml.psi(np.arange(100.0), np.arange(100.0) + 50) > ml.PSI_LIMIT


def test_the_lifecycle_and_its_command(tmp_path, capsys):
    for stale in ("registry-drill", "registry-temporary"):  # left by an earlier run: must not count
        (tmp_path / stale).mkdir()
        (tmp_path / stale / "registry.json").write_text("not json")
    assert ml.main(["--out", str(tmp_path), "--periods", "40", "--log", str(tmp_path / "log")]) == 0
    report = json.loads((tmp_path / "lifecycle.json").read_text())
    for name in ("candidates", "windows"):
        for entry in report[name].values():
            entry.pop("conditions", None)
    golden("lifecycle", report)
    assert len((tmp_path / "log").read_text().splitlines()) == len(iw.CONDITIONS)


def scripted(monkeypatch):
    """Replace training and scoring by a table, so that every lifecycle decision is reached."""
    seeds = []

    def pools_(seed, periods, condition="normal"):
        seeds.append([seed, periods, condition])
        return [(seed, i) for i in range(4)]

    def train(kind, fit, calibrate):
        model = {"kind": kind, "schema": ml.SCHEMA, "threshold": 1.0}
        model["fit"] = [list(fit[0]), len(fit), list(calibrate[0]), len(calibrate)]
        model["version"] = ml.version_of(model)
        return model

    def assess(model, periods):
        kind, seed, trained_on = model["kind"], periods[0][0], model["fit"][0][0]
        recall = {"rules": 0.7, "cusum": 0.7, "ewma_z": 0.85, "robust_z": 0.9}.get(kind, 0.0)
        recall = {"rolling_z": 0.9, "logistic": 0.95}.get(kind, recall)
        false = 6.0 if kind == "robust_z" else 2.0
        window = trained_on - 202600 - 21
        if 0 <= window < 5:  # retrained on a window: what it is worth depends on the window
            recall = {"logistic": [0.5, 0.5, 0.99, 0.5, 0.99], "cusum": [0.5, 0.99] + [0.5] * 3}
            recall = recall.get(kind, [0.5] * 5)[window]
            if seed >= 202600 + 51:  # after the reversal the gain is lost or the budget broken
                recall, false = (0.6, 2.0) if window == 2 else (0.95, 6.0)
        return {
            "version": model["version"],
            "ms_per_run": 1.0,
            "outcomes": (recall, false),
            "incidents": 40,
            "healthy_runs": 5000,
            "recall": recall,
            "false_per_1000_healthy_runs": false,
            "false_per_1000_upper95": false + 1,
            "false_positive_rate": 0.01,
        }

    def paired(first, second):
        recall, false = second[0] - first[0], second[1] - first[1]
        return {"recall": [recall] * 2, "false_per_1000": [false] * 2}

    def monitor(model, reference, window, labelled=0):
        quality = assess(model, window) if labelled else None
        return {
            "model": model["version"],
            "labelled_periods": labelled,
            "reference": list(reference[0]),
            "window": list(window[0]),
            "largest_input_psi": 0.12345,
            "quality": None if quality is None else ml.shown(quality),
            "retrain_reasons": ["input drift: a", "input drift: b"],
        }

    for name, fake in (("pools", pools_), ("train", train), ("assess", assess)):
        monkeypatch.setattr(ml, name, fake)
    monkeypatch.setattr(ml, "monitor", monitor)
    monkeypatch.setattr(ml.idt, "paired", paired)
    return seeds


def test_every_lifecycle_decision_is_recorded(tmp_path, monkeypatch, capsys):
    seeds = scripted(monkeypatch)
    log = tmp_path / "log"
    log.write_text("kept\n")
    out = tmp_path / "deep" / "out"
    assert ml.main(["--out", str(out), "--log", str(log)]) == 0
    printed = json.loads(capsys.readouterr().out)
    text = (out / "lifecycle.json").read_text()
    report = json.loads(text)
    assert text == json.dumps(report, indent=1, sort_keys=True) + "\n"
    assert printed == {"serving": report["serving"]}
    lines = log.read_text().splitlines()
    assert lines[0] == "kept" and lines[1] == json.dumps(json.loads(lines[1]), sort_keys=True)
    states = {}
    for path in sorted(out.glob("registry*/registry.json")):
        states[path.parent.name] = json.loads(path.read_text())
        assert (
            path.read_text()
            == json.dumps(states[path.parent.name], indent=1, sort_keys=True) + "\n"
        )
    golden(
        "scripted_lifecycle",
        {
            "report": report,
            "log": [json.loads(line) for line in lines[1:]],
            "pools": seeds,
            "registries": states,
        },
    )


def test_an_altered_version_is_named_and_a_rollback_says_why(tmp_path):
    registry = ml.Registry(tmp_path / "a" / "b")
    ml.Registry(tmp_path / "a" / "b")
    assert registry.state() == {"champion": None, "previous": None, "history": []}
    assert registry.serving({"kind": "rules"}) == ({"kind": "rules"}, "fallback")
    first, second = ({"kind": "rules", "schema": ml.SCHEMA, "threshold": t} for t in (1.0, 2.0))
    for model in (first, second):
        model["version"] = ml.version_of(model)
        assert registry.add(model) == model["version"]
    registry.promote(first["version"], {"reason": "first"})
    for wrong in (
        {
            "passed": True,
            "champion": {"version": "x"},
            "challenger": {"version": second["version"]},
        },
        {"passed": True, "champion": {"version": first["version"]}, "challenger": {"version": "x"}},
    ):
        with pytest.raises(ValueError, match="^promotion needs a passed gate against the current"):
            registry.promote(second["version"], wrong)
    registry.promote(
        second["version"],
        {
            "passed": True,
            "champion": {"version": first["version"]},
            "challenger": {"version": second["version"]},
        },
    )
    assert registry.rollback("too noisy") == first["version"]
    event = registry.state()["history"][-1]
    assert (event["action"], event["reason"]) == ("rollback", "too noisy") and event["at"] > 0
    assert registry.state()["previous"] == second["version"]
    path = tmp_path / "a" / "b" / "versions" / f"{second['version']}.json"
    path.write_text(json.dumps({**second, "threshold": 9.0}))
    with pytest.raises(ValueError, match=f"^model {second['version']} was altered$"):
        registry.load(second["version"])
    with pytest.raises(ValueError, match="was altered"):
        registry.rollback("again")


def test_monitoring_reports_each_reason(monkeypatch, pools):
    model = ml.train("rules", pools["train"], pools["validation"])
    shifted = iw.generate("development", 9, 44, "sudden")
    golden(
        "monitoring",
        [
            ml.monitor(model, pools["train"], pools["validation"]),
            ml.monitor(model, pools["train"], shifted),
            ml.monitor(model, pools["train"], shifted, labelled=44),
            ml.monitor(model | {"threshold": -1.0}, pools["train"], shifted, labelled=10),
        ],
    )
    at_limit = {"incidents": 30, "recall": ml.MIN_RECALL, "false_per_1000_healthy_runs": 0.0}
    at_limit["false_positive_rate"] = 0.0
    monkeypatch.setattr(ml, "assess", lambda m, p: at_limit)
    monkeypatch.setattr(ml, "psi", lambda a, b: ml.PSI_LIMIT)
    seen = ml.monitor(model, pools["train"], pools["train"], labelled=1)
    assert seen["retrain_reasons"] == []
    at_limit["recall"] = 0.0
    seen = ml.monitor(model, pools["train"], pools["train"], labelled=1)
    assert seen["retrain_reasons"] == ["quality: recall below the requirement"]
    at_limit["incidents"] = 29
    assert ml.monitor(model, pools["train"], pools["train"], labelled=1)["retrain_reasons"] == []
    monkeypatch.undo()
    reference = np.repeat([0.0, 1.0, 2.0, 3.0], 25)
    assert ml.psi(reference, np.zeros(10)) == pytest.approx(6.905408, abs=1e-6)
    assert ml.psi(reference, reference, bins=2) == 0.0
