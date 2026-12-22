import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import temporal_pilot_grid as grid  # noqa: E402


def test_only_the_running_z_score_has_an_incremental_arm():
    assert sum(len(grid.arms(d)) for d in grid.DETECTORS) == 17
    assert ("micro_batch", "incremental") in grid.arms("running_zscore")
    assert ("micro_batch", "incremental") not in grid.arms("knn")


def test_a_run_reports_drift_metrics_and_a_failure_stays_listed():
    done = grid.run_one("abrupt", 1, "running_zscore", "micro_batch", "incremental")
    assert done["status"] == "completed" and done["metrics"]["drift"]["delay_rows"] is not None
    failed = grid.run_one("abrupt", 1, "zscore", "micro_batch", "incremental")
    assert failed["status"] == "failed" and "partial_fit" in failed["error"]
