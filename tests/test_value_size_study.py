"""Missing records must not reach the value-size scores, and a size has no ceiling."""

import numpy as np

from tools import clustered_revision_study as cr
from tools import value_size_study as vz


def test_missing_records_are_not_read_and_sizes_are_unbounded():
    a = np.array([[10.0], [10.0], [np.nan], [10.0]])
    b = np.array([[10.0], [1000.0], [5.0], [10.0]])
    old = np.array([True, True, True, False])
    m = cr.Month(old, np.ones(4, bool), a, b, np.zeros(4, int), 0)
    base = vz.cell_size(a, b)
    got = vz.scores(m, old, a, np.zeros(4, int), base, np.array([0]), 0.5)
    assert got["count"] == 0.25 and got["unusual"] == 0.25  # only the value change
    assert got["size_max"] > 1.0
