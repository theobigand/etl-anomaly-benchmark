"""Causal features, labels, eligibility, registered arms, seeds and one resumable series."""

import hashlib
import io
import json
import sys
import zipfile
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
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


def test_temporal_features_match_a_row_by_row_reference():
    times = pd.Series(pd.date_range("2026-01-01 05:30", periods=80, freq="20min"))
    values = np.random.default_rng(1).normal(size=80)
    x = pd.DataFrame({"a": values})
    for per_hour, short in ((1, 2), (3, 3)):
        got = un.temporal_features(x, times, per_hour)
        assert list(got.columns) == [
            "a__value",
            "a__change",
            "a__hour_mean",
            "a__hour_std",
            "a__day_mean",
            "a__from_day_mean",
            "hour_sin",
            "hour_cos",
        ]
        rows = []
        for i, value in enumerate(values):
            hour = values[max(0, i - short + 1) : i + 1]
            day = values[max(0, i - 24 * per_hour + 1) : i + 1]
            angle = 2 * np.pi * (times[i].hour + times[i].minute / 60) / 24
            rows.append(
                [
                    value,
                    value - values[i - 1] if i else np.nan,
                    hour.mean(),
                    hour.std(ddof=1) if len(hour) > 1 else np.nan,
                    day.mean(),
                    value - day.mean(),
                    np.sin(angle),
                    np.cos(angle),
                ]
            )
        np.testing.assert_allclose(got.to_numpy(), rows, atol=1e-9)


def test_label_edges_and_resample_keeps_partly_filled_float_intervals():
    times = pd.Series(pd.date_range("2026-01-01", periods=4, freq="5min"))
    window = [("2026-01-01 00:05", "2026-01-01 00:10")]
    assert un.labels_of(times, window, pd.Timedelta("5min")).tolist() == [False, True, True, False]
    frame = pd.DataFrame(
        {"v": np.array([1, 2], dtype="float32"), "w": [np.nan, 4.0]},
        index=pd.to_datetime(["2026-01-01 00:00", "2026-01-01 00:10"]),
    )
    x, stamps = un.resample(frame, "5min")
    pd.testing.assert_frame_equal(x, pd.DataFrame({"v": [1.0, 2.0], "w": [np.nan, 4.0]}))
    assert stamps.tolist() == list(frame.index)


def test_the_compressor_is_read_from_its_archive_in_five_minute_means(tmp_path):
    (tmp_path / "metropt3").mkdir()
    rows = ["Unnamed: 0,timestamp,p"]
    rows += [f"{i},2020-04-17 23:{50 + i}:00,{i}" for i in range(10)]
    rows += [f"{10 + i},2020-04-18 00:0{i}:00,{10 + i}" for i in range(10)]
    with zipfile.ZipFile(tmp_path / "metropt3" / "metropt3.zip", "w") as archive:
        archive.writestr("MetroPT3(AirCompressor).csv", "\n".join(rows))
    (s,) = un.load_metropt(tmp_path)
    assert (s.dataset, s.name, s.unit, s.rows_per_hour) == (
        "metropt3",
        "compressor",
        "compressor",
        12,
    )
    pd.testing.assert_frame_equal(s.x, pd.DataFrame({"p": [2.0, 7.0, 12.0, 17.0]}))
    assert s.times.tolist() == list(pd.date_range("2020-04-17 23:50", periods=4, freq="5min"))
    assert s.y.tolist() == [False, False, True, True]
    assert s.bounds == {"primary": (1, 2), "second": (1, 2)}


def test_the_console_series_drops_the_time_zone(monkeypatch, tmp_path):
    x = pd.DataFrame({"a": np.arange(10.0)})
    times = pd.Series(pd.date_range("2026-01-01", periods=10, freq="5min", tz="UTC"))
    y = np.zeros(10, dtype=bool)
    calls = []

    def load(path, count):
        calls.append((path, count))
        return x, times, y

    monkeypatch.setitem(sys.modules, "unit_telemetry", SimpleNamespace(load=load))
    (s,) = un.load_ibm(tmp_path)
    assert calls == [(tmp_path / "ibm_cloud_console", 100)]
    assert (s.dataset, s.name, s.unit, s.rows_per_hour) == ("ibm", "console", "console", 12)
    assert s.x is x and s.y is y and s.times.dt.tz is None
    assert s.times[0] == pd.Timestamp("2026-01-01")
    assert s.bounds == {"primary": (6, 8), "second": (3, 5)}


def test_substation_files_become_sorted_hourly_numeric_means(monkeypatch):
    seen = []
    read = pd.read_csv

    def spy(handle, **options):
        seen.append(options)
        return read(handle, **options)

    monkeypatch.setattr(pd, "read_csv", spy)
    text = (
        "timestamp;t;label;gap\n2026-01-01 01:00;5;a;\n"
        "2026-01-01 00:30;3;b;\n2026-01-01 00:00;x;c;\n"
    )
    x, times = un.numeric_hourly(io.BytesIO(text.encode()))
    assert seen == [{"sep": ";", "low_memory": False}]
    pd.testing.assert_frame_equal(x, pd.DataFrame({"t": [3.0, 5.0]}))
    assert times.tolist() == list(pd.date_range("2026-01-01", periods=2, freq="1h"))


def fault(**changes):
    row = {
        "Event ID": 1.0,
        "substation ID": 4.0,
        "Possible anomaly start": "2026-02-01",
        "Possible anomaly end": "2026-02-03",
        "Training start": "2025-01-01",
        "Training end": "2026-02-01",
    }
    return row | changes


def test_events_are_exact_and_each_missing_date_drops_a_fault():
    needed = ["Possible anomaly start", "Possible anomaly end", "Training start", "Training end"]
    faults = pd.DataFrame([fault(**{name: None}) for name in needed] + [fault()])
    faults = pd.concat([faults, pd.DataFrame([fault(**{"Possible anomaly start": "2026-01-31"})])])
    faults = pd.concat([faults, pd.DataFrame([fault(**{"Event ID": 2.0})])])
    normal = {
        "Event ID": 9.0,
        "substation ID": 5.0,
        "Event end": "2026-03-08",
        "Training start": "2025-01-01",
        "Training end": "2026-03-01",
    }
    expected = {
        "kind": "fault",
        "id": 1,
        "substation": 4,
        "train": ("2025-01-01", "2026-02-01"),
        "end": "2026-02-03",
        "windows": [("2026-02-01", "2026-02-03")],
    }
    events = un.predist_events(faults, pd.DataFrame([normal]))
    assert events == [
        expected,
        expected | {"id": 2},
        {
            "kind": "normal",
            "id": 9,
            "substation": 5,
            "train": ("2025-01-01", "2026-03-01"),
            "end": "2026-03-08",
            "windows": [],
        },
    ]
    assert all(type(e["id"]) is int and type(e["substation"]) is int for e in events)


def test_every_eligibility_limit_is_inclusive():
    times = pd.Series(pd.date_range("2026-01-01", periods=1100, freq="1h"))
    x = pd.DataFrame({"a": np.arange(1100.0), "gone": np.nan})

    def found(start=0, train_end=1000, end=1029, windows=(1000, 1004), kind="fault"):
        event = {
            "kind": kind,
            "id": 3,
            "train": (str(times[start]), str(times[train_end])),
            "end": str(times[end]),
            "windows": [(str(times[windows[0]]), str(times[windows[1]]))],
        }
        return un.predist_series(event, x, times, "u")

    s = found()
    assert (s.dataset, s.name, s.unit, s.rows_per_hour) == ("predist", "u-fault3", "u", 1)
    assert s.bounds == {"primary": (750, 1000)} and len(s.x) == len(s.times) == len(s.y) == 1030
    assert s.y.sum() == 5
    later = found(start=10, train_end=1010, end=1050, windows=(1010, 1014))
    assert later.x.index[0] == later.times.index[0] == 0 and later.x["a"].iloc[0] == 10
    assert found(start=1) is None  # 999 training rows
    assert found(end=1028) is None  # 29 evaluation rows
    assert found(windows=(999, 1003)) is None  # four positive rows after training
    assert found(windows=(999, 1003), kind="normal") is not None


def test_substations_of_every_maker_are_read_once_and_ineligible_events_dropped(
    tmp_path, monkeypatch
):
    (tmp_path / "predist").mkdir()
    stamps = pd.date_range("2026-01-01", periods=1100, freq="1h")
    station = "timestamp;t\n" + "".join(f"{t};{i}\n" for i, t in enumerate(stamps))
    faults = (
        "Event ID;substation ID;Possible anomaly start;Possible anomaly end;"
        "Training start;Training end\n"
    )
    head = "Event ID;substation ID;Event end;Training start;Training end\n"
    good = f"{{}};7;{stamps[1099]};{stamps[0]};{stamps[1000]}\n"
    bad = f"8;7;{stamps[1099]};{stamps[500]};{stamps[1000]}\n"
    with zipfile.ZipFile(tmp_path / "predist" / "predist_dataset.zip", "w") as archive:
        for maker in ("maker two", "maker one"):
            archive.writestr(f"{maker}/faults.csv", faults)
            events = head + good.format(1) + bad + good.format(2)
            archive.writestr(f"{maker}/normal_events.csv", events)
            archive.writestr(f"{maker}/operational_data/substation_7.csv", station)
    reads = []
    real = un.numeric_hourly
    monkeypatch.setattr(un, "numeric_hourly", lambda h: reads.append(h.name) or real(h))
    out = un.load_predist(tmp_path)
    assert [(s.name, s.unit) for s in out] == [
        (f"maker{m}-s7-normal{i}", f"maker{m}-s7") for m in ("one", "two") for i in (1, 2)
    ]
    assert reads == [f"maker {m}/operational_data/substation_7.csv" for m in ("one", "two")]
    assert len(out[0].x) == 1100


def test_the_registry_is_exactly_the_declared_grid():
    detectors = ("zscore", "iqr", "iforest", "knn", "autoencoder", "deep_svdd_seeded")
    seeded = ("iforest", "autoencoder", "deep_svdd_seeded")
    for dataset in ("ibm", "metropt3", "predist"):
        splits = ["primary"] if dataset == "predist" else ["primary", "second", "random"]
        expected = [
            f"batch-{d}-{seed}-{r}-{split}-frozen"
            for d in detectors
            for seed in ([20261229, 20261230, 20261231] if d in seeded else [20261229])
            for r in ("raw", "temporal")
            for split in splits
        ]
        if dataset != "predist":
            expected += [
                f"{p}-{d}-20261229-raw-primary-{a}"
                for p in ("micro_batch", "stream")
                for d in ("zscore", "iforest", "knn", "autoencoder", "running_zscore")
                for a in ("frozen", "incremental" if d == "running_zscore" else "periodic")
            ]
        assert [un.arm_id(a) for a in un.arms(dataset)] == expected


def test_constructors_receive_the_seed_only_when_the_detector_draws(monkeypatch):
    class Detector:
        def __init__(self, **options):
            self.options = options

    asked = []
    executor = SimpleNamespace(make_detector=lambda name: asked.append(name) or Detector)
    monkeypatch.setitem(sys.modules, "unit_executor", executor)
    monkeypatch.setitem(sys.modules, "engine_tuning", SimpleNamespace(SeededDeepSVDD=Detector))
    assert un.make_for("running_zscore", 1) is un.ut.RunningZScore
    assert un.make_for("deep_svdd_seeded", 5)().options == {"random_state": 5}
    assert asked == []
    assert un.make_for("knn", 5) is Detector
    assert un.make_for("iforest", 6)().options == {"random_state": 6}
    assert asked == ["knn", "iforest"]


def arm(**changes):
    base = {"representation": "raw", "protocol": "batch", "adaptation": "frozen"}
    return base | {"split": "primary", "seed": 11} | changes


@pytest.mark.parametrize("protocol", ["batch", "micro_batch", "stream"])
def test_an_ordered_arm_passes_the_registered_settings(monkeypatch, protocol):
    s = series(1000)
    s.rows_per_hour = 2
    s.bounds = {"primary": (500, 750), "second": (300, 500)}
    calls = []
    result = {
        "future_start": 961,
        "scores": np.arange(3.0),
        "alerts": np.array([True, False, True]),
        "refits": 2,
        "failed_blocks": 1,
        "drift_alarms": [1, 2, 3],
        "cost": {"c": 1},
    }
    monkeypatch.setattr(un.ut, "run", lambda *a, **k: calls.append((a, k)) or result)
    monkeypatch.setattr(un.ut, "evaluate", lambda r, y: {"seen": (r is result, y is s.y)})
    found = un.run_arm(s, arm(protocol=protocol, adaptation="periodic", split="second"), "make")
    ((args, options),) = calls
    assert args[0] is s.x and args[1] is s.times and args[2] == "make"
    assert options == {
        "mode": protocol,
        "adaptation": "periodic",
        "batch_size": 48,
        "retrain_every": 336,
        "drift_window": 48,
        "fractions": (0.3, 0.2, 0.5),
        "seed": 11,
    }
    assert found.pop("scores") is result["scores"] and found.pop("alerts") is result["alerts"]
    assert found == {
        "metrics": {"seen": (True, True)},
        "future_rows": 3,
        "future_positives": 19,
        "refits": 2,
        "failed_blocks": 1,
        "drift_alarms": 3,
        "cost": {"c": 1},
    }


def test_the_reference_arm_splits_at_random_on_the_primary_shares(monkeypatch):
    s = series(1000)
    calls = []
    monkeypatch.setattr(un.ut, "random_baseline", lambda *a, **k: calls.append((a, k)) or "m")
    wanted = arm(split="random", representation="temporal")
    assert un.run_arm(s, wanted, "make") == {"metrics": "m"}
    ((args, options),) = calls
    pd.testing.assert_frame_equal(args[0], un.temporal_features(s.x, s.times, 1))
    assert args[1] is s.y and args[2] == "make"
    assert options == {"seed": 11, "fractions": (0.5, 0.25, 0.25)}


def test_the_drift_window_is_never_below_the_smallest_block(monkeypatch):
    calls = []

    def run(*args, **options):
        calls.append(options)
        raise RuntimeError

    monkeypatch.setattr(un.ut, "run", run)
    with pytest.raises(RuntimeError):
        un.run_arm(series(), arm(), "make")
    assert calls[0]["batch_size"] == 24 and calls[0]["drift_window"] == un.ut.MIN_BLOCK


def test_only_the_files_of_the_dataset_are_checked_against_their_digest(tmp_path, monkeypatch):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "f").write_bytes(b"data")
    good = hashlib.sha256(b"data").hexdigest()
    monkeypatch.setattr(un, "PINNED", {"b/absent": "0", "a/f": good})
    un.verify_files(tmp_path, "a")
    monkeypatch.setattr(un, "PINNED", {"a/f": "0"})
    with pytest.raises(ValueError) as error:
        un.verify_files(tmp_path, "a")
    assert str(error.value) == "a/f does not match its pinned digest"


def test_records_are_exact_and_a_rerun_completes_only_the_missing_arms(tmp_path, monkeypatch):
    wanted = [arm(detector=d, seed=i) for i, d in enumerate(("one", "two", "bad"))]
    monkeypatch.setattr(un, "arms", lambda dataset: wanted if dataset == "predist" else [])
    monkeypatch.setattr(un, "make_for", lambda name, seed: (name, seed))
    ids = [un.arm_id(a) for a in wanted]
    s = series()
    made = []

    def run_arm(got, a, make):
        assert got is s and make == (a["detector"], a["seed"])
        made.append(a["detector"])
        if a["detector"] == "bad":
            raise KeyError("boom")
        if a["detector"] == "two":
            return {"metrics": 2}
        return {"metrics": 1, "scores": np.array([1.0, 2.0]), "alerts": np.array([True, False])}

    monkeypatch.setattr(un, "run_arm", run_arm)
    out = tmp_path / "deep" / "er"
    s.y[-1] = True
    assert un.run_series(s, out) == 3
    log = out / "s1.jsonl"
    lines = log.read_text().splitlines()
    records = [json.loads(line) for line in lines]
    assert lines == [json.dumps(r, sort_keys=True) for r in records]

    def record(i, **fields):
        return {"id": ids[i], "arm": wanted[i], "series": "s1", "unit": "u1"} | fields

    assert records == [
        record(0, metrics=1, status="completed"),
        record(1, metrics=2, status="completed"),
        record(2, status="failed", error="KeyError: 'boom'"),
    ]
    assert [p.name for p in out.glob("*.npz")] == [f"s1--{ids[0]}.npz"]
    stored = np.load(out / f"s1--{ids[0]}.npz")
    assert sorted(stored.files) == ["alert", "label", "score"]
    assert stored["score"].tolist() == [1.0, 2.0] and stored["alert"].tolist() == [True, False]
    assert stored["label"].tolist() == [False, True]
    log.write_text(lines[0] + "\n")
    made.clear()
    assert un.run_series(s, out) == 2 and made == ["two", "bad"]
    assert len(log.read_text().splitlines()) == 3


def test_main_authorises_verifies_and_runs_its_shard(tmp_path, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(
        un.pe, "check_unit_authorization", lambda *a, **k: calls.append(("auth", a, k))
    )
    monkeypatch.setattr(un, "verify_files", lambda *a: calls.append(("verify", a)))
    loaded = [SimpleNamespace(name=n) for n in "abcde"]
    monkeypatch.setitem(un.LOADERS, "ibm", lambda data: calls.append(("load", data)) or loaded)
    monkeypatch.setattr(un, "run_series", lambda s, out: calls.append(("run", s.name, out)) or 4)
    d, e, o = tmp_path / "d", tmp_path / "e", tmp_path / "o"
    argv = ["--data", str(d), "--evidence", str(e), "--output", str(o), "--dataset", "ibm"]
    assert un.main([*argv, "--shard", "1/2"]) == 0
    assert calls == [
        (
            "auth",
            (e / "authorization.json", "P-TS", ["ibm_cloud_console_v1.0"]),
            {"purpose": "descriptive"},
        ),
        ("verify", (d, "ibm")),
        ("load", d),
        ("run", "b", o / "ibm"),
        ("run", "d", o / "ibm"),
    ]
    assert capsys.readouterr().out == "b 4\nd 4\n"
    assert un.main(argv) == 0
    assert capsys.readouterr().out == "".join(f"{n} 4\n" for n in "abcde")


def test_every_path_and_a_known_dataset_are_required(tmp_path, monkeypatch, capsys):
    def refuse(*a, **k):
        raise PermissionError("not authorised")

    monkeypatch.setattr(un.pe, "check_unit_authorization", refuse)
    pairs = [["--data", "d"], ["--evidence", "e"], ["--output", "o"], ["--dataset", "ibm"]]
    for missing in range(4):
        with pytest.raises(SystemExit):
            un.main([x for i, p in enumerate(pairs) if i != missing for x in p])
    with pytest.raises(SystemExit):
        un.main([*sum(pairs[:3], []), "--dataset", "other"])
    assert "invalid choice: 'other'" in capsys.readouterr().err
    with pytest.raises(PermissionError):
        un.main(sum(pairs, []))
    with pytest.raises(SystemExit):
        un.main(["--help"])
    out = capsys.readouterr().out
    assert un.__doc__.splitlines()[0] in " ".join(out.split())
