"""Row selection and reconstruction verdicts of the JHU errata check (issue #521)."""

import datetime as dt

from tools import jhu_errata_check as jh

TABLE = "Province/State,Country/Region,11/2/20,11/3/20\n,France,1419295,7\nReunion,France,5,6\n"


def test_bare_corrections_are_not_stated_faults():
    assert jh.stated_fault("Duplicated counts removed")
    assert not jh.stated_fault("Correct incorrect data") and not jh.stated_fault("New York Times")


def test_a_cell_is_read_only_when_the_location_is_unique():
    day = dt.date(2020, 11, 2)
    assert jh.cell(TABLE, "France", day) == 1419295
    assert jh.cell(TABLE, "Reunion", day) == 5
    assert jh.cell(TABLE, "Spain", day) is None
    assert jh.cell("Admin2,Province_State,11/2/20\nApache,Arizona,3\n", "Apache, AZ", day) == 3


def test_reconstruction_needs_the_old_value_before_the_new_one():
    assert jh.judge([2.0, 1.0], old=1.0, new=2.0) == "reconstructed"
    assert jh.judge([1.0, 2.0], old=1.0, new=2.0) == "new value not seen after old"
    assert jh.judge([2.0, 2.0], old=1.0, new=2.0) == "old value not seen"
    assert jh.judge([None], old=1.0, new=2.0) == "cell not found"
