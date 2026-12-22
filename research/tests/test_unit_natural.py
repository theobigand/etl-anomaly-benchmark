"""Causal features, labels, eligibility, registered arms, seeds and one resumable series."""

import json

import numpy as np
import pandas as pd
import unit_natural as un


def series(rows=900):
    rng = np.random.default_rng(0)
    times = pd.Series(pd.date_range("2026-01-01", periods=rows, freq="1h"))
    x = pd.DataFrame(rng.normal(size=(rows, 3)), columns=["a", "b", "c"])
    y = np.zeros(rows, dtype=bool)
    y[rows - 40 : rows - 20] = True
    x.loc[y, "a"] += 9
    bounds = {"primary": (rows // 2, 3 * rows // 4)}
    return un.Series("predist", "s1", "u1", x, times, y, bounds, 1)


def test_no_temporal_feature_uses_a_later_row():
    s = series()
    later = s.x.copy()
    later.iloc[500:] = 100.0
    a = un.temporal_features(s.x, s.times, 1)
    b = un.temporal_features(later, s.times, 1)
    pd.testing.assert_frame_equal(a.iloc[:500], b.iloc[:500])
    assert a.shape == (900, 3 * 6 + 2)


def test_labels_overlap_the_window_and_resample_drops_empty_intervals():
    times = pd.Series(pd.date_range("2026-01-01", periods=4, freq="5min"))
    y = un.labels_of(times, [("2026-01-01 00:07", "2026-01-01 00:10")], pd.Timedelta("5min"))
    assert y.tolist() == [False, True, True, False]
    frame = pd.DataFrame(
        {"v": [1.0, 3.0, 8.0]},
        index=pd.to_datetime(["2026-01-01 00:00", "2026-01-01 00:04", "2026-01-01 00:20"]),
    )
    x, stamps = un.resample(frame, "5min")
    assert x["v"].tolist() == [2.0, 8.0] and len(stamps) == 2


def test_an_event_needs_training_rows_evaluation_rows_and_positives():
    times = pd.Series(pd.date_range("2026-01-01", periods=1200, freq="1h"))
    x = pd.DataFrame({"a": np.arange(1200.0), "gone": np.nan})
    event = {
        "kind": "fault",
        "id": 7,
        "train": (str(times[0]), str(times[1100])),
        "end": str(times[1199]),
        "windows": [(str(times[1150]), str(times[1160]))],
    }
    found = un.predist_series(event, x, times, "m-s1")
    assert found.bounds == {"primary": (825, 1100)} and list(found.x.columns) == ["a"]
    assert found.name == "m-s1-fault7" and found.y.sum() == 11
    short = {**event, "train": (str(times[200]), str(times[1100]))}
    assert un.predist_series(short, x, times, "u") is None
    assert un.predist_series({**event, "end": str(times[1110])}, x, times, "u") is None
    few = {**event, "windows": [(str(times[1150]), str(times[1151]))]}
    assert un.predist_series(few, x, times, "u") is None
    assert un.predist_series({**few, "kind": "normal"}, x, times, "u") is not None


def test_only_faults_marked_after_their_training_period_are_events():
    faults = pd.DataFrame(
        {
            "Event ID": [1, 2, 3],
            "substation ID": [4, 4, 4],
            "Possible anomaly start": ["2026-02-02", "2026-01-01", None],
            "Possible anomaly end": ["2026-02-03", "2026-02-03", "2026-02-03"],
            "Training start": ["2025-01-01"] * 3,
            "Training end": ["2026-02-01"] * 3,
        }
    )
    normals = pd.DataFrame(
        {
            "Event ID": [9],
            "substation ID": [5],
            "Event start": ["2026-03-01"],
            "Event end": ["2026-03-08"],
            "Training start": ["2025-01-01"],
            "Training end": ["2026-03-01"],
        }
    )
    events = un.predist_events(faults, normals)
    assert [(e["kind"], e["id"]) for e in events] == [("fault", 1), ("normal", 9)]
    assert events[1]["windows"] == []


def test_registered_arms_are_distinct_and_streaming_is_single_series_only():
    for dataset, count in (("ibm", 92), ("metropt3", 92), ("predist", 24)):
        arms = un.arms(dataset)
        assert len(arms) == len({un.arm_id(a) for a in arms}) == count
    assert {a["protocol"] for a in un.arms("predist")} == {"batch"}
    stream = [a for a in un.arms("ibm") if a["protocol"] == "stream"]
    assert {(a["detector"], a["adaptation"]) for a in stream} >= {("running_zscore", "incremental")}
    assert not [a for a in stream if a["adaptation"] == "incremental" and a["detector"] == "knn"]


def test_the_seed_reaches_the_seeded_detectors():
    s = series()
    for name in ("iforest", "autoencoder"):
        arm = {"representation": "raw", "protocol": "batch", "adaptation": "frozen"}
        arm |= {"split": "primary", "seed": 1}
        a = un.run_arm(s, arm, un.make_for(name, 1))["scores"]
        b = un.run_arm(s, arm, un.make_for(name, 2))["scores"]
        assert not np.allclose(a, b)
        assert np.allclose(a, un.run_arm(s, arm, un.make_for(name, 1))["scores"])


def test_a_series_is_logged_once_per_arm_and_failures_stay_listed(tmp_path, monkeypatch):
    two = [a for a in un.arms("predist") if a["detector"] in ("zscore", "iqr")][:2]
    monkeypatch.setattr(un, "arms", lambda _: two)

    def make(name, seed):
        if name == "iqr":
            raise RuntimeError("boom")
        return un.ut.RunningZScore

    monkeypatch.setattr(un, "make_for", make)
    assert un.run_series(series(), tmp_path) == 2
    assert un.run_series(series(), tmp_path) == 0
    rows = [json.loads(line) for line in (tmp_path / "s1.jsonl").read_text().splitlines()]
    assert [r["status"] for r in rows] == ["completed", "completed"]
    first = rows[0]
    assert first["unit"] == "u1" and first["future_positives"] == 20
    stored = np.load(tmp_path / f"s1--{first['id']}.npz")
    assert len(stored["score"]) == len(stored["label"]) == first["future_rows"] == 225
