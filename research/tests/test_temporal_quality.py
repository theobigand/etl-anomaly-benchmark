import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import temporal_quality as tq  # noqa: E402


def hourly(start, end):
    return pd.Series(pd.date_range(start, end, freq="1h", inclusive="left"))


def test_folds_follow_calendar_months_and_the_two_length_floors():
    times = hourly("2020-02-01", "2020-06-08")
    folds = tq.calendar_folds(times, 1)
    # April is the first month whose threshold month has 28 days of rows before it
    assert [f[0] for f in folds] == ["2020-04", "2020-05", "2020-06"]
    month, fit_end, cal_end, end = folds[0]
    assert times[fit_end] == pd.Timestamp("2020-03-01")
    assert times[cal_end] == pd.Timestamp("2020-04-01") and times[end] == pd.Timestamp("2020-05-01")
    assert folds[-1][3] == len(times)  # June holds exactly seven days
    assert [f[0] for f in tq.calendar_folds(times[:-1], 1)] == ["2020-04", "2020-05"]


def test_a_fit_span_of_exactly_28_days_is_enough():
    times = hourly("2021-02-01", "2021-05-01")  # February 2021 has 28 days
    assert [f[0] for f in tq.calendar_folds(times, 1)] == ["2021-04"]
    assert tq.calendar_folds(times.iloc[1:], 1) == []
    with pytest.raises(ValueError, match="sort"):
        tq.calendar_folds(times.iloc[::-1], 1)


def test_the_residual_is_the_distance_from_the_previous_seven_days_only():
    x = pd.DataFrame({"a": np.r_[np.arange(400.0) % 5, 1000.0]})
    out = tq.residual(x, 1)
    past = x.a[400 - 168 : 400]
    assert out.a[400] == tq.CLIP and out.a[:24].isna().all() and not np.isnan(out.a[24])
    assert out.a[300] == pytest.approx((x.a[300] - x.a[132:300].mean()) / x.a[132:300].std())
    low = tq.residual(pd.DataFrame({"a": np.r_[x.a[:400], -1000.0]}), 1)
    assert low.a[400] == -tq.CLIP and past.std() > 0
    changed = x.copy()
    changed.loc[350:, "a"] = -5.0
    assert out.a[:350].equals(tq.residual(changed, 1).a[:350])
    assert tq.residual(pd.DataFrame({"a": np.ones(60)}), 1).a.isna().all()  # no spread


def test_smoothing_averages_the_current_and_earlier_scores():
    assert tq.smooth(np.array([3.0, 1.0, 5.0, 5.0]), 2).tolist() == [3.0, 2.0, 3.0, 5.0]


def column(centre, code, endpoint, stat):
    return f"{centre}_CLIENT_component1_GET_{code}_{endpoint}_{stat}"


def test_service_signals_sum_counts_and_weight_latency_across_chunks():
    one = pd.DataFrame(
        {
            column("dc1", "200", "e1", "count"): [8.0, np.nan],
            column("dc1", "200", "e1", "avg"): [10.0, np.nan],
            column("dc1", "200", "e1", "max"): [50.0, np.nan],
        }
    )
    two = pd.DataFrame(
        {
            column("dc1", "503", "e2", "count"): [2.0, 4.0],
            column("dc1", "503", "e2", "avg"): [20.0, 30.0],
            column("dc1", "503", "e2", "max"): [40.0, 60.0],
            column("dc1", "-1", "e3", "count"): [0.0, 0.0],
            column("dc2", "404", "e4", "count"): [0.0, 0.0],
            column("dc2", "404", "e4", "min"): [1.0, 1.0],
        }
    )
    out = tq.service_signals([one, two])
    assert out.columns.tolist() == sorted(out.columns)
    assert out["dc1__requests_2xx"].tolist() == [8.0, 0.0]
    assert out["dc1__requests_5xx"].tolist() == [2.0, 4.0]
    assert out["dc1__requests_none"].tolist() == [0.0, 0.0]
    assert out["dc1__latency_mean"].tolist() == [12.0, 30.0]
    assert out["dc1__latency_max"].tolist() == [50.0, 60.0]
    assert out["dc1__error_share"].tolist() == [0.2, 1.0]
    assert out["dc2__requests_4xx"].tolist() == [0.0, 0.0]
    assert out["dc2__error_share"].isna().all() and "dc2__latency_mean" not in out


def test_a_latency_average_without_a_value_carries_no_weight():
    frame = pd.DataFrame(
        {
            column("dc1", "200", "e1", "count"): [5.0],
            column("dc1", "200", "e1", "avg"): [np.nan],
            column("dc1", "200", "e2", "count"): [5.0],
            column("dc1", "200", "e2", "avg"): [7.0],
        }
    )
    assert tq.service_signals([frame])["dc1__latency_mean"].tolist() == [7.0]


def test_the_forecast_scores_the_broken_relation_and_carries_the_last_row():
    rng = np.random.default_rng(0)
    a = rng.normal(size=600)
    frame = pd.DataFrame({"a": a, "b": np.r_[0.0, a[:-1]] + 0.01 * rng.normal(size=600)})
    model = tq.LinearForecast().fit(frame.iloc[:400])
    block = frame.iloc[400:].copy()
    clean = model.score(block)
    block.iloc[50, 1] += 1.0
    assert model.score(block)[50] > 50 > clean[50]
    assert np.array_equal(model.previous, frame.iloc[399].to_numpy())
    constant = tq.LinearForecast().fit(pd.DataFrame({"a": np.ones(5)}))
    assert constant.spread.tolist() == [1.0]
    assert constant.score(pd.DataFrame({"a": [1.0, 3.0]})).tolist() == pytest.approx([0.0, 2.0])
    with pytest.raises(ValueError, match="three rows"):
        tq.LinearForecast().fit(frame.iloc[:2])
    assert tq.LinearForecast().fit(frame.iloc[:3]).weights.shape == (3, 2)


def test_the_forecast_weights_are_pinned():
    model = tq.LinearForecast().fit(pd.DataFrame({"a": [1.0, 2.0, 4.0, 8.0]}))
    # ridge 1 on the slope only: cov / (var + 1) with x = 1, 2, 4
    x, y = np.array([1.0, 2.0, 4.0]), np.array([2.0, 4.0, 8.0])
    slope = ((x - x.mean()) @ (y - y.mean())) / ((x - x.mean()) @ (x - x.mean()) + 1.0)
    assert model.weights.ravel() == pytest.approx([y.mean() - slope * x.mean(), slope])
    error = y - (model.weights[0, 0] + slope * x)
    assert model.spread[0] == pytest.approx(error.std())


def folds(flip=False):
    label = np.zeros(100, bool)
    label[10:20] = True
    other = np.zeros(100, bool)
    other[70] = True
    score = label.astype(float) + np.arange(100) * 1e-4
    return [(-score if flip else score, label), (other.astype(float), other)]


def test_monthly_auroc_weights_months_by_positive_rows_and_skips_one_class_months():
    good = folds()
    assert tq.monthly_auroc(good) == 1.0
    assert tq.monthly_auroc(folds(flip=True)) == pytest.approx(1 / 11)
    none = (np.arange(5.0), np.zeros(5, bool))
    every = (np.arange(5.0), np.ones(5, bool))
    assert tq.monthly_auroc([none, every]) is None
    assert tq.monthly_auroc([*good, none]) == 1.0


def test_the_paired_difference_has_an_interval_and_refuses_other_rows():
    out = tq.auroc_difference(folds(), folds(flip=True), block=5, resamples=50)
    assert out["difference"] == pytest.approx(10 / 11)
    assert 0.0 <= out["lo95"] <= out["hi95"] <= 1.0 and out["hi95"] > 0.9
    assert out == tq.auroc_difference(folds(), folds(flip=True), block=5, resamples=50)
    none = [(np.arange(5.0), np.zeros(5, bool))]
    assert tq.auroc_difference(none, none, block=2) is None
    moved = [(s, np.roll(y, 1)) for s, y in folds()]
    with pytest.raises(ValueError, match="same rows"):
        tq.auroc_difference(folds(), moved, block=5, resamples=2)


def test_the_evaluation_floor_is_seven_days_of_rows_at_any_rate():
    times = pd.Series(pd.date_range("2020-02-01", "2020-04-07 23:00", freq="5min"))
    assert [f[0] for f in tq.calendar_folds(times, 12)] == []
    longer = pd.Series(pd.date_range("2020-02-01", "2020-04-07 23:55", freq="5min"))
    assert [f[0] for f in tq.calendar_folds(longer, 12)] == ["2020-04"]


def test_a_constant_past_gives_no_residual_even_when_the_value_jumps():
    out = tq.residual(pd.DataFrame({"a": np.r_[np.ones(60), 9.0]}), 1)
    assert np.isnan(out.a[60])


def test_a_single_request_and_a_centre_without_server_errors():
    frame = pd.DataFrame(
        {
            column("dc1", "200", "e1", "count"): [1.0],
            column("dc1", "200", "e1", "avg"): [3.0],
            column("dc2", "500", "e2", "count"): [1.0],
        }
    )
    out = tq.service_signals([frame])
    assert out["dc1__error_share"].tolist() == [0.0]
    assert out["dc1__latency_mean"].tolist() == [3.0]
    assert out["dc2__error_share"].tolist() == [1.0]


def test_refusal_messages_are_exact():
    with pytest.raises(ValueError) as caught:
        tq.calendar_folds(hourly("2021-01-01", "2021-05-01").iloc[::-1], 1)
    assert str(caught.value) == "sort the rows by time first"
    with pytest.raises(ValueError) as caught:
        tq.LinearForecast().fit(pd.DataFrame({"a": [1.0]}))
    assert str(caught.value) == "a forecast needs at least three rows"
    moved = [(s, np.roll(y, 1)) for s, y in folds()]
    with pytest.raises(ValueError) as caught:
        tq.auroc_difference(folds(), moved, block=5, resamples=2)
    assert str(caught.value) == "paired scores need the same rows"


def noisy(seed):
    rng = np.random.default_rng(seed)
    label = np.zeros(90, bool)
    label[[3, 4, 5, 40, 41, 77, 88, 89]] = True
    return [(label * 0.8 + rng.normal(size=90), label)]


def test_the_block_resampling_is_pinned():
    out = tq.auroc_difference(noisy(1), noisy(2), block=8, resamples=200)
    assert {k: round(v, 6) for k, v in out.items()} == {
        "difference": -0.153963,
        "lo95": -0.697271,
        "hi95": 0.221875,
    }


def test_one_sided_classes_and_unequal_fold_counts_are_refused_or_empty():
    empty = [(s, np.zeros_like(y)) for s, y in folds()]
    assert tq.auroc_difference(folds(), empty, block=5, resamples=2) is None
    with pytest.raises(ValueError):
        tq.auroc_difference(folds(), folds()[:1], block=5, resamples=2)
