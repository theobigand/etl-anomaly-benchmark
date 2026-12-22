"""Ordering, leakage, modes, adaptation, resumption, failures, events and drift."""

import numpy as np
import pandas as pd
import pytest
import unit_temporal as ut


def data(scenario="stationary", seed=1, rows=1500, change_at=1350):
    return ut.synthetic_series(scenario, seed, rows=rows, change_at=change_at)


def test_ties_keep_arrival_order_and_are_never_split():
    times = pd.Series([2, 1, 1, 3])
    assert ut.time_order(times).tolist() == [1, 2, 0, 3]
    stamps = pd.Series([0] * 40 + [1] * 45 + [2] * 30 + list(range(3, 88)))
    train_end, start = ut.chrono_bounds(stamps)
    assert stamps.iloc[train_end - 1] != stamps.iloc[train_end]
    assert stamps.iloc[start - 1] != stamps.iloc[start]
    with pytest.raises(ValueError, match="sort the rows"):
        ut.chrono_bounds(times)
    with pytest.raises(ValueError, match="at least 30"):
        ut.chrono_bounds(pd.Series(range(60)))
    with pytest.raises(ValueError, match="timestamp"):
        ut.time_order(pd.Series([1.0, np.nan]))


@pytest.mark.parametrize(
    ("mode", "adaptation", "kw"),
    [
        ("batch", "frozen", {}),
        ("micro_batch", "frozen", {}),
        ("micro_batch", "periodic", {"retrain_every": 100}),
        ("micro_batch", "drift", {}),
        ("micro_batch", "incremental", {}),
        ("stream", "frozen", {}),
    ],
)
def test_nothing_at_a_position_depends_on_later_rows(mode, adaptation, kw):
    x, times, _, _ = data("abrupt")
    later = x.copy()
    later.iloc[1400:] = 50.0
    a = ut.run(x, times, ut.RunningZScore, mode=mode, adaptation=adaptation, batch_size=50, **kw)
    b = ut.run(
        later, times, ut.RunningZScore, mode=mode, adaptation=adaptation, batch_size=50, **kw
    )
    upto = 1400 - a["future_start"]
    assert np.array_equal(a["scores"][:upto], b["scores"][:upto])
    assert np.array_equal(a["alerts"][:upto], b["alerts"][:upto])
    assert a["complete"] and len(a["scores"]) == len(x) - a["future_start"]


def test_the_three_modes_give_the_same_frozen_scores():
    x, times, _, _ = data()
    runs = [ut.run(x, times, ut.RunningZScore, mode=m, batch_size=64) for m in ut.MODES]
    assert np.allclose(runs[0]["scores"], runs[1]["scores"])
    assert np.allclose(runs[0]["scores"], runs[2]["scores"])
    assert runs[2]["blocks"] == 300 and runs[0]["blocks"] == 1


@pytest.mark.parametrize("adaptation", ["periodic", "drift", "incremental"])
def test_a_resumed_run_equals_an_uninterrupted_one(tmp_path, adaptation):
    x, times, _, _ = data("abrupt", change_at=1250)
    kw = {"mode": "micro_batch", "adaptation": adaptation, "batch_size": 40, "retrain_every": 80}
    whole = ut.run(x, times, ut.RunningZScore, **kw)
    path = tmp_path / "run.jsonl"
    part = ut.run(x, times, ut.RunningZScore, checkpoint=path, stop_after=3, **kw)
    assert not part["complete"] and part["blocks"] == 3
    with pytest.raises(ValueError, match="complete run"):
        ut.evaluate(part, np.zeros(len(x)))
    resumed = ut.run(x, times, ut.RunningZScore, checkpoint=path, **kw)
    assert np.allclose(resumed["scores"], whole["scores"])
    assert np.array_equal(resumed["alerts"], whole["alerts"])
    assert resumed["drift_alarms"] == whole["drift_alarms"]
    with pytest.raises(ValueError, match="another configuration"):
        ut.run(x * 2, times, ut.RunningZScore, checkpoint=path, **kw)


def test_requests_a_detector_or_mode_cannot_honour_are_refused():
    x, times, _, _ = data()

    class Frozen:
        def fit(self, f):
            return self

        def score(self, f):
            return f.abs().max(axis=1)

    with pytest.raises(ValueError, match="does not learn incrementally"):
        ut.run(x, times, Frozen, mode="stream", adaptation="incremental")
    with pytest.raises(ValueError, match="cannot adapt"):
        ut.run(x, times, Frozen, adaptation="periodic", retrain_every=5)
    with pytest.raises(ValueError, match="retrain_every"):
        ut.run(x, times, Frozen, mode="stream", adaptation="periodic")
    with pytest.raises(ValueError, match="mode is one of"):
        ut.run(x, times, Frozen, mode="online")
    with pytest.raises(ValueError, match="scenario is one of"):
        ut.synthetic_series("x", 1)


def test_a_failing_block_is_counted_and_raises_no_alert():
    x, times, labels, _ = data()

    class Flaky(ut.RunningZScore):
        calls = 0

        def score(self, frame):
            Flaky.calls += 1
            if Flaky.calls == 3:  # the first call calibrates the threshold
                raise RuntimeError("boom")
            return super().score(frame)

    out = ut.run(x, times, Flaky, mode="micro_batch", batch_size=50)
    assert out["failed_blocks"] == 1 and np.isnan(out["scores"][50:100]).all()
    assert not out["alerts"][50:100].any() and len(out["scores"]) == 300
    assert ut.evaluate(out, labels)["auroc"] is None


def test_events_delay_and_periods():
    labels = np.zeros(20, dtype=bool)
    labels[[4, 5, 6, 12, 13]] = True
    alerts = np.zeros(10, dtype=bool)
    alerts[[0, 3, 9]] = True  # rows 10, 13 and 19
    result = {
        "complete": True,
        "future_start": 10,
        "alerts": alerts,
        "scores": alerts.astype(float),
        "drift_alarms": [],
    }
    out = ut.evaluate(result, labels, periods=2)
    assert (out["events"], out["events_detected"], out["median_delay_rows"]) == (1, 1, 1.0)
    assert out["recall"] == 0.5 and out["false_alert_rate"] == 0.25
    assert out["recall_by_period"] == [0.5, None]


def test_the_monitor_is_quiet_on_a_stationary_series_and_fires_after_a_change():
    x, times, labels, change = data("abrupt", rows=4000, change_at=3600)
    # 2 percent of the calibration rows are anomalies, so the 0.99 quantile would sit on them
    kw = {"mode": "micro_batch", "batch_size": 100, "quantile": 0.97}
    frozen = ut.evaluate(ut.run(x, times, ut.RunningZScore, **kw), labels, change_at=change)
    assert frozen["drift"]["delay_rows"] <= 100
    assert frozen["drift"]["false_alert_rate_after"] > frozen["drift"]["false_alert_rate_before"]
    adapted = ut.run(x, times, ut.RunningZScore, adaptation="drift", window=300, **kw)
    assert adapted["refits"] >= 1
    after = ut.evaluate(adapted, labels, change_at=change)["drift"]
    assert after["false_alert_rate_after"] < frozen["drift"]["false_alert_rate_after"]
    quiet, times, labels, none = data("stationary", rows=4000)
    assert none is None
    assert len(ut.run(quiet, times, ut.RunningZScore, **kw)["drift_alarms"]) <= 1


def test_a_missing_column_is_drift_and_the_baseline_ignores_time():
    x, times, labels, change = data("schema", rows=2000, change_at=1800)
    out = ut.run(x, times, ut.RunningZScore, mode="micro_batch", batch_size=50)
    assert any(d > change for d in out["drift_alarms"])
    mixed = ut.random_baseline(x, labels, ut.RunningZScore, seed=3, quantile=0.97)
    assert mixed["recall"] > 0.5


def test_the_drift_distance_equals_the_two_sample_statistic():
    from scipy.stats import ks_2samp

    rng = np.random.default_rng(4)
    for trial in range(300):
        a = np.sort(rng.integers(0, 8, rng.integers(1, 60)).astype(float))
        b = np.sort(rng.normal(trial % 5, 2, rng.integers(1, 40)).round(0))
        for x, y in ((a, b), (b, a), (a, a)):
            assert ut.ks_statistic(x, y) == pytest.approx(ks_2samp(x, y).statistic, abs=1e-12)
