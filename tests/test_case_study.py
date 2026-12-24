"""The case study matches the report it is generated from."""

from tools import case_study


def test_the_committed_case_study_matches_its_report() -> None:
    assert case_study.main(["--check"]) == 0
