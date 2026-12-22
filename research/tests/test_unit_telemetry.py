"""Labels, label-free column choice, registered arms and one run on a synthetic record."""

import hashlib

import numpy as np
import pandas as pd
import pytest
import unit_telemetry as tm
import unit_temporal as ut


def record(tmp_path, rows=1200):
    rng = np.random.default_rng(0)
    stamps = 1_700_000_000 + 300 * np.arange(rows)
    frame = pd.DataFrame({tm.TIME: stamps.astype("int32")})
    frame["full"] = rng.normal(size=rows)
    frame["flat"] = 1.0
    frame["half"] = np.where(np.arange(rows) % 2, np.nan, rng.normal(size=rows))
    frame["late"] = np.where(np.arange(rows) < 900, np.nan, rng.normal(size=rows))
    start = pd.Timestamp(int(stamps[1100]) + 10, unit="s", tz="UTC")
    end = pd.Timestamp(int(stamps[1103]), unit="s", tz="UTC")
    frame.to_parquet(tmp_path / "pivoted_data_all.parquet", index=False)
    pd.DataFrame({"anomaly_start": [str(start)], "anomaly_end": [str(end)]}).to_csv(
        tmp_path / "anomaly_windows.csv", index=False
    )
    return tmp_path, stamps


def test_an_interval_is_positive_when_it_overlaps_a_window(tmp_path):
    data, stamps = record(tmp_path)
    y = tm.labels_of(stamps, pd.read_csv(data / "anomaly_windows.csv"))
    assert np.flatnonzero(y).tolist() == [1100, 1101, 1102, 1103]


def test_columns_are_chosen_from_the_fit_rows_without_labels(tmp_path, monkeypatch):
    data, _ = record(tmp_path)
    monkeypatch.setattr(tm, "COLUMNS_PER_READ", 2)
    x, times, y = tm.load(data, count=5)
    assert list(x.columns) == ["full", "half"]  # flat is constant, late is unseen in the fit block
    assert len(x) == len(times) == len(y) == 1200 and times.is_monotonic_increasing


def test_the_pinned_digests_are_checked(tmp_path, monkeypatch):
    data, _ = record(tmp_path)
    with pytest.raises(ValueError, match="pinned digest"):
        tm.verify_files(data)
    monkeypatch.setattr(
        tm,
        "PINNED",
        {n: hashlib.md5((data / n).read_bytes()).hexdigest() for n in tm.PINNED},
    )
    tm.verify_files(data)


def test_the_registered_arms_are_distinct_and_complete():
    arms = tm.arms()
    assert len(arms) == len({tm.arm_id(a) for a in arms}) == 9 * 7 + 2
    assert {a["split"] for a in arms} == {"registered", "early", "late", "random"}
    assert {a["adaptation"] for a in arms if a["detector"] == "running_zscore"} == {
        "frozen",
        "incremental",
    }


def test_one_arm_reports_metrics_and_the_future_denominators(tmp_path):
    data, _ = record(tmp_path)
    x, times, y = tm.load(data)
    arm = tm.arms()[0]
    out = tm.run_arm(x, times, y, arm, ut.RunningZScore)
    assert out["future_rows"] == 240 and out["future_positives"] == 4
    assert out["metrics"]["events"] == 1 and len(out["scores"]) == 240
    base = tm.run_arm(x, times, y, {**arm, "split": "random"}, ut.RunningZScore)
    assert "scores" not in base and "false_alert_rate" in base["metrics"]
