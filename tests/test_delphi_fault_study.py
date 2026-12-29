"""Constraints see a fault only where it breaks them, and not on corrected values."""

import pandas as pd

from tools import delphi_fault_study as df


def table(rows):
    columns = ["geo_value", "time_value", "issue", "value", "correct"]
    return pd.DataFrame(rows, columns=columns)


def test_a_partial_halving_breaks_monotonicity_and_a_full_one_does_not():
    partial = table([("a", 1, 1, 10.0, 10.0), ("a", 2, 2, 6.0, 12.0)])
    full = table([("a", 1, 1, 5.0, 10.0), ("a", 2, 2, 6.0, 12.0)])
    assert df.decreases(df.as_of(partial, 2), "value")
    assert not df.decreases(df.as_of(partial, 2), "correct")
    assert not df.decreases(df.as_of(full, 2), "value")


def test_a_full_halving_is_seen_against_the_count_and_the_previous_issue():
    rate = table([("a", 1, 1, 10.0, 10.0), ("a", 1, 2, 5.0, 10.0)])
    count = table([("a", 1, 1, 100.0, 100.0), ("a", 1, 2, 100.0, 100.0)])
    assert df.ratio_moved(rate, count, 2, "value")
    assert not df.ratio_moved(rate, count, 2, "correct")
