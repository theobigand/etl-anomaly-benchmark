"""References are put in the release's own quotation before anything is compared."""

import numpy as np
import pandas as pd

from tools import independent_reference_study as ind


def test_both_reference_bases_give_the_release_quotation():
    day = pd.DatetimeIndex([ind.DAY])
    # one euro buys 1.25 dollars or 150 yen; the same market seen in Canadian dollars
    per_euro = pd.DataFrame({"USD": 1.25, "JPY": 150.0, "EUR": 1.0}, index=day)
    in_cad = pd.DataFrame({"USD": 1.4, "JPY": 1.4 / 120, "EUR": 1.75, "CAD": 1.0}, index=day)
    for table in (ind.quoted(per_euro, invert=False), ind.quoted(in_cad, invert=True)):
        assert np.isclose(table["DEXUSEU"].iloc[0], 1.25)
        assert np.isclose(table["DEXJPUS"].iloc[0], 120.0)


def test_a_wrong_value_on_the_day_is_flagged_against_the_calibration():
    index = pd.bdate_range(end=ind.DAY, periods=501)
    score = pd.Series(0.001, index=index)
    score.iloc[-1] = 0.02
    quiet = pd.Series(0.001, index=index)
    got = ind.evaluate({"DEXJPUS": score}, {"DEXJPUS": quiet}, {"DEXJPUS"})["largest"]
    assert got["affected_flagged"] == ["DEXJPUS"] and got["corrected_flagged"] == 0
    assert got["background_cells"] == 250 and got["background_flagged"] == 0
