"""A superseded file is compared with the next one, the one before and its own quarters."""

import pandas as pd

from tools import ons_incident_study as ons


def table(annual: float, quarter: float) -> pd.DataFrame:
    head = '"Title","x"\n"CDID","ABCD"\n'
    rows = [f'"{y}","40"' for y in range(2000, 2008)]
    rows += [f'"{y} Q{q}","10"' for y in range(2000, 2008) for q in range(1, 5)]
    body = head + "\n".join(rows)
    body = body.replace('"2007","40"', f'"2007","{annual}"').replace(
        '"2007 Q1","10"', f'"2007 Q1","{quarter}"'
    )
    return ons.parse(body.encode())


def test_a_wrong_quarter_is_found_by_the_release_before_and_by_its_year():
    files = {v: table(40, 10) for v in (1, 2, 3)} | {4: table(40, 30), 5: table(40, 10)}
    got = ons.evaluate(ons.case("ct", 4, 2007, 2007), "series ABCD", files)
    assert got["primary_cells"] == 1
    assert got["checks"]["previous_release"]["wrong_flagged"] == 1
    assert got["checks"]["previous_release"]["corrected_flagged"] == 0
    assert got["checks"]["annual_against_quarters"]["wrong_flagged"] == 1
    assert got["checks"]["jump"]["wrong_flagged"] == 1
    assert got["checks"]["annual_against_quarters"]["unchanged_flagged"] == 0
