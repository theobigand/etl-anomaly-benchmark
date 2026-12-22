"""Exact values of the ordered evaluation on small inputs."""

import hashlib
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import unit_temporal as ut


def error(call, *args, **kwargs):
    with pytest.raises(ValueError) as found:
        call(*args, **kwargs)
    return str(found.value)


def test_running_z_score_values():
    frame = pd.DataFrame({"a": [1.0, 3.0], "b": [5.0, 5.0]})
    model = ut.RunningZScore().fit(frame)
    assert model.n == 2
    assert model.mean.tolist() == [2.0, 5.0] and model.m2.tolist() == [2.0, 0.0]
    new = pd.DataFrame({"a": [5.0, 2.0], "b": [5.0, 1.0]}, index=[7, 9])
    pd.testing.assert_series_equal(model.score(new), pd.Series([3.0, 4.0], index=[7, 9]))
    assert model.partial_fit(new.iloc[:1]) is model and model.n == 3
    empty = ut.RunningZScore().fit(frame.iloc[:0])
    assert empty.score(new).tolist() == [5.0, 2.0]


def test_equal_timestamps_keep_the_order_of_arrival_in_a_long_series():
    times = pd.Series(np.random.default_rng(0).integers(0, 3, 2000))
    expected = sorted(range(2000), key=lambda i: (times[i], i))
    assert ut.time_order(times).tolist() == expected
    assert error(ut.time_order, pd.Series([np.nan])) == "every row needs a timestamp"


@pytest.mark.parametrize(
    ("rows", "fractions", "expected"),
    [
        (150, (0.6, 0.2, 0.2), (90, 120)),
        (150, (0.2, 0.2, 0.6), (30, 60)),
        (200, (0.5, 0.25, 0.25), (100, 150)),
    ],
)
def test_block_bounds(rows, fractions, expected):
    assert ut.chrono_bounds(pd.Series(range(rows)), fractions) == expected


@pytest.mark.parametrize("fractions", [(0.19, 0.21, 0.6), (0.3, 0.19, 0.51), (0.6, 0.21, 0.19)])
def test_a_block_of_29_rows_is_refused(fractions):
    message = error(ut.chrono_bounds, pd.Series(range(150)), fractions)
    assert message == "every block needs at least 30 rows"


@pytest.mark.parametrize(
    "fractions", [(0.5, 0.5), (0.5, 0.5, 0.0), (0.6, 0.2, 0.3), (0.25, 0.25, 0.25, 0.25)]
)
def test_fractions_are_checked(fractions):
    message = error(ut.chrono_bounds, pd.Series(range(150)), fractions)
    assert message == "three positive fractions that sum to 1"


def test_a_cut_moves_past_the_rows_of_one_timestamp():
    stamps = np.arange(200)
    stamps[120] = stamps[119]
    stamps[161] = stamps[160] = stamps[159]
    assert ut.chrono_bounds(pd.Series(stamps)) == (121, 162)
    assert error(ut.chrono_bounds, pd.Series([1] * 200)) == "every block needs at least 30 rows"
    assert error(ut.chrono_bounds, pd.Series([2, 1])) == "sort the rows by time first"


def test_past_transform_values():
    frame = pd.DataFrame({"a": [1.0, 3.0, np.nan, 8.0], "b": [np.nan] * 4, "c": [2.0] * 4})
    fitted = ut.PastTransform().fit(frame)
    assert fitted.median.to_dict() == {"a": 3.0, "b": 0.0, "c": 2.0}
    assert fitted.mean.to_dict() == {"a": 3.75, "b": 0.0, "c": 2.0}
    assert fitted.std.to_dict() == {"a": np.sqrt(6.6875), "b": 1.0, "c": 1.0}
    out = fitted.transform(pd.DataFrame({"a": [np.nan], "b": [2.0], "c": [np.nan]}))
    assert out.iloc[0].tolist() == [-0.75 / np.sqrt(6.6875), 2.0, 0.0]


def test_the_drift_threshold_is_a_quantile_of_reference_windows():
    reference = pd.DataFrame(np.random.default_rng(1).normal(size=(90, 2)), columns=["a", "b"])
    monitor = ut.DriftMonitor(reference, 30, seed=5)
    starts = np.random.default_rng(5).integers(0, 61, 200)
    null = [monitor.distance(reference.iloc[s : s + 30]) for s in starts]
    assert monitor.threshold == float(np.quantile(null, 0.99))
    assert ut.DriftMonitor(reference, 30, 5, 0.5).threshold == float(np.quantile(null, 0.5))
    assert monitor.distance(reference) == 0.0
    gone = reference.assign(a=np.nan)
    assert monitor.distance(gone) == 1.0
    monitor.threshold = 1.0
    assert not monitor.fired(gone)
    monitor.threshold = 0.99
    assert monitor.fired(gone)
    assert ut.DriftMonitor(reference, 90, 0).threshold == 0.0
    for window in (29, 91):
        message = error(ut.DriftMonitor, reference, window, 0)
        assert message == "the drift window lies in [30, reference rows]"


@pytest.mark.parametrize(
    ("platform", "peak", "expected"),
    [
        ("darwin", 3 * 1048576 + 300000, 3.3),
        ("linux", 3 * 1024 + 300, 3.3),
        ("darwin", 1048576 * 10**6, 10.0**6),
        ("linux", 1024 * 10**6, 10.0**6),
    ],
)
def test_peak_memory_in_megabytes(monkeypatch, platform, peak, expected):
    fake = SimpleNamespace(
        RUSAGE_SELF=11,
        getrusage=lambda who: SimpleNamespace(ru_maxrss=peak if who == 11 else 0),
    )
    monkeypatch.setattr(ut, "resource", fake)
    monkeypatch.setattr(ut, "sys", SimpleNamespace(platform=platform))
    assert ut._peak_mb() == expected


class Clock:
    """Each reading advances by a different amount, so every duration is distinct."""

    def __init__(self):
        self.now, self.calls = 0.0, 0

    def perf_counter(self):
        self.calls += 1
        self.now += self.calls / 7000
        return self.now


def series(rows=200):
    x = pd.DataFrame({"a": np.random.default_rng(2).normal(size=rows)})
    return x, pd.Series(range(rows))


class Echo:
    """Scores a row by its standardised value."""

    log: list

    def fit(self, frame):
        self.log.append(("fit", frame.index[0], frame.index[-1], frame["a"].mean().round(9)))
        return self

    def score(self, frame):
        return frame["a"]


class Learner(Echo):
    """Adds the number of rows learnt to every score."""

    seen = 0

    def partial_fit(self, frame):
        self.log.append(("partial", frame.index[0], frame.index[-1]))
        self.seen += len(frame)
        return self

    def score(self, frame):
        return frame["a"] + self.seen


def make(kind=Echo):
    log = []

    def build():
        model = kind()
        model.log = log
        return model

    return build, log


class Monitor:
    made: list = []
    fires = ()

    def __init__(self, reference, window, seed):
        Monitor.made.append((len(reference), window, seed))
        self.seen = []
        Monitor.last = self

    def fired(self, rows):
        span = (rows.index[0], rows.index[-1] + 1)
        self.seen.append(span)
        return span[1] in Monitor.fires


@pytest.fixture
def spied(monkeypatch):
    Monitor.made, Monitor.fires = [], ()
    monkeypatch.setattr(ut, "DriftMonitor", Monitor)
    monkeypatch.setattr(ut, "time", Clock())
    monkeypatch.setattr(ut, "_peak_mb", lambda: 12.5)
    return Monitor


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_the_default_run(spied, tmp_path):
    x, times = series()
    build, log = make()
    path = tmp_path / "deep" / "er" / "run.jsonl"
    out = ut.run(x, times, build, checkpoint=path)
    header = {
        "mode": "batch",
        "adaptation": "frozen",
        "batch_size": 40,
        "retrain_every": 0,
        "window": 160,
        "drift_window": 100,
        "quantile": 0.99,
        "fractions": [0.6, 0.2, 0.2],
        "seed": 0,
        "data_sha256": hashlib.sha256(
            pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()
        ).hexdigest(),
    }
    fit = x["a"].iloc[:120]
    z = (x["a"] - fit.mean()) / fit.std(ddof=0)
    threshold = float(np.quantile(z.iloc[120:160], 0.99))
    assert out["header"] == header and spied.made == [(120, 100, 0)]
    assert log == [("fit", 0, 119, 0.0)]
    assert out["scores"].dtype == np.float64 and out["scores"].tolist() == z.iloc[160:].tolist()
    assert out["alerts"].dtype == bool
    assert out["alerts"].tolist() == (z.iloc[160:] > threshold).tolist()
    assert spied.last.seen == [(160, 200)]  # the single batch is checked although it is short
    block = {
        "lo": 160,
        "hi": 200,
        "status": "completed",
        "refit_seconds": 0.0,
        "score_seconds": 0.000571,
        "scores": z.iloc[160:].tolist(),
        "alerts": (z.iloc[160:] > threshold).tolist(),
        "threshold": threshold,
        "model": [0, 120, 160],
        "drift": False,
        "drift_checked_to": 200,
    }
    assert path.read_text() == json.dumps(header) + "\n" + json.dumps(block) + "\n"
    assert {k: out[k] for k in ("complete", "future_start", "drift_alarms", "blocks")} == {
        "complete": True,
        "future_start": 160,
        "drift_alarms": [],
        "blocks": 1,
    }
    assert (out["failed_blocks"], out["refits"]) == (0, 0)
    assert out["cost"] == {
        "initial_fit_seconds": 0.000286,
        "refit_seconds": 0,
        "score_seconds": 0.000571,
        "rows_per_second": 70052.5,
        "latency_ms_p50": 0.0143,
        "latency_ms_p99": 0.0143,
        "peak_memory_mb": 12.5,
    }


def test_periodic_refits_use_the_last_window_and_cost_is_summed(spied, tmp_path):
    x, times = series()
    build, log = make()
    path = tmp_path / "run.jsonl"
    spied.fires = (190,)
    kw = {"mode": "micro_batch", "adaptation": "periodic", "batch_size": 10, "retrain_every": 20}
    out = ut.run(x, times, build, window=100, drift_window=30, seed=4, checkpoint=path, **kw)
    blocks = records(path)[1:]
    assert spied.made == [(120, 30, 4)]
    assert [b["model"] for b in blocks] == [
        [0, 120, 160],
        [0, 120, 160],
        [80, 155, 180],
        [80, 155, 180],
    ]
    assert [entry[1:3] for entry in log] == [(0, 119), (80, 154)]
    assert spied.last.seen == [(160, 190)]
    assert [(b["drift"], b["drift_checked_to"]) for b in blocks] == [
        (False, 160),
        (False, 160),
        (True, 190),
        (False, 190),
    ]
    assert out["drift_alarms"] == [190] and out["refits"] == 1 and out["blocks"] == 4
    # readings k and k+1 of the clock differ by (k+1)/7000
    assert [b["refit_seconds"] for b in blocks] == [0.0, 0.0, 0.001143, 0.0]
    assert [b["score_seconds"] for b in blocks] == [0.000571, 0.000857, 0.001429, 0.001714]
    assert out["cost"] == {
        "initial_fit_seconds": 0.001143,
        "refit_seconds": 0.001143,
        "score_seconds": 0.004571,
        "rows_per_second": 8750.8,
        "latency_ms_p50": 0.1143,
        "latency_ms_p99": 0.1705,
        "peak_memory_mb": 12.5,
    }


def test_the_window_starts_at_the_first_row_when_it_is_longer_than_the_past(spied, tmp_path):
    x, times = series()
    build, _ = make()
    path = tmp_path / "run.jsonl"
    kw = {"mode": "micro_batch", "adaptation": "periodic", "batch_size": 20, "retrain_every": 20}
    ut.run(x, times, build, window=500, checkpoint=path, **kw)
    assert [b["model"] for b in records(path)[1:]] == [[0, 120, 160], [0, 135, 180]]


@pytest.mark.parametrize(("batch_size", "expected"), [(10, 30), (40, 40), (500, 120)])
def test_the_default_drift_window(spied, batch_size, expected):
    x, times = series()
    out = ut.run(x, times, make()[0], mode="micro_batch", batch_size=batch_size)
    assert out["header"]["drift_window"] == expected


def test_a_drift_alarm_refits_on_the_next_block(spied, tmp_path):
    x, times = series()
    spied.fires = (170,)
    path = tmp_path / "run.jsonl"
    kw = {"mode": "micro_batch", "adaptation": "drift", "batch_size": 10, "drift_window": 10}
    whole = ut.run(x, times, make()[0], checkpoint=path, **kw)
    assert [b["model"][2] for b in records(path)[1:]] == [160, 170, 170, 170]
    assert whole["refits"] == 1


@pytest.mark.parametrize("stop", [0, 2, 4])
def test_a_resumed_incremental_run_replays_what_was_learnt(spied, tmp_path, stop):
    x, times = series()
    kw = {"mode": "micro_batch", "adaptation": "incremental", "batch_size": 10, "drift_window": 10}
    whole = ut.run(x, times, make(Learner)[0], **kw)
    path = tmp_path / "run.jsonl"
    part = ut.run(x, times, make(Learner)[0], checkpoint=path, stop_after=stop, **kw)
    assert part["blocks"] == stop and part["complete"] is (stop == 4)
    build, log = make(Learner)
    resumed = ut.run(x, times, build, checkpoint=path, **kw)
    assert resumed["scores"].tolist() == whole["scores"].tolist()
    assert [e for e in log if e[0] == "partial"] == [
        ("partial", lo, lo + 9) for lo in (160, 170, 180, 190)
    ]
    assert resumed["complete"] and resumed["blocks"] == 4


def test_a_run_stopped_before_its_first_block_has_no_latency(spied):
    x, times = series()
    out = ut.run(x, times, make()[0], stop_after=0)
    assert out["alerts"].dtype == bool and len(out["alerts"]) == len(out["scores"]) == 0
    assert out["cost"]["rows_per_second"] is None
    assert out["cost"]["latency_ms_p50"] is None and out["cost"]["latency_ms_p99"] is None


def test_an_empty_checkpoint_file_is_resumed_from_the_start(spied, tmp_path):
    x, times = series()
    path = tmp_path / "run.jsonl"
    path.write_text("")
    assert ut.run(x, times, make()[0], checkpoint=path)["blocks"] == 1
    assert len(records(path)) == 1


def test_a_score_equal_to_the_threshold_raises_no_alert_and_non_finite_is_null(spied, tmp_path):
    x, times = series()

    class Constant(Echo):
        def score(self, frame):
            values = np.ones(len(frame), dtype=int)
            return values if len(frame) == 40 and frame.index[0] == 120 else values * np.nan

    class Ties(Echo):
        def score(self, frame):
            return np.ones(len(frame))

    assert not ut.run(x, times, make(Ties)[0])["alerts"].any()
    path = tmp_path / "run.jsonl"
    out = ut.run(x, times, make(Constant)[0], checkpoint=path)
    assert records(path)[1]["scores"] == [None] * 40 and np.isnan(out["scores"]).all()


def test_failures_are_recorded_and_the_old_model_keeps_serving(spied, tmp_path):
    x, times = series()

    class Broken(Learner):
        def fit(self, frame):
            if len(self.log) > 0 and frame.index[-1] != 119:
                raise RuntimeError("no fit")
            return super().fit(frame)

        def score(self, frame):
            if frame.index[0] == 170:
                raise KeyError("no score")
            return super().score(frame)

    path = tmp_path / "run.jsonl"
    build, log = make(Broken)
    kw = {"mode": "micro_batch", "batch_size": 10, "drift_window": 10}
    out = ut.run(x, times, build, adaptation="incremental", checkpoint=path, **kw)
    blocks = records(path)[1:]
    assert (blocks[1]["status"], blocks[1]["error"]) == ("failed", "KeyError: 'no score'")
    assert out["failed_blocks"] == 1
    assert [e[1] for e in log if e[0] == "partial"] == [160, 180, 190]
    path.unlink()
    out = ut.run(
        x, times, make(Broken)[0], adaptation="periodic", retrain_every=30, checkpoint=path, **kw
    )
    blocks = records(path)[1:]
    assert blocks[3]["refit_error"] == "RuntimeError: no fit"
    assert blocks[3]["model"] == [0, 120, 160] and out["refits"] == 0


def test_refused_requests_say_why():
    x, times = series()
    build, _ = make()
    wrong = f"mode is one of {ut.MODES}, adaptation one of {ut.ADAPTATIONS}"
    assert error(ut.run, x, times, build, mode="online") == wrong
    assert error(ut.run, x, times, build, mode="stream", adaptation="never") == wrong
    message = error(ut.run, x, times, build, adaptation="drift")
    assert message == "a single batch cannot adapt"
    message = error(ut.run, x, times, build, mode="stream", adaptation="periodic")
    assert message == "periodic retraining needs retrain_every"
    message = error(ut.run, x, times, build, mode="stream", adaptation="incremental")
    assert message == "this detector has no partial_fit: it does not learn incrementally"
    message = error(ut.run, x, times, build, mode="micro_batch", batch_size=0)
    assert message == "batch_size is at least 1"
    once = ut.run(x, times, build, mode="micro_batch", batch_size=1, stop_after=1)
    assert once["header"]["batch_size"] == 1
    once = ut.run(
        x, times, build, mode="stream", adaptation="periodic", retrain_every=1, stop_after=2
    )
    assert once["refits"] == 1


def test_another_configuration_is_refused(tmp_path):
    x, times = series()
    path = tmp_path / "run.jsonl"
    ut.run(x, times, make()[0], checkpoint=path)
    message = error(ut.run, x, times, make()[0], seed=1, checkpoint=path)
    assert message == "the checkpoint belongs to another configuration or data"


def finished(alerts, scores=None, alarms=(), start=2):
    alerts = np.array(alerts, dtype=bool)
    return {
        "complete": True,
        "future_start": start,
        "alerts": alerts,
        "scores": alerts.astype(float) if scores is None else np.array(scores, dtype=float),
        "drift_alarms": list(alarms),
    }


def test_the_whole_metric_record():
    y = [1, 1, 0, 0, 0, 1, 1, 0, 1, 1]  # future block; two rows precede it
    alerts = [0, 1, 0, 1, 0, 0, 0, 0, 0, 1]
    scores = [0.1, 0.9, 0.2, 0.8, 0.3, 0.4, 0.5, 0.0, 0.6, 0.7]
    out = ut.evaluate(finished(alerts, scores), np.array([1, 0, *y]))
    assert out == {
        "recall": 2 / 6,
        "false_alert_rate": 0.25,
        "events": 3,
        "events_detected": 2,
        "median_delay_rows": 1.0,
        "false_alert_rate_by_period": [0.0, 0.5, 0.0, None],
        "recall_by_period": [0.5, 0.0, 0.0, 0.5],
        "auroc": 17 / 24,
        "average_precision": out["average_precision"],
    }
    assert out["average_precision"] == pytest.approx(
        (1 + 2 / 3 + 3 / 4 + 4 / 5 + 5 / 6 + 6 / 9) / 6
    )


def test_one_class_has_no_ranking_metrics_and_no_delay():
    out = ut.evaluate(finished([0, 1, 0, 0]), np.zeros(6))
    assert out["median_delay_rows"] is None and out["recall"] is None
    assert "auroc" not in out and out["events"] == 0
    out = ut.evaluate(finished([0, 0, 0, 0]), np.ones(6))
    assert out["median_delay_rows"] is None and out["false_alert_rate"] is None
    assert "auroc" not in out and (out["events"], out["events_detected"]) == (1, 0)


def test_requests_for_metrics_that_cannot_be_honoured():
    result = finished([0, 0, 0, 0])
    assert error(ut.evaluate, result, np.zeros(5)) == "one label per row of the data"
    assert error(ut.evaluate, {"complete": False}, np.zeros(6)) == "evaluate a complete run"
    for change_at in (2, 6):
        message = error(ut.evaluate, result, np.zeros(6), change_at=change_at)
        assert message == "the change point lies inside the future block"
    for change_at in (3, 5):
        assert "drift" in ut.evaluate(result, np.zeros(6), change_at=change_at)


def test_drift_around_the_change():
    y = [0, 1, 0, 0, 1, 0, 0, 0, 0, 0]
    alerts = [1, 1, 0, 0, 0, 1, 1, 0, 0, 0]
    result = finished(alerts, alarms=[4, 6, 9, 11])
    out = ut.evaluate(result, np.array([0, 0, *y]), change_at=6, recovery_window=4, tolerance=0.0)
    # trailing false-alert share: 1, 1, .5, .333, .333, .333, .667, .5, .5, 0 against .333
    assert out["drift"] == {
        "delay_rows": 3,
        "false_alarms_before": 2,
        "recall_before": 1.0,
        "recall_after": 0.0,
        "false_alert_rate_before": 1 / 3,
        "false_alert_rate_after": 0.4,
        "recovery_rows": 5,
    }


@pytest.mark.parametrize(
    ("alerts", "tolerance", "expected"),
    [
        ([0, 0, 0, 0, 1, 0, 0, 0, 0, 0], 0.25, 0),  # equal to the target is not above it
        ([0, 0, 0, 0, 1, 0, 0, 0, 0, 0], 0.2, 4),
        ([0, 0, 0, 0, 0, 0, 0, 0, 0, 1], 0.2, None),
        ([0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0.0, 0),
    ],
)
def test_recovery_after_the_change(alerts, tolerance, expected):
    out = ut.evaluate(
        finished(alerts), np.zeros(12), change_at=6, recovery_window=4, tolerance=tolerance
    )
    assert out["drift"]["recovery_rows"] == expected
    assert out["drift"]["delay_rows"] is None


def test_the_default_tolerance_and_recovery_window():
    # one alert in 100 trailing rows is within 0.02 of nothing; three are not
    alerts = np.zeros(300, dtype=bool)
    alerts[[150, 151]] = True
    quiet = ut.evaluate(finished(alerts), np.zeros(302), change_at=102)
    assert quiet["drift"]["recovery_rows"] == 0
    alerts[152] = True
    loud = ut.evaluate(finished(alerts), np.zeros(302), change_at=102)
    assert loud["drift"]["recovery_rows"] == 150
    early = np.zeros(300, dtype=bool)
    early[10] = True  # a share is read only once half a window of rows exists
    for tolerance, expected in [(0.025, 0), (0.0195, 41)]:
        out = ut.evaluate(finished(early), np.zeros(302), change_at=12, tolerance=tolerance)
        assert out["drift"]["recovery_rows"] == expected


def test_no_negative_before_the_change_counts_as_a_zero_target():
    y = np.array([0, 0, 1, 1, 0, 0, 0, 0])
    out = ut.evaluate(
        finished([0, 0, 1, 0, 0, 0]), y, change_at=4, recovery_window=2, tolerance=0.5
    )
    assert out["drift"]["false_alert_rate_before"] is None
    assert out["drift"]["recovery_rows"] == 1


def test_the_random_baseline_shuffles_rows_and_labels_together(monkeypatch):
    seen = {}

    def run(x, times, build, **kw):
        seen.update(x=x, times=times, make=build, **kw)
        return "result"

    def evaluate(result, labels):
        assert result == "result"
        return {"labels": labels.tolist()}

    monkeypatch.setattr(ut, "run", run)
    monkeypatch.setattr(ut, "evaluate", evaluate)
    x = pd.DataFrame({"a": range(6)})
    order = np.random.default_rng(3).permutation(6)
    out = ut.random_baseline(x, [0, 1, 2, 3, 4, 5], Echo, seed=3)
    assert out == {"labels": order.tolist()}
    pd.testing.assert_frame_equal(seen.pop("x"), pd.DataFrame({"a": order}))
    pd.testing.assert_series_equal(seen.pop("times"), pd.Series(np.arange(6)))
    assert seen == {"make": Echo, "quantile": 0.99, "fractions": ut.FRACTIONS, "seed": 3}


@pytest.mark.parametrize("scenario", ut.SCENARIOS)
def test_synthetic_scenarios(scenario):
    frame, times, labels, change = ut.synthetic_series(scenario, 7)
    rng = np.random.default_rng(7)
    values = rng.normal(size=(4000, 3))
    step = np.arange(4000)
    after = step >= 3600
    if scenario == "abrupt":
        values[after] += 2.0
    if scenario == "gradual":
        values += np.clip((step - 3600) / 200, 0, 1)[:, None] * 2.0
    if scenario == "seasonal":
        values[after] += 2.0 * np.sin(2 * np.pi * step[after] / 200)[:, None]
    if scenario == "variance":
        values[after] *= 2.5
    rate = np.where(after & (scenario == "prevalence"), 0.10, 0.02)
    expected = rng.random(4000) < rate
    values[expected, 0] += 8.0
    if scenario == "schema":
        values[after, 2] = np.nan
    assert list(frame.columns) == ["c0", "c1", "c2"]
    np.testing.assert_array_equal(frame.to_numpy(), values)
    assert labels.tolist() == expected.tolist()
    assert times.iloc[0] == pd.Timestamp("2026-01-01") and len(times) == 4000
    assert (times.diff().dropna() == pd.Timedelta("1min")).all()
    assert change == (None if scenario == "stationary" else 3600)


def test_an_unknown_scenario_is_refused():
    assert error(ut.synthetic_series, "x", 1) == f"scenario is one of {ut.SCENARIOS}"


def test_a_first_cut_of_one_row_still_moves_past_its_timestamp():
    stamps = pd.Series([0] * 40 + list(range(1, 161)))
    assert ut.chrono_bounds(stamps, (0.005, 0.495, 0.5)) == (40, 100)


def test_the_score_divides_by_the_spread():
    model = ut.RunningZScore().fit(pd.DataFrame({"a": [0.0, 4.0]}))
    assert model.score(pd.DataFrame({"a": [8.0]})).tolist() == [3.0]


def test_an_alert_on_the_row_after_an_event_does_not_detect_it():
    out = ut.evaluate(finished([0, 1, 0, 1, 1]), np.array([0, 0, 1, 0, 0, 1, 1]))
    assert (out["events"], out["events_detected"], out["median_delay_rows"]) == (2, 1, 0.0)


def test_the_requested_fractions_shape_the_first_fit_and_every_refit(spied, tmp_path):
    x, times = series()
    path = tmp_path / "run.jsonl"
    kw = {"mode": "micro_batch", "adaptation": "periodic", "batch_size": 20, "retrain_every": 20}
    out = ut.run(x, times, make()[0], fractions=(0.5, 0.3, 0.2), checkpoint=path, **kw)
    assert out["future_start"] == 160 and out["complete"]
    assert [b["model"] for b in records(path)[1:]] == [[0, 100, 160], [20, 120, 180]]
