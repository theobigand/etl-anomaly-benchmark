import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

from tools import external_generator_study as eg


def _table():
    return pd.DataFrame({"n": [1, 2, 3, 4], "t": ["a", "b", None, "d"]})


def test_only_changed_masked_cells_are_taken_and_labelled():
    entry = {"column": "n", "rows": [0, 2], "values": [1.0, 3.5]}
    out, truth = eg.apply(_table(), entry)
    assert truth == ["2"]  # row 0 keeps its value
    assert out["n"].tolist() == [1.0, 2.0, 3.5, 4.0]
    assert out["t"].equals(_table()["t"])


def test_a_refused_column_changes_nothing():
    out, truth = eg.apply(_table(), {"column": "t", "error": "TypeError: no"})
    assert truth == [] and out.equals(_table())


def test_a_missing_value_over_a_value_is_a_change_and_over_missing_is_not():
    out, truth = eg.apply(_table(), {"column": "t", "rows": [1, 2], "values": [None, None]})
    assert truth == ["1"] and pd.isna(out["t"].iloc[1])


def test_payload_types_follow_the_column():
    columns = eg.payload(_table(), 1, 2)["columns"]
    assert [c["kind"] for c in columns] == ["int", "text"]
    assert columns[1]["values"][2] is None


def test_a_kind_mean_weighs_kinds_not_types():
    cells = pd.DataFrame(
        {
            "arm": "a",
            "group": "g",
            "detector": "d",
            "type": ["AddDelta", "Outlier", "MissingValue"],
            "recall": [0.0, 0.0, 1.0],
        }
    )
    assert np.isclose(eg.by_kind(cells, eg.KINDS).loc["a", "g"], 0.5)
