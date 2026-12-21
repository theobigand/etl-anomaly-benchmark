"""Engine-level tuning: the budget, the nested selection, failure accounting and the checkpoint."""

from __future__ import annotations

import json
import os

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


class Fixed:
    """A detector whose scores are the row positions: AUC is known from the labels."""

    def __init__(self, **params):
        pass

    def fit(self, df):
        return self

    def score(self, df):
        return pd.Series(np.arange(len(df), dtype=float), index=df.index)


class Infinite(Fixed):
    def score(self, df):
        return pd.Series(np.full(len(df), np.inf), index=df.index)


class Recorder(Fixed):
    seen: dict = {}

    def fit(self, df):
        Recorder.seen["fit"] = df.copy()
        return self

    def score(self, df):
        Recorder.seen["val"] = df.copy()
        return super().score(df)


def with_class(monkeypatch, cls, name="hbos"):
    monkeypatch.setitem(et.SPACES, name, (cls, et.SPACES[name][1]))


def test_the_configuration_spaces_are_pinned():
    assert {k: (v[0].__name__, list(v[1])) for k, v in et.SPACES.items()} == {
        "iforest": ("IsolationForestDetector", ["n_estimators", "max_samples"]),
        "lof": ("LOFDetector", ["n_neighbors", "metric"]),
        "knn": ("KNNDetector", ["n_neighbors", "method"]),
        "hbos": ("HBOSDetector", ["n_bins", "alpha"]),
        "autoencoder": (
            "TunableAutoencoder",
            ["max_iter", "learning_rate_init", "bottleneck"],
        ),
        "vae": ("VAEDetector", ["epoch_num", "lr", "latent_dim"]),
        "deep_svdd": ("DeepSVDDDetector", ["epochs", "learning_rate", "hidden_neurons"]),
        "lunar": ("LUNARDetector", ["n_neighbours", "n_epochs", "lr"]),
    }
    assert (et.SEED, et.BUDGET, et.MIN_ROWS) == (20261220, 8, 60)
    assert (et.INNER_VALIDATION_SHARE, et.FAULT_SHARE) == (0.3, 0.1)
    assert et.FAULT_KINDS == ("correlation", "cluster", "heavy_tail")


def test_configurations_start_with_the_default_and_are_distinct_and_seeded():
    got = et.configurations("iforest", 8, 1)
    assert got[0] == {} and len(got) == 8
    assert all(set(c) == {"n_estimators", "max_samples"} for c in got[1:])
    assert len({str(sorted(c.items())) for c in got[1:]}) == 7
    assert got == et.configurations("iforest", 8, 1) and got != et.configurations("iforest", 8, 2)
    assert et.configurations("hbos", 1, 1) == [{}]
    whole = et.configurations("hbos", 50, 1)
    assert len(whole) == 13  # the whole grid of twelve plus the default
    assert {(c["n_bins"], c["alpha"]) for c in whole[1:]} == {
        (b, a) for b in (5, 10, 20, 40) for a in (0.05, 0.1, 0.3)
    }


def test_inject_is_pinned_on_a_constant_column_and_all_three_fault_kinds():
    x = np.arange(90, dtype=float).reshape(30, 3)
    x[:, 2] = 5.0
    x[:, 1] = (x[:, 1] * 7) % 11
    out, labels = et.inject(x, 3)
    assert labels.dtype.kind == "i" and np.flatnonzero(labels).tolist() == [20, 23, 26]
    assert (out[labels == 0] == x[labels == 0]).all()
    assert np.allclose(out[20], [65.0793, 7.4203, 2.4451], atol=1e-3)
    assert np.allclose(out[23], [-303.725, 6.0, 5.0], atol=1e-3)
    assert np.allclose(out[26], [78.0, 10.0, 5.0], atol=1e-3)
    assert abs(out.sum() - 1228.219761) < 1e-3 and abs((out**2).sum() - 166824.259958) < 1e-1
    again, again_labels = et.inject(x, 3)
    assert (again == out).all() and (again_labels == labels).all()


def test_inject_marks_at_least_one_row_and_changes_only_marked_rows():
    out, labels = et.inject(np.zeros((5, 2)), 1)
    assert labels.sum() == 1 and (out != 0).any(axis=1).sum() <= 1
    big = np.random.default_rng(0).normal(size=(100, 6))
    out, labels = et.inject(big, 3)
    assert labels.sum() == 10
    assert set(np.flatnonzero((out != big).any(axis=1))) <= set(np.flatnonzero(labels))


def test_dominates_is_a_strict_pareto_order_on_area_time_and_memory():
    def t(auc, s, m):
        return {"auc": auc, "seconds": s, "peak_bytes": m}

    base = t(0.8, 2.0, 100)
    assert not et.dominates(base, base)
    assert et.dominates(t(0.9, 2.0, 100), base)
    assert et.dominates(t(0.8, 1.0, 100), base)
    assert et.dominates(t(0.8, 2.0, 50), base)
    assert et.dominates(t(0.8, 1.0, 50), base) and et.dominates(t(0.9, 2.0, 50), base)
    assert not et.dominates(t(0.9, 3.0, 100), base) and not et.dominates(t(0.9, 2.0, 200), base)
    assert not et.dominates(t(0.7, 1.0, 50), base) and not et.dominates(base, t(0.9, 2.0, 100))


def t(i, auc, s, m, st="ok"):
    return {"index": i, "auc": auc, "seconds": s, "peak_bytes": m, "status": st}


def test_pareto_keeps_only_non_dominated_valid_trials():
    trials = [
        t(0, 0.8, 1, 1),
        t(1, 0.9, 2, 1),
        t(2, 0.8, 2, 2),
        t(3, 0.99, 1, 1, "failed"),
        t(4, 0.9, 2, 1),
    ]
    assert et.pareto(trials) == [0, 1, 4]
    assert et.pareto([]) == []


def test_run_trial_reports_area_cost_and_failures(monkeypatch):
    labels = np.array([0, 0, 1, 1])
    df = pd.DataFrame({"a": [0.0, 1.0, 2.0, 3.0]})
    ok = et.run_trial(Fixed, {}, df, df, labels)
    assert set(ok) == {"params", "status", "auc", "seconds", "peak_bytes", "error"}
    assert (ok["params"], ok["status"], ok["auc"], ok["error"]) == ({}, "ok", 1.0, None)
    assert 0 <= ok["seconds"] < 5 and ok["peak_bytes"] > 0
    bad = et.run_trial(Boom, {"x": 1}, df, df, labels)
    assert (bad["status"], bad["auc"], bad["error"]) == ("failed", None, "ValueError: no fit")
    assert bad["params"] == {"x": 1}
    inf = et.run_trial(Infinite, {}, df, df, labels)
    assert (inf["status"], inf["auc"], inf["error"]) == ("non_finite_scores", None, None)

    class Long(Boom):
        def fit(self, df):
            raise ValueError("x" * 500)

    assert len(et.run_trial(Long, {}, df, df, labels)["error"]) == 200


def test_run_trial_measures_memory_in_bytes():
    class Hungry(Fixed):
        def fit(self, df):
            self.block = np.ones(1_000_000)  # eight megabytes
            return self

    df = pd.DataFrame({"a": [0.0, 1.0, 2.0, 3.0]})
    peak = et.run_trial(Hungry, {}, df, df, np.array([0, 0, 1, 1]))["peak_bytes"]
    assert 8_000_000 <= peak < 9_000_000


def test_a_budget_of_one_or_a_small_frame_is_the_default_with_a_reason(monkeypatch):
    with_class(monkeypatch, Fixed)
    one = et.select("hbos", frame(), budget=1)
    assert one == {"chosen": {}, "reason": "default: budget of one", "trials": [], "pareto": []}
    small = et.select("hbos", frame(rows=59))
    assert small == {
        "chosen": {},
        "reason": "default: too few rows or no numeric column",
        "trials": [],
        "pareto": [],
    }
    none = et.select("hbos", pd.DataFrame({"s": ["a"] * 100}))
    assert none["reason"] == "default: too few rows or no numeric column"
    assert len(et.select("hbos", frame(rows=60), budget=2)["trials"]) == 2
    assert len(et.select("hbos", frame(rows=100, cols=1), budget=2)["trials"]) == 2


def test_select_runs_the_whole_budget_and_reports_the_front_and_costs():
    out = et.select("hbos", frame(), budget=4)
    assert [t["index"] for t in out["trials"]] == [0, 1, 2, 3]
    assert all(t["status"] == "ok" and 0.0 <= t["auc"] <= 1.0 for t in out["trials"])
    assert all(t["seconds"] >= 0 and t["peak_bytes"] > 0 for t in out["trials"])
    best = max(out["trials"], key=lambda t: (t["auc"], -t["index"]))
    assert out["chosen"] == best["params"] and best["index"] in out["pareto"]
    assert out["reason"] == "best inner-validation area"
    again = et.select("hbos", frame(), budget=4)
    assert [t["auc"] for t in again["trials"]] == [t["auc"] for t in out["trials"]]
    assert again["chosen"] == out["chosen"]


def test_the_inner_split_and_the_corrupted_validation_part_are_pinned(monkeypatch):
    with_class(monkeypatch, Recorder)
    rng = np.random.default_rng(0)
    df = pd.DataFrame(
        {
            "a": rng.normal(size=100),
            "b": rng.normal(size=100) * 3 + 1,
            "c": np.full(100, 2.0),
            "s": ["x"] * 100,
        }
    )
    out = et.select("hbos", df, budget=2, seed=5)
    fit, val = Recorder.seen["fit"], Recorder.seen["val"]
    assert fit.shape == (70, 3) and val.shape == (30, 3) and list(fit.columns) == ["a", "b", "c"]
    assert abs(fit.to_numpy().sum() - 226.567497) < 1e-4
    assert abs(val.to_numpy().sum() - 84.474657) < 1e-4
    assert abs((val**2).to_numpy().sum() - 568.05298) < 1e-3
    assert (val["c"] == 2.0).all() or val["c"].nunique() > 1
    assert out["trials"][0]["auc"] == pytest.approx(1 / 3)


def test_ties_go_to_the_earlier_configuration_and_failures_are_never_chosen(monkeypatch):
    with_class(monkeypatch, Fixed)
    out = et.select("hbos", frame(), budget=3)
    assert len({t["auc"] for t in out["trials"]}) == 1 and out["chosen"] == {}
    with_class(monkeypatch, Boom)
    failed = et.select("hbos", frame(), budget=3)
    assert [t["status"] for t in failed["trials"]] == ["failed"] * 3
    assert failed["trials"][0]["error"] == "ValueError: no fit"
    assert failed["chosen"] == {} and failed["reason"] == "default: no configuration succeeded"
    assert failed["pareto"] == []


def test_the_time_limit_is_strict_and_keeps_the_trial(monkeypatch):
    monkeypatch.setattr(
        et,
        "run_trial",
        lambda *a, **k: {
            "params": a[1],
            "status": "ok",
            "auc": 0.5,
            "seconds": 1.0,
            "peak_bytes": 1,
            "error": None,
        },
    )
    equal = et.select("hbos", frame(), budget=2, time_limit=1.0)
    assert [t["status"] for t in equal["trials"]] == ["ok", "ok"]
    over = et.select("hbos", frame(), budget=2, time_limit=0.999)
    assert [t["status"] for t in over["trials"]] == ["over_time", "over_time"]
    assert over["chosen"] == {} and over["trials"][0]["seconds"] == 1.0
    assert et.select("hbos", frame(), budget=2, time_limit=-1.0)["reason"].startswith("default")


def test_the_checkpoint_writes_one_json_line_per_trial_and_resumes(tmp_path, monkeypatch):
    log = tmp_path / "trials.jsonl"
    first = et.select("hbos", frame(), budget=3, checkpoint=log)
    lines = log.read_text().splitlines()
    assert [json.loads(line)["index"] for line in lines] == [0, 1, 2]
    assert log.read_text().endswith("}\n")
    monkeypatch.setattr(et, "run_trial", lambda *a, **k: pytest.fail("rerun"))
    second = et.select("hbos", frame(), budget=3, checkpoint=log)
    assert second["trials"] == first["trials"] and len(log.read_text().splitlines()) == 3
    monkeypatch.undo()
    longer = et.select("hbos", frame(), budget=4, checkpoint=log)
    assert [t["index"] for t in longer["trials"]] == [0, 1, 2, 3]
    assert len(log.read_text().splitlines()) == 4
    assert longer["trials"][:3] == first["trials"]


def test_a_checkpoint_entry_for_another_configuration_is_not_reused(tmp_path):
    log = tmp_path / "trials.jsonl"
    stale = {
        "index": 1,
        "params": {"n_bins": 999},
        "status": "ok",
        "auc": 0.99,
        "seconds": 0.0,
        "peak_bytes": 1,
        "error": None,
    }
    log.write_text(json.dumps(stale) + "\n")
    out = et.select("hbos", frame(), budget=2, checkpoint=log)
    assert out["trials"][1]["params"] != {"n_bins": 999} and out["trials"][1]["auc"] != 0.99
    assert len(log.read_text().splitlines()) == 3  # the stale line and the two new ones


# The native detectors (numba, OpenMP) do not survive the forked workers of the mutation runner,
# which then reports every mutant they touch as a crash; the test runs normally everywhere else.
@pytest.mark.skipif(
    "MUTANT_UNDER_TEST" in os.environ, reason="native detectors crash in forked mutation workers"
)
@pytest.mark.parametrize(
    ("cls", "base"),
    [
        (et.TunedIforest, "iforest"),
        (et.TunedLof, "lof"),
        (et.TunedKnn, "knn"),
        (et.TunedHbos, "hbos"),
        (et.TunedAutoencoder, "autoencoder"),
        (et.TunedVae, "vae"),
        (et.TunedDeepSvdd, "deep_svdd"),
        (et.TunedLunar, "lunar"),
    ],
)
def test_every_tuned_detector_fits_scores_and_reports_its_selection(cls, base):
    df = frame()
    detector = cls(budget=2).fit(df)
    scores = detector.score(df)
    assert len(scores) == len(df) and np.isfinite(scores).all()
    settings = detector.settings()
    assert settings["tuned"] is True and settings["base"] == base
    assert (settings["budget"], settings["seed"]) == (2, et.SEED)
    assert len(settings["selection"]["trials"]) == 2
    assert cls.base == base


def test_the_tuned_detector_passes_its_settings_to_the_selection(monkeypatch):
    seen = {}

    def fake(name, df, **kwargs):
        seen.update(name=name, **kwargs)
        return {"chosen": {}, "reason": "r", "trials": [], "pareto": []}

    monkeypatch.setattr(et, "select", fake)
    detector = et.TunedHbos(budget=5, seed=9, time_limit=2.5)
    assert detector.selection is None
    detector.fit(frame())
    assert seen == {
        "name": "hbos",
        "budget": 5,
        "seed": 9,
        "time_limit": 2.5,
        "checkpoint": None,
        "tolerance": 0.0,
        "total_time_limit": et.TOTAL_TIME_LIMIT,
    }
    assert detector.settings() == {
        "tuned": True,
        "base": "hbos",
        "budget": 5,
        "seed": 9,
        "tolerance": 0.0,
        "total_time_limit": et.TOTAL_TIME_LIMIT,
        "space": et.SPACES["hbos"][1],
        "selection": detector.selection,
    }


def test_the_tuned_detector_defaults_and_refusal_before_fit():
    detector = et.TunedLof()
    assert (detector.budget, detector.seed, detector.time_limit) == (et.BUDGET, et.SEED, None)
    with pytest.raises(RuntimeError, match="^tuned detector not fitted. Call fit\\(\\) first.$"):
        detector.score(frame())
    df = frame()
    one = et.TunedHbos(budget=1).fit(df)
    assert np.allclose(one.score(df), et.SPACES["hbos"][0]().fit(df).score(df))


def trial(index, auc, seconds, peak, status="ok"):
    return {
        "index": index, "params": {"i": index}, "status": status, "auc": auc,
        "seconds": seconds, "peak_bytes": peak, "error": None,
    }  # fmt: skip


def test_a_tolerance_picks_the_cheapest_configuration_within_it(monkeypatch):
    trials = iter([trial(0, 0.80, 1.0, 100), trial(1, 0.84, 9.0, 900), trial(2, 0.835, 3.0, 300)])
    monkeypatch.setattr(et, "run_trial", lambda *a: next(trials))
    exact = et.select("hbos", frame(), budget=3, tolerance=0.0)
    assert exact["chosen"] == {"i": 1} and exact["reason"] == "best inner-validation area"
    trials = iter([trial(0, 0.80, 1.0, 100), trial(1, 0.84, 9.0, 900), trial(2, 0.835, 3.0, 300)])
    cheap = et.select("hbos", frame(), budget=3, tolerance=0.01)
    assert cheap["chosen"] == {"i": 2} and cheap["reason"] == "cheapest within the tolerance"
    trials = iter([trial(0, 0.80, 1.0, 100), trial(1, 0.84, 9.0, 900), trial(2, 0.835, 3.0, 300)])
    assert et.select("hbos", frame(), budget=3, tolerance=0.05)["chosen"] == {"i": 0}


def test_a_tolerance_never_selects_a_failed_configuration(monkeypatch):
    trials = iter([trial(0, None, 0.1, 10, "failed"), trial(1, 0.7, 5.0, 500)])
    monkeypatch.setattr(et, "run_trial", lambda *a: next(trials))
    out = et.select("hbos", frame(), budget=2, tolerance=0.5)
    assert out["chosen"] == {"i": 1} and [t["status"] for t in out["trials"]] == ["failed", "ok"]


def test_the_extended_budget_is_four_times_the_tuned_budget_and_names_match_the_registry():
    import detector_registry as dr

    assert et.EXTENDED_BUDGET == 4 * et.BUDGET
    expected = {"extended": et.EXTENDED_BUDGET, "lean": et.LEAN_BUDGET, "tuned": et.BUDGET}
    assert et.LEAN_BUDGET == et.BUDGET // 2
    for name, (module, cls) in dr.tuned_table().items():
        found = getattr(et, cls)
        base, kind = name.rsplit("_", 1)
        assert module == "engine_tuning" and found.base == base
        assert found().budget == expected[kind]
        assert found.takes_run_seed is True
        limit = et.NEURAL_TIME_LIMIT if base in et.NEURAL else et.TOTAL_TIME_LIMIT
        assert found().total_time_limit == limit


def test_a_total_time_limit_stops_starting_configurations_but_always_runs_the_default(
    tmp_path, monkeypatch
):
    with_class(monkeypatch, Fixed)
    log = tmp_path / "log.jsonl"
    out = et.select("hbos", frame(), budget=4, total_time_limit=-1.0, checkpoint=log)
    statuses = [t["status"] for t in out["trials"]]
    assert statuses == ["ok", "not_run", "not_run", "not_run"]
    assert out["chosen"] == {} and out["pareto"] == [0]
    assert (
        out["trials"][2]["error"] == "total time limit reached" and out["trials"][2]["index"] == 2
    )
    assert len(log.read_text().splitlines()) == 1  # the skipped ones are not stored as run
    again = et.select("hbos", frame(), budget=4, checkpoint=log)  # a resume runs them
    assert [t["status"] for t in again["trials"]].count("not_run") == 0


def test_a_skipped_configuration_is_recorded_field_by_field():
    out = et.select("hbos", frame(), budget=2, total_time_limit=-1.0)
    skipped = out["trials"][1]
    assert skipped == {
        "params": et.configurations("hbos", 2, et.SEED)[1],
        "status": "not_run",
        "auc": None,
        "seconds": 0.0,
        "peak_bytes": 0,
        "error": "total time limit reached",
        "index": 1,
    }


def test_the_time_limit_is_exceeded_only_strictly_after_the_start(monkeypatch):
    clock = iter([100.0, 100.0, 105.0, 105.0, 105.0])  # start, check of 0, check of 1, spare
    monkeypatch.setattr(et.time, "perf_counter", lambda: next(clock))
    monkeypatch.setattr(et, "run_trial", lambda *a: trial(0, 0.7, 1.0, 10))
    out = et.select("hbos", frame(), budget=2, total_time_limit=5.0)
    assert [t["status"] for t in out["trials"]] == ["ok", "ok"]  # 5 seconds elapsed is not over 5


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        ((10.0, 100), (2.0, 300), 1),  # relative cost: 1.333 against 1.2
        ((10.0, 100), (8.0, 300), 0),
        ((2.0, 300), (10.0, 100), 0),
    ],
)
def test_the_cost_is_relative_to_the_largest_valid_trial(monkeypatch, first, second, expected):
    trials = iter([trial(0, 0.90, *first), trial(1, 0.895, *second)])
    monkeypatch.setattr(et, "run_trial", lambda *a: next(trials))
    assert et.select("hbos", frame(), budget=2, tolerance=0.01)["chosen"] == {"i": expected}


def test_a_configuration_exactly_at_the_tolerance_is_still_near(monkeypatch):
    trials = iter([trial(0, 1.0, 9.0, 900), trial(1, 0.5, 1.0, 100)])
    monkeypatch.setattr(et, "run_trial", lambda *a: next(trials))
    assert et.select("hbos", frame(), budget=2, tolerance=0.5)["chosen"] == {"i": 1}


def test_the_reason_names_the_budget_only_for_a_budget_of_one():
    assert et.select("hbos", frame(rows=10), budget=2)["reason"] == (
        "default: too few rows or no numeric column"
    )
    assert et.select("hbos", frame(), budget=1)["reason"] == "default: budget of one"


def test_the_tuned_detector_hands_its_checkpoint_to_the_selection(tmp_path, monkeypatch):
    with_class(monkeypatch, Fixed)
    log = tmp_path / "log.jsonl"
    et.TunedHbos(budget=2, checkpoint=log).fit(frame())
    assert len(log.read_text().splitlines()) == 2


def test_the_heavy_tail_fault_clips_the_draw_at_thirty_and_hits_a_third_of_the_columns(
    monkeypatch,
):
    real = np.random.default_rng

    class Rng:
        def __init__(self, seed):
            self.inner = real(seed)

        def standard_cauchy(self, n):
            return np.array([-100.0, 100.0, -30.5, 30.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])[
                :n
            ]

        def __getattr__(self, name):
            return getattr(self.inner, name)

    monkeypatch.setattr(et.np.random, "default_rng", Rng)
    out, labels = et.inject(np.zeros((40, 12)), 3)
    counts = (out != 0).sum(axis=1)
    heavy = out[counts == 4]
    assert labels.sum() == 4 and len(heavy) == 1
    assert sorted(heavy[0][heavy[0] != 0]) == [-60.0, -60.0, 60.0, 60.0]


def test_the_default_grid_point_of_a_neural_detector_is_never_drawn_again():
    for name in et.NEURAL:
        space = et.SPACES[name][1]
        default = et.DEFAULT_POINTS[name]
        assert set(default) == set(space) and all(default[k] in space[k] for k in space)
        drawn = et.configurations(name, 10**6, 3)
        assert drawn[0] == {} and default not in drawn
        size = 1
        for values in space.values():
            size *= len(values)
        assert len(drawn) == size  # the whole grid but its default point, plus the default first
    assert (
        {} in et.configurations("hbos", 10**6, 3) and len(et.configurations("hbos", 10**6, 3)) == 13
    )


def test_a_neural_trial_is_not_memory_traced_and_reports_convergence(monkeypatch):
    class Net(Fixed):
        def settings(self):
            return {"converged": True}

    x = frame()
    labels = np.array([0, 1] * (len(x) // 2))
    traced = et.run_trial(Net, {}, x, x, labels, trace_memory=False)
    assert (traced["peak_bytes"], traced["memory_traced"], traced["converged"]) == (0, False, True)
    plain = et.run_trial(Net, {}, x, x, labels)
    assert "converged" not in plain and "memory_traced" not in plain and plain["peak_bytes"] > 0


def test_a_neural_selection_does_not_trace_memory_and_a_classical_one_does(monkeypatch):
    seen = []

    def spy(cls, params, fit_x, val_x, labels, trace_memory=True):
        seen.append(trace_memory)
        return {"params": params, "status": "ok", "auc": 0.5, "seconds": 0.1, "peak_bytes": 1,
                "error": None}  # fmt: skip

    monkeypatch.setattr(et, "run_trial", spy)
    et.select("vae", frame(), budget=2)
    et.select("hbos", frame(), budget=2)
    assert seen == [False, False, True, True]


def test_the_environment_checkpoint_is_keyed_by_detector_budget_seed_and_data(
    tmp_path, monkeypatch
):
    monkeypatch.setenv(et.CHECKPOINT_ENV, str(tmp_path))
    a, b = et.TunedHbos(budget=2, seed=1), et.TunedHbos(budget=2, seed=2)
    df = frame()
    path = a._checkpoint_path(df)
    assert path.parent == tmp_path and path.name.startswith("hbos-2-1-120x4-")
    assert path != b._checkpoint_path(df) and path != a._checkpoint_path(frame(seed=1))
    assert path == a._checkpoint_path(df)
    given = tmp_path / "mine.jsonl"
    assert et.TunedHbos(checkpoint=given)._checkpoint_path(df) == given
    monkeypatch.delenv(et.CHECKPOINT_ENV)
    assert a._checkpoint_path(df) is None


def test_an_explicit_total_time_limit_overrides_the_class_default():
    assert et.TunedHbos(total_time_limit=7.0).total_time_limit == 7.0
    assert et.TunedHbos(total_time_limit=None).total_time_limit is None
    assert et.TunedHbos().total_time_limit == et.TOTAL_TIME_LIMIT
    assert et.TunedVae().total_time_limit == et.NEURAL_TIME_LIMIT


def test_the_default_checkpoint_is_keyed_by_the_data_and_the_fit_uses_it(tmp_path, monkeypatch):
    monkeypatch.setenv(et.CHECKPOINT_ENV, str(tmp_path))
    df = frame()
    tuned = et.TunedHbos(budget=2)
    path = tuned._checkpoint_path(df)
    assert path.parent == tmp_path and path.name.startswith("hbos-2-")
    assert path.name.endswith(".jsonl") and len(path.stem.rsplit("-", 1)[1]) == 16
    shuffled_index = df.set_axis(range(100, 100 + len(df)))
    assert tuned._checkpoint_path(shuffled_index) == path  # the index is not part of the key
    assert tuned._checkpoint_path(frame(seed=1)) != path
    tuned.fit(df)
    assert path.is_file() and len(path.read_text().splitlines()) == 2
    explicit = et.TunedHbos(budget=2, checkpoint=tmp_path / "own.jsonl")
    assert explicit._checkpoint_path(df) == tmp_path / "own.jsonl"
    monkeypatch.delenv(et.CHECKPOINT_ENV)
    assert tuned._checkpoint_path(df) is None


def test_a_failed_neural_style_trial_reports_no_convergence_and_untraced_memory():
    df = frame()
    labels = np.zeros(len(df))
    trial = et.run_trial(Boom, {}, df, df, labels, trace_memory=False)
    assert trial["status"] == "failed" and trial["memory_traced"] is False
    assert trial["converged"] is None and trial["peak_bytes"] == 0
    traced = et.run_trial(Boom, {}, df, df, labels)
    assert "converged" not in traced and "memory_traced" not in traced


def test_the_tunable_autoencoder_is_the_library_autoencoder_at_its_defaults():
    from etl_benchmark.quality.autoencoder import AutoencoderDetector

    wide = pd.DataFrame(np.random.default_rng(0).normal(size=(200, 8)), columns=list("abcdefgh"))
    plain = AutoencoderDetector(max_iter=20).fit(wide)
    tunable = et.TunableAutoencoder(max_iter=20).fit(wide)
    assert np.array_equal(plain.score(wide).to_numpy(), tunable.score(wide).to_numpy())
    assert tunable.settings()["hidden_layer_sizes"] == plain.settings()["hidden_layer_sizes"]
    assert (tunable.settings()["learning_rate_init"], tunable.settings()["bottleneck"]) == (
        0.001,
        0.5,
    )
    narrow = et.TunableAutoencoder(max_iter=5, bottleneck=0.25, learning_rate_init=0.01).fit(wide)
    assert narrow.settings()["hidden_layer_sizes"] == [8, 2, 8]
    assert narrow._fitted_model().network_.learning_rate_init == 0.01
    one = pd.DataFrame({"a": np.arange(50.0)})
    assert et.TunableAutoencoder(max_iter=5).fit(one).settings()["hidden_layer_sizes"] == [2, 1, 2]
    assert et.SPACES["autoencoder"][0] is et.TunableAutoencoder


def test_the_seeded_deep_svdd_seeds_the_global_generators_and_refits_identically():
    import random

    rng = np.random.default_rng(0)
    frame = pd.DataFrame(rng.normal(size=(300, 4)), columns=list("abcd"))
    first = et.SeededDeepSVDD(epochs=3).fit(frame).score(frame).to_numpy()
    random.random(), np.random.random()  # move the global generators
    second = et.SeededDeepSVDD(epochs=3).fit(frame).score(frame).to_numpy()
    assert np.array_equal(first, second)
    assert et.SeededDeepSVDD.name == "deep_svdd_seeded"
    assert issubclass(et.SeededDeepSVDD, et.deep.DeepSVDDDetector)
