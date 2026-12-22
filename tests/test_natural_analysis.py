import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import natural_analysis as na  # noqa: E402


def test_ranking_is_read_against_the_positive_share_and_budgets_cut_the_top():
    label = np.array([True, False, False, False])
    score = np.array([4.0, 3.0, 2.0, 1.0])
    out = na.ranking(label, score)
    assert out == {"average_precision": 1.0, "lift": 4.0, "auroc": 1.0}
    assert na.ranking(np.zeros(4, dtype=bool), score) is None
    assert na.at_budget(label, score, 0.5) == {"recall": 1.0, "precision": 0.5}
    flat = na.block_interval(label, [score, score], block=2)
    assert flat["auroc"]["mean"] == 1.0 and flat["lift"]["lo95"] >= 1.0
    assert na.block_interval(np.zeros(4, dtype=bool), [score]) == {}


def arm(series, unit, detector, representation, split, auroc, status="completed"):
    return {
        "series": series,
        "unit": unit,
        "id": f"{detector}-{representation}-{split}",
        "status": status,
        "arm": {
            "detector": detector,
            "seed": 1,
            "representation": representation,
            "protocol": "batch",
            "adaptation": "frozen",
            "split": split,
        },
        "metrics": {
            "auroc": auroc,
            "average_precision": 0.2,
            "recall": 0.5,
            "false_alert_rate": 0.1,
            "events_detected": 1,
        },
        "future_rows": 10,
        "future_positives": 1,
    }


def test_pairs_and_units_are_formed_within_series(tmp_path):
    (tmp_path / "predist").mkdir()
    for n, unit in enumerate(("u1", "u2", "u3")):
        series = f"{unit}-fault{n}"
        rows = [
            arm(series, unit, "knn", "raw", "primary", 0.5),
            arm(series, unit, "knn", "temporal", "primary", 0.7 + n / 100),
        ]
        (tmp_path / "predist" / f"{series}.jsonl").write_text(
            "\n".join(map(json.dumps, rows)) + "\n"
        )
    report = na.build(tmp_path)
    assert report["arms"] == {"predist": {"planned": 6, "completed": 6}}
    auroc = next(r for r in report["temporal_minus_raw"] if r["metric"] == "auroc")
    assert auroc["units"] == 3 and round(auroc["mean"], 2) == 0.21
    fault = next(r for r in report["predist"] if r["representation"] == "raw")
    assert fault["lift"]["mean"] == 2.0 and fault["events_detected_share"] == 1.0
    assert report["single_series"] == [] and report["streaming"] == []
