import json
from types import SimpleNamespace

import numpy as np

from tools import calibration_study as cs


def test_weekly_shares_and_returns():
    alerts = np.array([1, 0, 1, 1, 0, 0, 1, 1], dtype=bool)
    label = np.zeros(8, dtype=bool)
    assert cs.weekly(alerts, label, 2) == [0.5, 1.0, 0.0, 1.0]
    assert cs.weeks_to_return([0.5, 1.0, 0.0, 1.0]) == [2, None]


def test_block_difference_is_the_mean_gap_on_the_chosen_rows():
    a, b = np.ones(100, dtype=bool), np.zeros(100, dtype=bool)
    assert cs.block_difference(a, b, ~b, 10) == {"mean": 1.0, "lo95": 1.0, "hi95": 1.0}
    assert cs.block_difference(a, b, b, 10) == {}


def test_stored_arms_are_recalibrated_without_refitting(tmp_path):
    rng = np.random.default_rng(0)
    for dataset in ("ibm", "predist"):
        folder = tmp_path / dataset
        folder.mkdir()
        entries = []
        for series in ("a-fault1", "b-fault2", "c-fault3"):
            score = rng.normal(size=900)
            label = np.arange(900) % 90 == 0
            arm = {
                "protocol": "batch",
                "adaptation": "frozen",
                "split": "primary",
                "detector": "knn",
                "representation": "raw",
                "seed": 1,
            }
            entries.append(
                {"status": "completed", "arm": arm, "series": series, "unit": series, "id": "x"}
            )
            np.savez(folder / f"{series}--x.npz", score=score, alert=score > 2.3, label=label)
        (folder / "s.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries))
    table = cs.collect(tmp_path)
    assert len(table) == 6 * len(cs.METHODS)
    out = cs.summarise(table)
    assert {r["method"] for r in out["single_series"]} == set(cs.METHODS)
    assert out["predist"][0]["recall"]["units"] == 3
    assert json.dumps(out, default=float)


def test_calibration_blocks_report_size_and_labelled_share():
    series = SimpleNamespace(
        dataset="d", name="s", bounds={"primary": (2, 6)}, y=np.array([0, 0, 1, 0, 0, 0, 1], bool)
    )
    assert cs.calibration_blocks([series]) == [
        {"dataset": "d", "series": "s", "split": "primary", "rows": 4, "positive_share": 0.25}
    ]
