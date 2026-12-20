"""Mechanics of the event-window pilot: windows, faults, profile and one full run."""

import numpy as np

from tools import event_window_pilot as ew


def test_log_is_time_ordered_and_cut_into_equal_windows():
    log = ew.simulate_log(1, 8, windows=10)
    assert log["time"].is_monotonic_increasing and len(ew.cut(log)) == 10
    assert all(len(w) == ew.WINDOW for w in ew.cut(log))


def test_each_fault_changes_the_window_as_defined():
    w = ew.cut(ew.simulate_log(2, 8, windows=6))
    rng = np.random.default_rng(0)
    assert len(ew.inject(w[3], "partial_load", 1, rng, w[:3])) == round(ew.WINDOW * 0.4)
    assert len(ew.inject(w[3], "duplicate_load", 2, rng, w[:3])) == 2 * ew.WINDOW
    assert ew.inject(w[3], "stale_batch", 1, rng, w[:3]).equals(w[0])
    assert ew.inject(w[3], "schema_drop", 0, rng, w[:3])["resource"].isna().all()
    assert ew.inject(w[3], "schema_drop", 2, rng, w[:3])["activity"].isna().all()


def test_profile_reports_volume_missingness_and_unseen_activities():
    w = ew.cut(ew.simulate_log(3, 8, windows=3))[0]
    vocab = sorted(set(w["activity"]))
    p = ew.profile(w, vocab)
    assert (
        p["rows"] == ew.WINDOW
        and abs(sum(v for k, v in p.items() if k.startswith("share_")) - 1) < 1e-9
    )
    assert ew.profile(w.iloc[:0], vocab)["rows"] == 0
    assert ew.profile(w.assign(activity=-1), vocab)["unseen"] == 1.0


def test_run_is_deterministic_and_volume_faults_are_found():
    first, second = ew.run_one(0, 8), ew.run_one(0, 8)
    assert first == second
    assert (
        first["volume_freshness"]["partial_load_2"] is None
        or first["volume_freshness"]["partial_load_2"][0] == 1.0
    )
    assert set(first) == set(ew.DETECTORS)


def test_time_windows_vary_in_size_and_event_windows_do_not():
    log = ew.simulate_log(4, 8, windows=20)
    sizes = [len(w) for w in ew.cut(log, "time")]
    assert len(set(len(w) for w in ew.cut(log, "events"))) == 1
    assert len(set(sizes)) > 5 and sum(sizes) == len(log)


def test_fixed_count_windows_make_the_volume_rule_degenerate():
    cells = ew.run_one(0, 8, "events")["volume_freshness"]
    assert cells["false_alert_rate"] == 0.0
