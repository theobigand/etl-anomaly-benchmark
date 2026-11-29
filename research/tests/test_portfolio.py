"""Portfolio build: every figure is a placeholder resolved from an output (#190)."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import case_study  # noqa: E402
import kpi_catalog  # noqa: E402
import portfolio as pf  # noqa: E402

KPIS = {
    "a.ratio": {
        "status": "computed",
        "unit": "ratio",
        "value": 0.5,
        "numerator": 1,
        "denominator": 2,
    },
    "a.seconds": {
        "status": "computed",
        "unit": "seconds",
        "value": 0.25,
        "numerator": 0.25,
        "denominator": None,
    },
    "a.none": {
        "status": "computed",
        "unit": "ratio",
        "value": None,
        "numerator": 0,
        "denominator": 0,
    },
    "a.missing": {"status": "not_available", "reason": "no source"},
}
CASE = {"fault": {"kind": "dependency_failure"}, "list": ["x", "y"], "n": {"deep": 3}}


def test_each_kind_of_placeholder_is_replaced_by_its_value():
    text = "{snapshot} | {kpi:a.ratio} | {kpi:a.seconds} | {kpi:a.none} | {kpi:a.missing} | "
    text += "{case:fault.kind} | {case:list} | {case:n.deep}"
    assert pf.render(text, KPIS, CASE, "2026-11-29") == (
        "2026-11-29 | 0.500 (1 / 2) | 0.25 seconds | no value | not available (no source) | "
        "dependency failure | x, y | 3"
    )


def test_text_without_placeholders_is_unchanged_and_braces_of_code_are_left_alone():
    assert (
        pf.render("plain {not-a-placeholder} text", KPIS, CASE, "d")
        == "plain {not-a-placeholder} text"
    )


def test_an_unknown_kpi_or_case_path_is_an_error_not_a_blank():
    with pytest.raises(KeyError, match="no KPI 'zzz'"):
        pf.render("{kpi:zzz}", KPIS, CASE, "d")
    with pytest.raises(KeyError, match="no value 'fault.zzz'"):
        pf.render("{case:fault.zzz}", KPIS, CASE, "d")
    with pytest.raises(KeyError, match="no value 'fault.kind.x'"):
        pf.render("{case:fault.kind.x}", KPIS, CASE, "d")


def test_the_committed_template_resolves_against_the_real_catalog_and_investigation():
    template = pf.TEMPLATE.read_text()
    text = pf.render(template, kpi_catalog.compute(), case_study.investigate(), "2026-11-29")
    assert not re.search(r"\{(kpi|case|snapshot)", text) and "Snapshot of 2026-11-29" in text


def test_the_template_contains_no_typed_number_for_a_figure_it_takes_from_an_output():
    template = pf.TEMPLATE.read_text()
    prose = re.sub(r"\{[^}]*\}|`[^`]*`|\(#?\d+\)", "", template)
    figures = re.findall(r"\b\d[\d,]*(?:\.\d+)?\b", prose)
    assert set(figures) <= {"11", "1", "100,000", "1,000", "11-step"}, figures


def test_the_template_names_what_it_does_not_show_and_the_status_labels():
    template = pf.TEMPLATE.read_text()
    for needle in (
        "What this does not show",
        "synthetic validation",
        "demonstrated locally",
        "outstanding",
        "not evidence of diagnostic skill",
    ):
        assert needle in template


def test_the_command_line_writes_the_rendered_document(tmp_path):
    out = tmp_path / "c.md"
    assert pf.main(["--output", str(out), "--date", "2030-02-03"]) == 0
    assert out.read_text().startswith("# ETL anomaly benchmark") and "2030-02-03" in out.read_text()
