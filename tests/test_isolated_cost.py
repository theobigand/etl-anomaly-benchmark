"""The isolated cost campaign: schedule, quietness rule, flags and summaries (no benchmark data)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import isolated_cost as ic  # noqa: E402
import isolated_cost_analysis as ica  # noqa: E402
import isolated_cost_spec as ics  # noqa: E402

SPEC = ics.build()


def record(cell="a", rep=1, warmup=False, status="ok", end=2.0, fit=1.0, before=1.0, after=1.0):
    measurement = {
        "seconds": {"preprocessing": 0.5, "fit": fit, "score": 0.1, "end_to_end": end},
        "score_ms_per_1000_units": 3.0,
        "rss_mb": {"peak": 500.0, "after_load": 400.0},
        "train_rows": 1000,
        "fit_rows": 1000,
        "recall_at_k": 0.5,
    }
    return {
        "table": "t",
        "cell": cell,
        "rep": rep,
        "warmup": warmup,
        "status": status,
        "measurement": measurement,
        "probe_before": before,
        "probe_after": after,
        "load1_after": 1.0,
    }


def test_the_schedule_has_one_discarded_warm_up_per_table_and_cell_and_is_seeded():
    rows = ic.tasks(SPEC)
    assert rows == ic.tasks(SPEC)
    cells = {(r["table"], r["cell"]) for r in rows}
    assert sum(r["warmup"] for r in rows) == len(cells)
    for key in cells:
        mine = [r for r in rows if (r["table"], r["cell"]) == key]
        assert [r["warmup"] for r in sorted(mine, key=lambda r: r["order"])][0] is True
    assert [r["order"] for r in rows] == list(range(len(rows)))
    assert len({r["id"] for r in rows}) == len(rows)
    assert [r["cell"] for r in rows] != sorted(r["cell"] for r in rows)  # randomised order


def test_repetitions_follow_the_cell_and_size_limits():
    rows = ic.tasks(SPEC)
    count = lambda cell, table: sum(r["cell"] == cell and r["table"] == table for r in rows)  # noqa: E731
    assert count("zscore", "openml_47059") == 6 and count("lunar", "openml_47059") == 4
    assert count("lunar", "openml_46340") == 0 and count("lunar_cap5000", "openml_46340") == 4
    assert count("knn_tuned", "openml_46340") == 0 and count("knn_tuned", "openml_574") == 6


def test_the_machine_is_quiet_only_below_every_limit():
    state = {"load5": 4.9, "free_memory_gb": 8.0, "free_disk_gb": 100.0}
    assert ic.quiet(state, 10, 0.5, 4.0, 20.0)
    assert not ic.quiet({**state, "load5": 5.1}, 10, 0.5, 4.0, 20.0)
    assert not ic.quiet({**state, "free_memory_gb": 3.9}, 10, 0.5, 4.0, 20.0)
    assert not ic.quiet({**state, "free_disk_gb": 19.0}, 10, 0.5, 4.0, 20.0)


def test_quartiles_interpolate():
    assert ica.quartiles([1.0, 2.0, 3.0, 4.0, 5.0]) == (3.0, 2.0, 4.0)
    assert ica.quartiles([2.0, 4.0]) == (3.0, 2.5, 3.5)


def test_a_drifting_calibration_probe_or_a_busy_machine_flags_the_run():
    assert not ica.unstable(record(), SPEC)
    assert ica.unstable(record(before=1.0, after=1.16), SPEC)
    assert ica.unstable(record(before=1.0, after=0.8), SPEC)
    busy = {**record(), "load1_after": 5.1}
    assert ica.unstable(busy, SPEC)


def test_cell_summary_drops_warm_ups_counts_failures_and_flags_a_wide_spread():
    runs = [record(rep=0, warmup=True, end=99.0)]
    runs += [record(rep=i, end=e) for i, e in enumerate([1.0, 1.0, 1.0, 3.0, 3.0], 1)]
    runs += [record(rep=6, status="timeout"), record(rep=7, status="failed")]
    summary = ica.cell_summary(runs, SPEC)
    assert summary["planned"] == 7 and summary["ok"] == 5
    assert summary["timeouts"] == 1 and summary["failures"] == 1
    assert summary["end_to_end"]["median"] == 1.0 and summary["flag"] == "unstable"
    assert summary["rss_increase_mb"]["median"] == 100.0


def test_ratios_use_the_tables_where_both_cells_exist_and_report_their_range():
    cells = {
        "t1": {"a": {"fit": {"median": 2.0}}, "b": {"fit": {"median": 4.0}}},
        "t2": {"a": {"fit": {"median": 3.0}}, "b": {"fit": {"median": 3.0}}},
        "t3": {"a": {"fit": {"median": 1.0}}},
    }
    out = ica.ratios(cells, "a", "b", "fit")
    assert out["tables"] == 2 and out["min"] == 0.5 and out["max"] == 1.0 and out["median"] == 0.75
    assert ica.ratios(cells, "a", "missing", "fit") == {"tables": 0}


def test_analyse_groups_by_table_and_cell_and_counts_every_status():
    records = [record(rep=0, warmup=True)] + [record(rep=i) for i in (1, 2, 3)]
    report = ica.analyse(records, SPEC)
    assert report["runs_recorded"] == 4 and report["runs_ok"] == 4
    assert report["cells"]["t"]["a"]["ok"] == 3
    json.dumps(report)


def test_the_specification_is_self_consistent():
    ids = [c["id"] for c in SPEC["cells"]]
    assert len(ids) == len(set(ids))
    assert SPEC["limits"]["load5_per_core"] == 0.5 and SPEC["repetitions"] == 5
    assert all(t["train_rows"] > 5000 for t in SPEC["tables"])


def test_the_serving_profile_reports_latency_and_throughput_by_batch_size():
    import sys
    from pathlib import Path

    import pandas as pd

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools import isolated_cost_worker as worker

    seen = []
    out = worker.serving_profile(
        lambda part: seen.append(len(part)), pd.DataFrame({"a": range(50)})
    )
    assert set(out["batches"]) == {"1", "10"} and out["calls"] == worker.LATENCY_CALLS
    assert seen == [1] * worker.LATENCY_CALLS + [10] * worker.LATENCY_CALLS
    for row in out["batches"].values():
        assert 0 <= row["median_ms"] <= row["p95_ms"]


def test_the_cost_worker_refuses_to_run_with_instrumentation_on(monkeypatch, capsys):
    import pytest

    from tools import isolated_cost_worker as worker

    monkeypatch.setenv("ETLB_EVENTS", "events.jsonl")
    monkeypatch.setattr(sys, "argv", ["worker", "--detector", "rule_baseline", "--synthetic"])
    with pytest.raises(SystemExit):
        worker.main()
    assert "instrumentation off" in capsys.readouterr().err


def test_the_second_campaign_adds_serving_seeded_cells_and_overheads_on_their_tables_only():
    spec = ics.build_2026_12_24()
    rows = ic.tasks(spec)
    by_cell: dict[str, set] = {}
    for row in rows:
        by_cell.setdefault(row["cell"], set()).add(row["table"])
    assert by_cell["calibration_overhead"] == {"openml_47059"}
    assert by_cell["hybrid_overhead"] == {"seoul_bike"}
    assert all("seoul_bike" not in v for k, v in by_cell.items() if k != "hybrid_overhead")
    assert "deep_svdd" in by_cell and "deep_svdd_seeded" in by_cell
    latency = {c["id"] for c in spec["cells"] if c.get("latency")}
    assert "knn" in latency and "knn_tuned" not in latency and "autoencoder_lean" not in latency
    assert spec["limits"] == SPEC["limits"] and spec["order_seed"] == SPEC["order_seed"]


def test_memory_serving_and_overhead_cells_are_summarised():
    run = record()
    run["measurement"]["footprint_mib"] = {
        "baseline": 100.0,
        "end_to_end_peak": 180.0,
        "end": 150.0,
        "phases": {"fit": {"start": 120.0, "peak": 170.0, "end": 130.0, "peak_above_start": 50.0}},
    }
    run["measurement"]["serving"] = {
        "batches": {"1": {"median_ms": 2.0, "p95_ms": 3.0, "rows_per_second": 500.0}}
    }
    found = ica.cell_summary([run], SPEC)
    assert found["footprint_mib"]["end_to_end_above_baseline"]["median"] == 80.0
    assert found["footprint_mib"]["fit_peak_above_start"]["median"] == 50.0
    assert found["serving"]["1"]["p95_ms"]["median"] == 3.0
    over = record()
    over["measurement"] = {"seconds": {"fixed": 0.1, "rolling7": 0.4}}
    found = ica.cell_summary([over], SPEC)
    assert found["overhead_unit"] == "seconds" and found["overhead"]["rolling7"]["median"] == 0.4
    over["measurement"] = {"median_ms_per_load": {"profile": 4.0}}
    assert ica.cell_summary([over], SPEC)["overhead_unit"] == "ms per load"
