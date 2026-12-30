import pandas as pd

from tools import unseen_constraint_study as study


def test_rules_read_titles_only():
    titles = {
        "T": "BOP:EX:SA:Chemicals:SITC 5",
        "A": "BOP:EX:SA:Organic:SITC 51",
        "B": "BOP:EX:SA:Inorganic:SITC 52",
        "C": "Services Credits £m",
        "D": "Services Debits £m",
        "E": "Services Balance £m",
    }
    assert study.codes(titles) == [{"kind": "classification", "series": "T", "parts": ["A", "B"]}]
    assert study.balances(titles) == [
        {"kind": "classification", "series": "E", "parts": ["C", "D"], "signs": [1, -1]}
    ]


def test_borrowing_identity_and_receipts_total():
    titles = {
        "R": "CG: Total current receipts: £m CPNSA",
        "R1": "CG: Current receipts: Taxes: £m CPNSA",
        "R2": "CG: Current receipts: Other: £m CPNSA",
        "B": "CG: Net borrowing: £m",
        "D": "CG: Current budget deficit: £m",
        "I": "CG: Net investment: £m",
    }
    assert [(r["series"], r["parts"]) for r in study.public_sector(titles)] == [
        ("R", ["R1", "R2"]),
        ("B", ["D", "I"]),
    ]


def test_a_broken_year_marks_its_annual_value_and_quarters():
    periods = [str(y) for y in range(2000, 2006)]
    periods += [f"{y} Q{q}" for y in range(2000, 2006) for q in range(1, 5)]
    before = pd.DataFrame({"S": [40.0] * 6 + [10.0] * 24}, index=periods)
    faulty = before.copy()
    faulty.loc["2003 Q2", "S"] = 100.0
    found = study.inferred(before)
    assert found == [("S", "Q", "sum")]
    ratio = study.temporal_frame(faulty, found)["S"]
    assert (ratio[["2003", "2003 Q1", "2003 Q2"]] > 1).all()
    assert (ratio[["2002", "2002 Q1"]] <= 1).all()


def test_a_low_share_with_thin_coverage_is_inconclusive():
    summary = {"clusters": 9, "specific": {"interval": [0.0, 0.1]}, "coverage": {"mean": 0.2}}
    assert study.verdict(summary, 100) == "inconclusive: coverage below one half"
