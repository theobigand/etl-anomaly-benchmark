"""Engine-level tuning: the budget, the nested selection, failure accounting and the checkpoint."""

from __future__ import annotations

import engine_tuning as et
import numpy as np
import pandas as pd
import pytest


def frame(rows=120, cols=4, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(size=(rows, cols)), columns=[f"c{i}" for i in range(cols)])


class Boom:
    def __init__(self, **params):
        pass

    def fit(self, df):
        raise ValueError("no fit")


def test_configurations_start_with_the_default_and_are_distinct_and_seeded():
    got = et.configurations("iforest", 8, 1)
    assert got[0] == {} and len(got) == 8
    assert len({str(sorted(c.items())) for c in got[1:]}) == 7
    assert got == et.configurations("iforest", 8, 1) and got != et.configurations("iforest", 8, 2)
    assert et.configurations("hbos", 1, 1) == [{}]
    assert len(et.configurations("hbos", 50, 1)) == 13  # the whole grid of twelve plus the default


def test_inject_marks_the_requested_share_and_changes_only_those_rows():
    x = np.random.default_rng(0).normal(size=(100, 6))
    out, labels = et.inject(x, 3)
    assert labels.sum() == 10
    changed = (out != x).any(axis=1)
    assert set(np.flatnonzero(changed)) <= set(np.flatnonzero(labels == 1))
    assert changed.sum() >= 9
    again, again_labels = et.inject(x, 3)
    assert (again == out).all() and (again_labels == labels).all()


def test_a_budget_of_one_or_a_small_frame_is_the_default_with_a_reason():
    assert et.select("hbos", frame(), budget=1)["reason"] == "default: budget of one"
    small = et.select("hbos", frame(rows=20))
    assert small["chosen"] == {} and small["trials"] == []
    assert small["reason"] == "default: too few rows or no numeric column"


def test_select_runs_the_whole_budget_and_reports_the_front_and_costs():
    out = et.select("hbos", frame(), budget=4)
    assert [t["index"] for t in out["trials"]] == [0, 1, 2, 3]
    assert all(t["status"] == "ok" and 0.0 <= t["auc"] <= 1.0 for t in out["trials"])
    assert all(t["seconds"] >= 0 and t["peak_mb"] > 0 for t in out["trials"])
    best = max(out["trials"], key=lambda t: (t["auc"], -t["index"]))
    assert out["chosen"] == best["params"] and best["index"] in out["pareto"]
    again = et.select("hbos", frame(), budget=4)
    assert [t["auc"] for t in again["trials"]] == [t["auc"] for t in out["trials"]]
    assert again["chosen"] == out["chosen"]


def test_failed_configurations_stay_in_the_trial_list_and_are_never_chosen(monkeypatch):
    monkeypatch.setitem(et.SPACES, "hbos", (Boom, et.SPACES["hbos"][1]))
    out = et.select("hbos", frame(), budget=3)
    assert [t["status"] for t in out["trials"]] == ["failed"] * 3
    assert out["trials"][0]["error"] == "ValueError: no fit"
    assert out["chosen"] == {} and out["reason"] == "default: no configuration succeeded"
    assert out["pareto"] == []


def test_a_configuration_over_the_time_limit_is_kept_but_not_chosen():
    out = et.select("hbos", frame(), budget=3, time_limit=-1.0)
    assert [t["status"] for t in out["trials"]] == ["over_time"] * 3 and out["chosen"] == {}


def test_the_checkpoint_resumes_without_rerunning_finished_configurations(tmp_path, monkeypatch):
    log = tmp_path / "trials.jsonl"
    first = et.select("hbos", frame(), budget=3, checkpoint=log)
    assert len(log.read_text().splitlines()) == 3
    monkeypatch.setattr(et, "run_trial", lambda *a, **k: pytest.fail("rerun"))
    second = et.select("hbos", frame(), budget=3, checkpoint=log)
    assert second["trials"] == first["trials"] and len(log.read_text().splitlines()) == 3


def t(i, auc, s, m, st="ok"):
    return {"index": i, "auc": auc, "seconds": s, "peak_mb": m, "status": st}


def test_pareto_keeps_only_non_dominated_valid_trials():
    trials = [
        t(0, 0.8, 1, 1),
        t(1, 0.9, 2, 1),
        t(2, 0.8, 2, 2),
        t(3, 0.99, 1, 1, "failed"),
        t(4, 0.9, 2, 1),
    ]
    assert et.pareto(trials) == [0, 1, 4]
    assert et.dominates(trials[1], trials[2]) and not et.dominates(trials[1], trials[4])


def test_the_tuned_detector_fits_scores_and_reports_its_selection():
    df = frame()
    detector = et.TunedHbos(budget=3).fit(df)
    scores = detector.score(df)
    assert len(scores) == len(df) and np.isfinite(scores).all()
    settings = detector.settings()
    assert settings["tuned"] and settings["base"] == "hbos" and settings["budget"] == 3
    assert len(settings["selection"]["trials"]) == 3
    with pytest.raises(RuntimeError, match="^tuned detector not fitted. Call fit\\(\\) first.$"):
        et.TunedLof().score(df)
    one = et.TunedHbos(budget=1).fit(df)
    default = et.SPACES["hbos"][0]().fit(df)
    assert np.allclose(one.score(df), default.score(df))
