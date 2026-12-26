"""Selection schemes of the family study (issue #525), on hand-made recalls."""

from tools import family_selection as fs


def _values():
    base = {d: 0.0 for members in fs.FAMILIES.values() for d in members}
    return {
        "a": base | {"iforest": 0.9, "knn": 0.1},
        "b": base | {"iforest": 0.2, "knn": 0.8},
        "c": base | {"iforest": 0.2, "knn": 0.8},
    }


def test_the_nested_choice_never_reads_the_target_or_its_cluster():
    pool = {d: 0.0 for d in fs.FAMILIES["classical"]} | {"iforest": 1.0}
    found = fs.family_values(_values(), pool, "a", ["b", "c"], fs.FAMILIES["classical"])
    assert found == {"nested": 0.1, "retrospective_best": 0.9, "external": 0.9}


def test_a_family_without_an_external_pool_gets_no_external_value():
    out = fs.per_table(_values(), {"zscore": 1.0, "iqr": 0.0}, {"a": "a", "b": "b", "c": "c"})
    assert set(out["a"]["external"]) == {"rules"} and out["a"]["nested"]["neural"] == 0.0


def test_a_missing_run_counts_as_zero_unless_only_complete_cells_are_used():
    recall = {("a", ("scale", 3.0), "knn"): 1.0}
    arms = (("scale", 3.0), ("scale", 30.0))
    assert fs.score(recall, "a", "knn", arms, []) == 0.5
    assert fs.score(recall, "a", "knn", arms, [("a", ("scale", 3.0))]) == 1.0


def test_a_run_without_a_result_is_charged_the_timeout():
    out = fs.costs({"lunar": [100.0]}, [["t", "shift 2", "lunar"]])
    assert out["lunar"]["mean_completed"] == 100.0
    assert out["lunar"]["mean_with_timeouts"] == 500.0
