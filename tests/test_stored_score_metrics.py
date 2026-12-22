import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research")]

from tools import stored_score_metrics as sm  # noqa: E402


def test_stored_runs_are_read_and_averaged_by_cell(tmp_path):
    for name, top in (("r1", "a"), ("r2", "d")):
        run = tmp_path / name
        run.mkdir()
        config = {"operator": "shift", "severity": 2.0, "detector": "rule_baseline"}
        (run / "result.json").write_text(
            json.dumps({"config": config, "checks": {"injection_effective": True}})
        )
        (run / "ground_truth.json").write_text(json.dumps({"truth": [top], "alerts": [top]}))
        (run / "scores.csv").write_text("unit,score\na,4\nb,3\nc,2\nd,1\n")
    report = sm.summarise([tmp_path])
    assert report["label_check"] == {"runs": 2, "effectiveness_passed": 2}
    (cell,) = report["cells"]
    assert cell["detector"] == "train_constraints" and cell["auroc"] == 0.5 and cell["runs"] == 2
