"""Shares of other revisions on faulty and other records."""

from __future__ import annotations

import pandas as pd

from tools import fault_revision_cooccurrence as fc


def test_other_revisions_are_split_by_fault() -> None:
    both = pd.DataFrame(
        {
            "name__a": ["x", "y", "z"],
            "name__b": ["q", "y", "z"],
            "mwh__a": [1.0, 1.0, 1.0],
            "mwh__b": [2.0, 2.0, 1.0],
        }
    )
    out = fc.shares(both, ["name"], ["mwh"])
    assert out["faulty"] == 1 and out["revised_among_faulty"] == 1.0
    assert out["revised_among_rest"] == 0.5
