"""Exact labels, loading, registered arms and the command line."""

import json
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import unit_telemetry as tm


def test_the_window_edges_and_several_windows():
    times = 1000 + 300 * np.arange(8)

    def stamp(seconds, zone):
        return str(pd.Timestamp(seconds, unit="s", tz="UTC").tz_convert(zone))

    windows = pd.DataFrame(
        {
            # starts on the end of interval 1, ends on the first second of interval 3
            "anomaly_start": [stamp(1600, "UTC"), stamp(2799, "Etc/GMT-1")],
            "anomaly_end": [stamp(1900, "UTC"), stamp(2800, "Etc/GMT-2")],
        }
    )
    found = tm.labels_of(times, windows)
    assert found.dtype == bool
    assert np.flatnonzero(found).tolist() == [2, 3, 5, 6]


def write(tmp_path, stamps, **columns):
    frame = pd.DataFrame({tm.TIME: np.asarray(stamps, dtype="int32"), **columns})
    frame.to_parquet(tmp_path / "pivoted_data_all.parquet", index=False)
    start = str(pd.Timestamp(int(stamps[-1]), unit="s", tz="UTC"))
    pd.DataFrame({"anomaly_start": [start], "anomaly_end": [start]}).to_csv(
        tmp_path / "anomaly_windows.csv", index=False
    )


def test_loading_orders_columns_and_reads_the_first_half(tmp_path):
    step = np.arange(200)
    write(
        tmp_path,
        1000 + step,
        b=np.where(step % 2, step, np.nan),
        a=step.astype("int64"),
        second=np.where(step < 100, np.nan, step),  # unseen in the first half
        first=np.where(step < 99, np.nan, step % 2),  # constant there
        mid=np.where((step >= 66) & (step < 100), step, np.nan),  # seen only late in the half
    )
    x, times, y = tm.load(tmp_path)
    assert list(x.columns) == ["a", "b", "mid"] and x.dtypes.tolist() == [np.float64] * 3
    assert x.index.equals(pd.RangeIndex(200))
    assert times.iloc[0] == pd.Timestamp("1970-01-01 00:16:40", tz="UTC")
    assert y.tolist() == [True] * 200
    assert list(tm.load(tmp_path, count=1)[0].columns) == ["a"]


@pytest.mark.parametrize("bad", [5, 4])
def test_repeated_or_reversed_intervals_are_refused(tmp_path, bad):
    stamps = np.arange(200)
    stamps[6] = bad
    write(tmp_path, stamps, a=np.arange(200.0))
    with pytest.raises(ValueError) as found:
        tm.load(tmp_path)
    assert str(found.value) == "the intervals are not strictly increasing"


def test_every_registered_arm():
    def arm(detector, seed, split, mode, adaptation):
        return {
            "detector": detector,
            "seed": seed,
            "split": split,
            "mode": mode,
            "adaptation": adaptation,
        }

    seeds = (20261229, 20261230, 20261231)
    expected = []
    for detector, owned in [
        ("zscore", seeds[:1]),
        ("iqr", seeds[:1]),
        ("iforest", seeds),
        ("knn", seeds[:1]),
        ("autoencoder", seeds),
    ]:
        for seed in owned:
            expected += [
                arm(detector, seed, split, "batch", "frozen")
                for split in ("registered", "early", "late", "random")
            ]
            expected += [
                arm(detector, seed, "registered", "micro_batch", adaptation)
                for adaptation in ("frozen", "periodic", "drift")
            ]
    expected += [
        arm("running_zscore", seeds[0], "registered", "micro_batch", adaptation)
        for adaptation in ("frozen", "incremental")
    ]
    assert tm.arms() == expected
    assert tm.arm_id(expected[0]) == "zscore-20261229-registered-batch-frozen"


def test_an_arm_passes_its_settings_to_the_run(monkeypatch):
    seen = []
    result = {
        "cost": "c",
        "blocks": 3,
        "failed_blocks": 1,
        "refits": 2,
        "drift_alarms": [4, 5],
        "scores": np.zeros(3),
        "future_start": 2,
        "alerts": "a",
    }
    monkeypatch.setattr(tm.ut, "run", lambda *a, **k: seen.append((a, k)) or result)
    monkeypatch.setattr(tm.ut, "evaluate", lambda r, y: (r is result, y.tolist()))
    monkeypatch.setattr(tm.ut, "random_baseline", lambda *a, **k: (a, k))
    y = np.array([1, 0, 1, 0, 1])
    arm = {"split": "late", "mode": "m", "adaptation": "d", "seed": 9}
    out = tm.run_arm("x", "t", y, arm, "make", "path")
    assert seen == [
        (
            ("x", "t", "make"),
            {
                "mode": "m",
                "adaptation": "d",
                "batch_size": 288,
                "retrain_every": 2016,
                "drift_window": 288,
                "fractions": (0.7, 0.15, 0.15),
                "seed": 9,
                "checkpoint": "path",
            },
        )
    ]
    assert out.pop("scores") is result["scores"]
    assert out == {
        "arm": arm,
        "metrics": (True, y.tolist()),
        "cost": "c",
        "blocks": 3,
        "failed_blocks": 1,
        "refits": 2,
        "drift_alarms": 2,
        "future_rows": 3,
        "future_positives": 2,
        "alerts": "a",
    }
    shuffled = {**arm, "split": "random"}
    assert tm.run_arm("x", "t", "y", shuffled, "make") == {
        "arm": shuffled,
        "metrics": (("x", "y", "make"), {"seed": 9}),
    }


def test_the_detector_of_an_arm(monkeypatch):
    fake = SimpleNamespace(make_detector=lambda name, seed: (name, seed))
    monkeypatch.setitem(sys.modules, "unit_executor", fake)
    assert tm.make_for("knn", 3) == ("knn", 3)
    assert tm.make_for("running_zscore", 3) is tm.ut.RunningZScore


ARGS = ["--data", "data", "--evidence", "evidence", "--output", "output"]


@pytest.mark.parametrize("skipped", [0, 2, 4])
def test_every_directory_is_required(skipped, capsys):
    with pytest.raises(SystemExit):
        tm.main(ARGS[:skipped] + ARGS[skipped + 2 :])
    assert f"required: {ARGS[skipped]}" in capsys.readouterr().err


def test_the_help_states_the_purpose(capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "300")
    with pytest.raises(SystemExit):
        tm.main(["--help"])
    assert f"\n\n{tm.__doc__.splitlines()[0]}\n\n" in capsys.readouterr().out


def test_a_run_writes_every_arm_and_resumes(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    step = np.arange(600)  # the registered drift window is one day of 288 rows
    write(data, 1000 + step, a=np.sin(step), b=np.cos(step))
    calls, printed = [], []
    monkeypatch.setattr(
        tm.pe, "check_unit_authorization", lambda *a, **k: calls.append(("authorize", a, k))
    )
    monkeypatch.setattr(tm, "verify_files", lambda path: calls.append(("verify", path)))
    monkeypatch.setattr(tm, "print", lambda *a, **k: printed.append((a, k)), raising=False)
    base = {"seed": 1, "split": "registered", "mode": "batch", "adaptation": "frozen"}
    kept = {**base, "detector": "kept"}
    good = {**base, "detector": "good"}
    other = {**base, "detector": "other", "split": "random"}
    broken = {**base, "detector": "broken"}
    monkeypatch.setattr(tm, "arms", lambda: [kept, good, other, broken])

    def make_for(name, seed):
        assert seed == 1
        if name == "broken":
            raise RuntimeError("no detector")
        return tm.ut.RunningZScore

    monkeypatch.setattr(tm, "make_for", make_for)
    output = tmp_path / "out" / "deeper"
    argv = ["--data", str(data), "--evidence", str(tmp_path), "--output", str(output)]
    output.mkdir(parents=True)
    (output / f"{tm.arm_id(kept)}.json").write_text("kept")
    assert tm.main(argv) == 0
    assert calls == [
        (
            "authorize",
            (tmp_path / "authorization.json", "P-TS", ["ibm_cloud_console_v1.0"]),
            {"purpose": "descriptive"},
        ),
        ("verify", data),
    ]
    assert (output / "columns.json").read_text() == '["a", "b"]\n'
    assert (output / f"{tm.arm_id(kept)}.json").read_text() == "kept"
    names = [tm.arm_id(a) for a in (good, other, broken)]
    assert printed == [
        ((names[0], "completed"), {"flush": True}),
        ((names[1], "completed"), {"flush": True}),
        ((names[2], "failed"), {"flush": True}),
    ]
    x, times, y = tm.load(data)
    expected = tm.run_arm(x, times, y, good, tm.ut.RunningZScore)
    scores, alerts = expected.pop("scores"), expected.pop("alerts")
    csv = pd.DataFrame({"score": scores, "alert": alerts}).to_csv(index=False)
    assert (output / f"{names[0]}.scores.csv").read_text() == csv
    assert csv.startswith("score,alert\n")
    text = (output / f"{names[0]}.json").read_text()
    found = json.loads(text)
    assert text == json.dumps(found, indent=1, sort_keys=True) + "\n"
    cost = found.pop("cost")
    expected.pop("cost")
    assert set(cost) == {
        "initial_fit_seconds",
        "refit_seconds",
        "score_seconds",
        "rows_per_second",
        "latency_ms_p50",
        "latency_ms_p99",
        "peak_memory_mb",
    }
    assert found == json.loads(json.dumps({**expected, "status": "completed"}))
    assert json.loads((output / f"{names[1]}.json").read_text())["status"] == "completed"
    assert not (output / f"{names[1]}.scores.csv").exists()
    failed = {"arm": broken, "status": "failed", "error": "RuntimeError: no detector"}
    assert (output / f"{names[2]}.json").read_text() == json.dumps(
        failed, indent=1, sort_keys=True
    ) + "\n"
    printed.clear()
    assert tm.main(argv) == 0 and printed == []


def test_the_output_directory_and_its_parents_are_created(tmp_path, monkeypatch):
    write(tmp_path, np.arange(200), a=np.arange(200.0))
    monkeypatch.setattr(tm.pe, "check_unit_authorization", lambda *a, **k: None)
    monkeypatch.setattr(tm, "verify_files", lambda path: None)
    monkeypatch.setattr(tm, "arms", list)
    output = tmp_path / "out" / "deeper"
    argv = ["--data", str(tmp_path), "--evidence", "e", "--output", str(output)]
    assert tm.main(argv) == 0
    assert (output / "columns.json").read_text() == '["a"]\n'
