"""Eligibility of marks in the redesigned single-source pilot (issue #521)."""

import datetime as dt

from tools import jhu_pilot as jp


def test_a_mark_needs_the_published_value_to_be_shown_wrong():
    assert jp.shown_wrong(10.0, old=10.0, corrected=None)
    assert not jp.shown_wrong(9.0, old=10.0, corrected=8.0)
    assert jp.shown_wrong(10.0, old=None, corrected=8.0)
    assert not jp.shown_wrong(10.0, old=None, corrected=10.0)
    assert not jp.shown_wrong(None, old=None, corrected=1.0)


def test_one_dominant_incident_stops_the_pilot():
    cells = [{"incident": "a"}] * 40 + [{"incident": k} for k in "bcde"]
    assert not jp.stop_rule(cells)["evaluable"]
    assert jp.stop_rule(cells + [{"incident": k} for k in "bcde" * 7])["evaluable"]


def test_the_day_column_is_matched_exactly():
    assert jp.has_column("a,4/1/20,4/2/20\n", dt.date(2020, 4, 1))
    assert not jp.has_column("a,4/11/20\n", dt.date(2020, 4, 1))
