import pandas as pd

from tools import pudl_eligibility as pe


def test_two_missing_values_are_equal_and_a_filled_one_is_not():
    before = pd.Series([1.0, None, None, 2.0])
    after = pd.Series([1.0 + 1e-12, None, 3.0, 2.5])
    assert pe.differs(before, after).tolist() == [False, False, True, True]


def test_marks_come_from_named_columns_and_noise_from_the_others():
    before = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "report_year": [2020, 2021, 2024],
            "name": ["a", "b", "c"],
            "v": [1.0, 2, 3],
        }
    )
    after = before.assign(v=[1.0, 9, 99], name=["a", "b", "z"])
    after.loc[3] = [4, 2020, "d", 4.0]
    found = pe.compare(before, after, ["id", "report_year"], ("v",))
    assert found["marked_cells"] == {"v": 1}  # the 2024 row is not compared
    assert (found["only_after"], found["other_changed"]) == (1, 0)
    assert not pe.verdict({"t": found})["counts"]
