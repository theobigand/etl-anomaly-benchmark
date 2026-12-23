import json

import numpy as np
import pandas as pd

from tools import combination_study as cs


def test_measures_at_the_alert_budget():
    label = np.zeros(200, dtype=bool)
    label[:2] = True
    out = cs.measures(label, np.arange(200, 0, -1.0))
    assert out["auroc"] == 1 and out["recall"] == 1 and out["false_alerts"] == 0


def test_a_block_combines_members_and_refuses_disagreeing_truth(tmp_path):
    members = {}
    for k, method in enumerate((*cs.pm.CORE, cs.RULES_METHOD)):
        run = tmp_path / str(k)
        run.mkdir()
        (run / "ground_truth.json").write_text(json.dumps({"truth": ["0"]}))
        pd.DataFrame({"unit": ["0", "1", "2"], "score": [3.0, 2.0, 1.0]}).to_csv(
            run / "scores.csv", index=False
        )
        members[method] = (str(run), 1.0)
    out = cs.block(({"cluster": "c"}, members))
    assert out["found"]["mean_rank"]["auroc"] == 1 and "rule_then_knn" in out["found"]
    assert out["seconds"] == len(cs.pm.CORE)
    (tmp_path / "1" / "ground_truth.json").write_text(json.dumps({"truth": ["1"]}))
    assert "error" in cs.block(({"cluster": "c"}, members))


def test_choices_come_from_other_curators_and_the_bound_from_the_cluster():
    rows = [
        {
            "cluster": c,
            "policy": m,
            "auroc": v,
            "average_precision": v,
            "recall": v,
            "false_alerts": 0.0,
        }
        for c, best in (("x", "knn"), ("y", "lof"))
        for m in cs.pm.CORE
        for v in [0.9 if m == best else 0.5]
    ]
    curator = pd.Series({"x": "a", "y": "b"})
    selected = pd.DataFrame({"choice": ["knn"]}, index=["x"])
    out = cs.add_choices(pd.DataFrame(rows), curator, selected)
    value = out.set_index(["cluster", "policy"])["auroc"]
    assert value["x", "best_fixed_other_curators"] == 0.5  # y prefers lof
    assert value["x", "best_member_with_labels"] == 0.9 and value["x", "selector"] == 0.9
    assert ("y", "selector") not in value.index
