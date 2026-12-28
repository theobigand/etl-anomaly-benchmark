"""A check that also flags the corrected values has not detected the fault."""

import pandas as pd

from tools import covidcast_incident_study as cc


def table(fault: float, real_jump: float):
    """Twelve quiet issues, then one with a processing fault and/or a real change."""
    rows = []
    for day in range(1, 14):
        for state in ("a", "b", "c"):
            level = 10.0 * (real_jump if day == 13 else 1.0)
            wrong = fault if day == 13 else 1.0
            published = {day: level * wrong, **({day - 1: 10.0 * 1.0001} if 1 < day < 13 else {})}
            rows += [(state, d, day, v, 100.0) for d, v in published.items()]
    rows += [(s, 13, 20, 10.0 * real_jump, 100.0) for s in "abc"]
    out = pd.DataFrame(rows, columns=["geo_value", "time_value", "issue", "value", "sample_size"])
    return out.sort_values([*cc.CELL, "issue"], ignore_index=True)


def reading(fault, real_jump):
    return cc.readings(cc.statistics(cc.prepared(table(fault, real_jump))).query("issue <= 13"))


def test_a_processing_fault_is_detected_within_the_issue():
    got = reading(1.5, 1.0)
    assert got["faulty_issues"] == [13] and got["visible"]
    assert got["checks"]["within"]["detects"]


def test_a_real_change_published_wrong_is_not_a_detection():
    got = reading(1.05, 2.0)
    assert got["checks"]["within"]["faulty"] > got["checks"]["within"]["earlier_max"]
    assert not got["checks"]["within"]["detects"]
