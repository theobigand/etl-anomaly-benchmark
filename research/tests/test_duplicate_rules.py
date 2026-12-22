import duplicate_rules as dup
import numpy as np
import pandas as pd
import pytest


def table():
    return pd.DataFrame(
        {
            "a": [0.0, 1.0, 2.0, 2.0, np.nan],
            "b": [10.0, 11.0, 12.0, 12.0, 13.0],
            "t": ["x", "y", "z", "z", None],
        }
    )


def test_exact_copies_in_the_batch_score_highest_and_both_are_flagged():
    scores = dup.DuplicateDistance("batch").fit(table()).score(table())
    assert scores["2"] == scores["3"] == 0 == scores.max()
    assert (scores[["0", "1", "4"]] < 0).all()


def test_history_finds_only_replays_of_training_rows():
    model = dup.DuplicateDistance("history").fit(table().iloc[:2])
    scores = model.score(table().iloc[1:3])
    assert scores["1"] == 0 and scores["2"] < 0


def test_a_missing_cell_equals_a_missing_cell_and_differs_from_a_value():
    batch = pd.DataFrame({"a": [np.nan, np.nan, 0.0], "t": [None, None, None]})
    scores = dup.DuplicateDistance("batch").fit(batch).score(batch)
    assert scores["0"] == scores["1"] == 0 and scores["2"] == -1.0


def test_distance_is_in_training_spreads_plus_one_per_other_column():
    train = pd.DataFrame({"a": [0.0, 2.0], "t": ["x", "y"]})
    batch = pd.DataFrame({"a": [0.0, 2.0], "t": ["x", "y"]})
    scores = dup.DuplicateDistance("batch").fit(train).score(batch)
    assert scores.tolist() == [-5.0, -5.0]


def test_chunks_do_not_change_the_result_and_the_scope_is_checked(monkeypatch):
    whole = dup.DuplicateDistance("batch").fit(table()).score(table())
    monkeypatch.setattr(dup, "CHUNK", 2)
    pd.testing.assert_series_equal(
        dup.DuplicateDistance("batch").fit(table()).score(table()), whole
    )
    with pytest.raises(ValueError, match="scope is one of"):
        dup.DuplicateDistance("keys")
