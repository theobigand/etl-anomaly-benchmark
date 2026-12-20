"""Window definitions and the real-log study on a small constructed log."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from tools import event_window_real_study as ew


def log(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "case": np.sort(rng.integers(0, 600, n)),
            "activity": rng.integers(0, 5, n),
            "time": np.cumsum(rng.exponential(1.0, n)),
            "resource": rng.integers(0, 4, n),
        }
    )


def test_count_windows_have_the_requested_size_and_are_capped():
    windows = ew.cut(log(), "count_500")
    assert [len(w) for w in windows] == [500] * 12
    assert len(ew.cut(log(n=400 * 200 + 50), "count_200")) == ew.MAX_WINDOWS


def test_time_windows_have_equal_spans_and_cover_the_log():
    windows = ew.cut(log(), "time_1000")
    assert 4 <= len(windows) <= 8 and sum(map(len, windows)) == 6000


def test_adaptive_windows_stay_between_half_and_twice_the_size_except_the_last():
    windows = ew.cut(log(), "adaptive_1000")
    sizes = [len(w) for w in windows]
    assert all(500 <= s <= 2000 for s in sizes) and sum(sizes) <= 6000
    with pytest.raises(ValueError):
        ew.cut(log(), "bogus_10")


def test_run_returns_every_detector_and_the_shuffle_changes_the_order_only():
    windows = ew.cut(log(n=12000), "count_200")
    natural, shuffled = ew.run(windows, 0, False), ew.run(windows, 0, True)
    assert set(natural) == set(ew.ewp.DETECTORS) == set(shuffled)
    assert all(0.0 <= v["false_alert_rate"] <= 1.0 for v in natural.values())
    assert ew.run(windows, 0, False)["knn"] == natural["knn"]
    assert natural["knn"] != shuffled["knn"]


def test_load_log_reads_both_schemas(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    pd.DataFrame(
        {
            "case_id": [1, 1],
            "time": ["2020-01-01 00:00:00+00:00", "2020-01-01 00:01:00+00:00"],
            "activity": ["x", "y"],
            "resource": ["r", "r"],
        }
    ).to_csv(tmp_path / "a" / "events.csv", index=False)
    pd.DataFrame(
        {
            "case": [1, 1],
            "activity": ["x", "y"],
            "timestamp": ["2020-01-01 00:00:00", "2020-01-01 00:00:30"],
            "type": ["t", "u"],
        }
    ).to_csv(tmp_path / "b" / "events.csv", index=False)
    assert ew.load_log(tmp_path, "a")["time"].tolist() == [0.0, 60.0]
    assert ew.load_log(tmp_path, "b")["resource"].tolist() == ["t", "u"]


def test_the_run_is_refused_without_an_authorization_covering_the_logs(tmp_path, monkeypatch):
    auth = tmp_path / "authorization.json"
    auth.write_text('{"protocol": "P-SEQ", "unit": "event_sequence", "groups": ["other"]}')
    monkeypatch.setattr(
        "sys.argv",
        [
            "x",
            "--views",
            str(tmp_path),
            "--authorization",
            str(auth),
            "--out",
            str(tmp_path / "o"),
            "--groups",
            "4tu_sepsis",
        ],
    )
    with pytest.raises(PermissionError):
        ew.main()


def test_a_definition_with_a_nearly_empty_window_is_skipped_and_listed(tmp_path, monkeypatch):
    monkeypatch.setattr(ew, "load_log", lambda views, group: log(n=3000))
    monkeypatch.setattr(ew, "DEFINITIONS", ("count_200",))
    monkeypatch.setattr(ew, "cut", lambda frame, definition: [frame.iloc[:5]] * 40)
    out = ew.study(tmp_path, 1, ("g",))
    assert out["runs"] == []
    assert out["skipped"] == [
        {"group": "g", "definition": "count_200", "windows": 40, "smallest_window": 5}
    ]
