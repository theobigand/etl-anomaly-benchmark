"""A stored run counts as rounding noise from its largest score, never from its recall."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import pca_degeneracy as pdg  # noqa: E402


def stored(store: Path, name: str, scores: list[float], detector: str = "pca") -> None:
    run = store / "study" / name
    run.mkdir(parents=True)
    config = {"detector": detector, "protocol": "P-TAB", "groups": ["g"]}
    (run / "config.json").write_text(json.dumps(config))
    (run / "scores.csv").write_text("unit,score\n" + "".join(f"u,{s}\n" for s in scores))
    result = {"recall_at_k": 1.0, "k": 1, "partitions": {"test_units": 10}}
    (run / "result.json").write_text(json.dumps(result))


def test_only_runs_with_no_score_above_rounding_are_noise(tmp_path):
    stored(tmp_path, "exact", [1e-31, 3e-25])
    stored(tmp_path, "signal", [1e-31, 4e-4])
    stored(tmp_path, "other", [1e-31], detector="knn")
    found = {r["run"]: r for r in pdg.scan(tmp_path)}
    assert sorted(found) == ["exact", "signal"]
    assert found["exact"]["noise"] and not found["signal"]["noise"]
    assert found["exact"]["recall_at_k"] == 1.0 and found["exact"]["chance"] == 0.1


def test_noise_runs_are_dropped_by_the_first_sixteen_characters_of_their_digest():
    runs = [{"config_sha256": "a" * 64}, {"config_sha256": "b" * 64}]
    assert pdg.without(runs, {"a" * 16}) == runs[1:]
