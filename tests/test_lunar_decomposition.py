"""LUNAR ceiling and floor decomposition on constructed run folders."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import lunar_decomposition as ld  # noqa: E402


def make(root: Path, name, detector, group, recall, max_recall, scores, truth, seed=1):
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "result.json").write_text(
        json.dumps({"recall_at_k": recall, "max_recall": max_recall, "k": 2, "positives": 2})
    )
    (folder / "config.json").write_text(
        json.dumps({"detector": detector, "groups": [group], "seed": seed})
    )
    rows = "unit,score\n" + "".join(f"u{i},{s}\n" for i, s in enumerate(scores))
    (folder / "scores.csv").write_text(rows)
    (folder / "ground_truth.json").write_text(json.dumps({"truth": [f"u{i}" for i in truth]}))


def test_ceiling_floor_and_the_reading_of_a_floor(tmp_path):
    make(tmp_path, "a", "lunar", "g1", 1.0, 1.0, [9, 8, 1, 0], [0, 1])  # ceiling
    make(tmp_path, "b", "lunar", "g2", 0.0, 1.0, [0, 1, 8, 9], [0, 1])  # floor, faults rank last
    make(tmp_path, "c", "lunar", "g3", 0.5, 1.0, [9, 1, 8, 0], [0, 2])  # between
    make(tmp_path, "d", "knn", "g1", 1.0, 1.0, [9, 8, 1, 0], [0, 1])
    make(tmp_path, "e", "knn", "g2", 0.0, 1.0, [0, 1, 8, 9], [0, 1])
    out = ld.decompose(ld.load([tmp_path]))
    assert out["positions"] == {"ceiling": 1, "floor": 1, "between": 1}
    assert out["floor_runs"]["near_chance"] == 1 and out["floor_runs"]["ranks_well"] == 0
    assert out["ceiling_runs"]["auc_median"] == 1.0
    assert out["paired_with_knn"]["pairs"] == 2 and out["paired_with_knn"]["same_position"] == 2
    assert set(out["by_table"]) == {"g1", "g2", "g3"}
