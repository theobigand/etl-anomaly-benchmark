"""The arms differ only by the relation columns."""

from tools import ons_ablation_study as study


def test_semantic_free_drops_only_the_quarter_gap():
    assert set(study.ARMS["with_quarters"]) - set(study.ARMS["semantic_free"]) == {"quarters"}
    for name, columns in study.ARMS.items():
        assert len(columns) == len(set(columns)), name
    means = {
        f"{arm}/{m}": {"auc": 0.5, "recall": 0.0, "false_alerts": 0.0}
        for arm in study.ARMS
        for m in (study.det.RULES | study.det.CLASSICAL)
    }
    got = study.summarise([{"key": "a", "results": means}])
    assert got["auc"]["units"] == 1
    assert got["auc"]["contrasts"]["quarters_minus_free/rules"]["mean"] == 0
