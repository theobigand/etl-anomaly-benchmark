"""Workload-adaptive detectors, abstention, drill counts and model equivalence (#491, #492)."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "platform"))

import incident_abstain as ab  # noqa: E402
import incident_adapt as ad  # noqa: E402
import incident_detect as idt  # noqa: E402
import incident_drill as drill  # noqa: E402
import incident_rca as rca  # noqa: E402
import incident_world as iw  # noqa: E402
import model_lifecycle as ml  # noqa: E402

GOLDEN = Path(__file__).parent / "golden" / "reliability"


def golden(name, value):
    """Numbers to 1e-6 (the last bits differ between machines), everything else exactly."""
    path = GOLDEN / f"{name}.json"
    if os.environ.get("WRITE_GOLDEN"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")
    expected = json.loads(path.read_text())

    def near(found, wanted):
        if isinstance(wanted, dict):
            assert set(found) == set(wanted)
            for key in wanted:
                near(found[key], wanted[key])
        elif isinstance(wanted, list):
            assert len(found) == len(wanted)
            for a, b in zip(found, wanted, strict=True):
                near(a, b)
        elif isinstance(wanted, float):
            assert found == pytest.approx(wanted, rel=1e-4, abs=1e-6)
        else:
            assert found == wanted

    near(json.loads(json.dumps(value)), expected)


def column(*values):
    return np.array(values, float)[:, None]


def test_late_start_leaves_two_runs_before_the_first_incident():
    observed = np.arange(20.0)[:, None]
    faulty = iw.Period("p", "f", observed, [{"start": 12, "end": 15}, {"start": 7, "end": 9}])
    healthy = iw.Period("q", "healthy", observed, [])
    cut, same = ad.late_start([faulty, healthy])
    assert cut.observed[0, 0] == 5.0 and len(cut.observed) == 15
    assert cut.incidents == [{"start": 7, "end": 10}, {"start": 2, "end": 4}]
    assert (cut.pid, cut.family) == ("p", "f") and len(same.observed) == 20
    early = iw.Period("r", "f", observed, [{"start": 1, "end": 3}])
    assert ad.late_start([early])[0].incidents == early.incidents


def test_a_rolling_baseline_uses_only_the_past_and_the_reference_until_it_has_enough():
    z = column(*[2.0] * 30, *[5.0] * 10)
    out = ad.rolled(z, 30)[:, 0]
    assert list(out[:15]) == [2.0] * 15  # ten past values, five runs behind, are needed
    assert list(out[15:30]) == [0.0] * 15
    assert list(out[30:]) == [3.0] * 10
    z[39] = 99.0
    assert list(ad.rolled(z, 30)[:39, 0]) == list(out[:39])


def test_an_adapted_baseline_stays_silent_first_and_only_quiet_values_move_it():
    z = column(1, 1, 1, 2, 9, 1)
    out = ad.adapted(z, warm=3, half_life=1)[:, 0]
    assert list(out) == [0.0, 0.0, 0.0, 1.0, 7.5, -0.5]
    assert not ad.adapted(z, warm=6, half_life=1).any()


def test_residuals_remove_common_changes_and_keep_only_a_fall_of_the_rate():
    row = np.full(len(iw.SIGNALS), 1.0)
    row[[ad.RATE, ad.LATENCY, ad.WAREHOUSE, ad.PROCESSED]] = 150.0, 80.0, 40.0, 75.0
    low = row.copy()
    low[ad.RATE] = 50.0
    out = ad.residual(np.stack([row, low]), 100.0)
    assert out[0, ad.LATENCY] == pytest.approx(np.log(2))
    assert np.isnan(out[0, ad.WAREHOUSE])
    assert out[0, ad.PROCESSED] == pytest.approx(np.log(76) - np.log(151))
    assert list(out[:, ad.RATE]) == [100.0, 50.0]
    assert ad.RATE == 0 and out[0, 1] == 1.0


def test_load_and_quiet_level_scale_a_score_down_but_never_up():
    observed = np.full((3, len(iw.SIGNALS)), np.nan)
    observed[:, ad.RATE] = 200.0, np.nan, 10.0
    assert ad.load_ratio(observed, 100.0) == pytest.approx([1.1, 1.1, 1.0])
    scores = np.array([2.0] * 20 + [50.0] * 3 + [6.0] * 20)
    out = ad.quiet_level(scores, window=60, usual=1.0, limit=10.0)
    assert list(out[:15]) == [2.0] * 10 + [2.0] * 5
    assert out[20] == pytest.approx(25.0)  # the loud runs never enter the quiet level
    assert out[42] < 6.0 and ad.quiet_level(scores, 60, 100.0, 10.0).tolist() == scores.tolist()


def test_the_worst_case_and_the_order_of_selection():
    view = {
        "failed": [],
        "recall": 0.9,
        "false_per_1000_healthy_runs": 5.0,
        "false_positive_rate": 0.05,
    }
    worse = view | {"failed": ["recall"], "recall": 0.5, "false_per_1000_healthy_runs": 1.0}
    assert ad.brief({"a": view, "b": worse}) == {
        "eligible": False,
        "within_alert_limits": True,
        "failed_requirements": 1,
        "min_recall": 0.5,
        "max_false_per_1000": 5.0,
        "max_flagged": 0.05,
    }
    assert ad.brief({"a": view})["eligible"]
    assert not ad.brief({"a": view | {"false_positive_rate": 0.06}})["within_alert_limits"]
    assert not ad.brief({"a": view | {"false_per_1000_healthy_runs": 5.1}})["within_alert_limits"]

    def row(eligible, within, failed, recall, false=1.0):
        return {
            "eligible": eligible,
            "within_alert_limits": within,
            "failed_requirements": failed,
            "min_recall": recall,
            "max_false_per_1000": false,
        }

    table = {"loud": row(False, False, 1, 0.99), "quiet": row(False, True, 9, 0.1)}
    assert ad.select(table) == "quiet"
    table["ok"] = row(True, True, 0, 0.8)
    table["better"] = row(True, True, 0, 0.9, 4.0)
    table["same"] = row(True, True, 0, 0.9, 3.0)
    assert ad.select(table) == "same"
    assert ad.select({"b": row(False, False, 2, 0.9), "a": row(False, False, 1, 0.1)}) == "a"


def test_every_candidate_of_the_plan_is_built_and_causal():
    train = iw.generate("development", 5, 12)
    methods = ad.candidates(train)
    assert len(methods) == 30
    assert sorted({f for f, _ in methods.values()}) == sorted(
        {"rules", "logistic", "trees", "ewma", "rolling", "adaptive", "load", "residual", "drift",
         "logistic rolling", "logistic residual", "trees residual"}
    )  # fmt: skip
    observed = iw.generate("development", 6, 10, "sudden")[0].observed
    changed = observed.copy()
    changed[150:] *= 3.0
    found = {}
    for name, (_, scorer) in methods.items():
        scores = scorer(observed)
        assert scores[:150] == pytest.approx(scorer(changed)[:150]), name
        found[name] = [float(scores.sum()), float(scores.max()), float(scores[100])]
    golden("candidates", found)


def test_the_detector_study_selects_on_selection_periods_and_evaluates_once(monkeypatch, tmp_path):
    def cheap(train):
        ref = idt.reference(train)
        rules = lambda o: idt.score({"kind": "rules"}, o)  # noqa: E731
        return {
            "rules": ("rules", rules),
            "logistic": ("logistic", lambda o: ad._peak(idt.zscores(o, ref), 0.3)),
            "trees": ("trees", lambda o: ad._peak(idt.zscores(o, ref), 1.0)),
            "half": ("rules", lambda o: rules(o) / 2),
        }

    monkeypatch.setattr(ad, "candidates", cheap)
    monkeypatch.setattr(ad.time, "perf_counter", lambda: 0.0)
    assert ad.main(["--out", str(tmp_path), "--scale", "0.02"]) == 0
    report = json.loads((tmp_path / "adaptation.json").read_text())
    assert report["configurations"] == 8 and len(report["selection"]) == 8
    assert set(report["results"]) >= {report["selected"], "rules | normal", "logistic | normal"}
    assert report["qualified"] is False
    golden("adaptation", report)


def seen(moved, blind=()):
    components = {}
    for signal in moved:
        components[signal.split(".")[0]] = {"first": 0, "peak": 15.0}
    return {"moved": moved, "blind": list(blind), "components": components}


def test_a_component_is_named_from_its_own_signals_and_says_why_not():
    rule = {"own": 1, "margin": 0.1, "score": 0.0, "probability": 0.0}
    lock = seen({"warehouse.lock_wait_ms": 1, "processor.rate": -1})
    assert ab.own_signals(lock, "warehouse") == ["warehouse.lock_wait_ms"]
    assert ab.own_signals(seen({"processor.rate": -1}), "processor") == []
    assert ab.own_signals(seen({"source.rate": -1}), "source") == ["source.rate"]
    named = ab.answer(lock, rule)
    assert named["named"] and named["reason"] == "" and named["probability"] is None
    assert named["order"][0] == "warehouse"
    hidden = ab.answer(seen({"broker.backlog": 1}, blind=["processor"]), rule)
    assert not hidden["named"] and hidden["reason"] == "unmeasured component"
    assert ab.answer(seen({"broker.backlog": 1}, blind=["processor"]), rule | {"own": 0})["named"]
    only = ab.answer(seen({"broker.backlog": 1}, blind=["host"]), rule | {"own": 2})
    assert not only["named"]
    assert ab.answer(seen({}), rule) == {
        "order": [], "named": False, "scores": {}, "probability": None,
        "reason": "insufficient evidence",
    }  # fmt: skip
    assert ab.answer(lock, rule | {"score": 0.99})["reason"] == (
        "insufficient or contradictory evidence"
    )
    two = seen({"warehouse.errors": 1, "processor.errors": 1})
    assert ab.answer(two, rule)["reason"] == "ambiguous causes"
    weights = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    half = ab.answer(lock, rule | {"probability": 0.7}, weights)
    assert half["probability"] == 0.5 and half["reason"] == "possibly a false alert"
    assert ab.answer(lock, rule | {"probability": 0.5}, weights)["named"]
    assert ab.answer(lock, rule | {"own": 2})["reason"] == "only consequences observed"
    scores = rca.graph_scores(lock)
    assert ab.described(lock, scores) == [scores["warehouse"], scores["warehouse"], 2.0, 1.0, 0.5]


def case(pid, moved, roots=None, identifiable=True):
    out = {"period": pid, "seen": None if moved is None else seen(moved)}
    if roots is not None:
        out["truth"] = {"roots": roots, "identifiable": identifiable}
    return out


def test_names_are_judged_against_truth_and_any_name_on_a_false_alert_is_wrong():
    lock = {"warehouse.lock_wait_ms": 1}
    incidents = [
        case("a", lock, ["warehouse"]),
        case("a", lock, ["source"]),
        case("b", None, ["source"]),
        case("c", lock, ["warehouse"], identifiable=False),
    ]
    false = [case("d", lock), case("d", {})]
    rows = ab.judged(incidents, false, ab.UNGATED, ())
    assert rows == [
        ("a", "known", True, True),
        ("a", "known", True, False),
        ("b", "known", False, False),
        ("c", "hidden", True, True),
        ("d", "false", True, False),
        ("d", "false", False, False),
    ]
    assert ab.measures(rows) == {
        "identifiable": 3,
        "unidentifiable": 1,
        "false_alerts": 2,
        "coverage": 2 / 3,
        "correct_of_all": 1 / 3,
        "confident_wrong": 1 / 3,
        "names_on_false_alerts": 0.5,
        "abstains_on_unidentifiable": 0.0,
        "right_among_names": 0.5,
        "wrong_or_baseless_per_case": 2 / 6,
    }
    better = [r if r[1] != "false" else (r[0], r[1], False, False) for r in rows]
    low, high = ab.gain(rows, better)
    assert 0.0 <= low <= high <= 1.0 and ab.gain(rows, rows) == [0.0, 0.0]
    more = [
        case("e", lock | {"warehouse.errors": 1}, ["warehouse"]),
        case("f", {"source.rate": -1, "processor.rate": -1, "host.cpu_pct": 1}, ["host"]),
    ]
    weights = ab.calibrator([*incidents, *more], false)
    assert len(weights) == 6 and any(weights)
    golden("calibrator", weights)


def test_the_rule_is_chosen_among_those_that_still_name_half():
    assert len(ab.rules_of_the_plan()) == 144
    assert ab.rules_of_the_plan()[0] == {
        "own": 1, "persist": "consecutive", "margin": 0.1, "score": 0.0, "probability": 0.0,
    }  # fmt: skip

    def row(name, coverage, bad, right):
        measured = {
            "coverage": coverage,
            "wrong_or_baseless_per_case": bad,
            "correct_of_all": right,
        }
        return {"name": name}, measured

    table = [row("silent", 0.49, 0.0, 0.4), row("a", 0.5, 0.2, 0.9), row("b", 0.9, 0.1, 0.5)]
    assert ab.select(table) == {"name": "b"}
    assert ab.select([*table, row("c", 0.6, 0.1, 0.6)]) == {"name": "c"}
    assert ab.select(table[:1]) == ab.UNGATED


def test_the_abstention_study_adopts_only_a_measured_improvement(monkeypatch, tmp_path):
    monkeypatch.setattr(
        ab,
        "SPACE",
        {"own": (1,), "persist": ("consecutive", "anywhere"), "margin": (0.1,), "score": (0.0,),
         "probability": (0.0, 0.5)},
    )  # fmt: skip
    monkeypatch.setattr(ab.rca, "diagnosis", lambda train, periods, model, ref: len(periods))
    assert ab.main(["--out", str(tmp_path), "--scale", "0.15"]) == 0
    report = json.loads((tmp_path / "abstention.json").read_text())
    assert report["rules_compared"] == 4
    check = report["results"]["evaluation"]
    assert report["adopted"] == (
        check["change_in_right_among_names"][0] > 0 and check["after"]["coverage"] >= 0.5
    )
    golden("abstention", report)


def test_the_adopted_rule_is_one_of_the_plan_and_has_its_weights():
    assert ab.ADOPTED in ab.rules_of_the_plan() and len(ab.WEIGHTS) == 6


def test_a_signal_seen_twice_apart_counts_only_when_asked():
    observed = np.zeros((40, len(iw.SIGNALS)))
    restarts = iw.INDEX["processor.restarts"]
    observed[[11, 15], restarts] = 9.0
    ref = {"median": [0.0] * len(iw.SIGNALS), "spread": [1.0] * len(iw.SIGNALS)}
    assert rca.evidence(observed, ref, 10)["moved"] == {}
    assert rca.evidence(observed, ref, 10, "anywhere")["moved"] == {"processor.restarts": 1}
    observed[15, restarts] = 0.0
    assert rca.evidence(observed, ref, 10, "anywhere")["moved"] == {}


def trial(fault, component, named=None, before=None, delay=1.0, reason=""):
    out = {"fault": fault, "component": component, "detected": named is not None}
    if named is None:
        return out
    return out | {
        "delay_s": delay,
        "named": named != "",
        "reason": reason,
        "answer": [named or "host"],
        "named_without_rule": bool(before),
        "answer_without_rule": [before] if before else [],
    }


def test_repeated_drills_are_counted_per_fault(tmp_path):
    first = {"alerts": 3, "alerts_outside_any_injection": 1, "trials": [
        trial("lock", "warehouse", "warehouse", "warehouse", 0.04),
        trial("slow", "processor", "", "host", 2.26, "only consequences observed"),
    ]}  # fmt: skip
    second = {"alerts": 1, "alerts_outside_any_injection": 0, "trials": [
        trial("lock", "warehouse", "broker", None, 1.0),
        trial("slow", "processor"),
    ]}  # fmt: skip
    for i, report in enumerate((first, second)):
        (tmp_path / f"{i}.json").write_text(json.dumps(report))
    files = [str(tmp_path / f"{i}.json") for i in range(2)]
    assert drill.main(["--out", str(tmp_path / "out"), "--summarise", *files]) == 0
    summary = json.loads((tmp_path / "out" / "drill_summary.json").read_text())
    assert (summary["runs"], summary["alerts"], summary["alerts_outside_any_injection"]) == (
        2,
        4,
        1,
    )
    assert summary["faults"]["lock"] == {
        "trials": 2, "detected": 2, "right": 1, "wrong": 1, "abstained": 0,
        "right_without_rule": 1, "wrong_without_rule": 0, "delays_s": [0.0, 1.0], "reasons": {},
    }  # fmt: skip
    assert summary["faults"]["slow"] == {
        "trials": 2, "detected": 1, "right": 0, "wrong": 0, "abstained": 1,
        "right_without_rule": 0, "wrong_without_rule": 1, "delays_s": [2.3],
        "reasons": {"only consequences observed": 1},
    }  # fmt: skip
    assert summary["totals"] == {
        "trials": 4, "detected": 3, "right": 1, "wrong": 1, "abstained": 1,
        "right_without_rule": 1, "wrong_without_rule": 1,
    }  # fmt: skip
    with pytest.raises(SystemExit):
        drill.main(["--out", str(tmp_path)])


def test_equivalence_separates_identity_numbers_and_decisions(tmp_path, capsys):
    probe = iw.generate("development", 9, 12)
    model = ml.train("logistic", probe, probe)
    same = ml.equivalence(model, model, probe)
    assert same == {
        "identical_artifact": True,
        "identical_training_bytes": True,
        "max_relative_parameter_difference": 0.0,
        "numerically_equivalent": True,
        "differing_decisions": 0,
        "decisions": 2880,
    }
    near = model | {"intercept": model["intercept"] * (1 + 1e-6), "version": "x",
                    "training_digest": "y"}  # fmt: skip
    found = ml.equivalence(model, near, probe)
    assert not found["identical_artifact"] and not found["identical_training_bytes"]
    assert found["numerically_equivalent"]
    assert found["max_relative_parameter_difference"] == pytest.approx(1e-6, rel=1e-3)
    far = model | {"intercept": model["intercept"] * (1 + 1e-4)}
    assert not ml.equivalence(model, far, probe)["numerically_equivalent"]
    assert not ml.equivalence(model, model | {"budget": "other"}, probe)["numerically_equivalent"]
    assert not ml.equivalence(model, model | {"extra": 1}, probe)["numerically_equivalent"]
    loose = model | {"threshold": 2.0}
    assert ml.equivalence(model, loose, probe)["differing_decisions"] > 0
    rules = ml.train("rules", probe, probe)
    bumped = rules | {"threshold": rules["threshold"] * (1 + 1e-9)}
    assert not ml.equivalence(rules, bumped, probe)["numerically_equivalent"]
    for name, document in (("a", model), ("b", near), ("c", far)):
        (tmp_path / f"{name}.json").write_text(json.dumps(document))
    assert ml.main(["--compare", str(tmp_path / "a.json"), str(tmp_path / "b.json"),
                    "--periods", "10"]) == 0  # fmt: skip
    assert json.loads(capsys.readouterr().out)["numerically_equivalent"]
    assert ml.main(["--compare", str(tmp_path / "a.json"), str(tmp_path / "c.json"),
                    "--periods", "10"]) == 1  # fmt: skip
    assert set(ml.environment()) == {"system", "machine", "python", "numpy", "scikit-learn"}
    with pytest.raises(SystemExit):
        ml.main([])
