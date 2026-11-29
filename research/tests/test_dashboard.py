"""Offline dashboard: labelling, no network, no zero for missing data, escaping (#186)."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dashboard as db  # noqa: E402
import kpi_catalog as kc  # noqa: E402


def computed(area, value=0.5, unit="ratio", numerator=1, denominator=2, **extra):
    return {
        "area": area,
        "status": "computed",
        "unit": unit,
        "definition": "d",
        "numerator": numerator,
        "denominator": denominator,
        "value": value,
        **extra,
    }


KPIS = {
    "coverage.a": computed("coverage"),
    "cost.b": computed("cost", 0.57, "seconds", 0.57, None),
    "aiops.c": computed("aiops", 12 / 14, numerator=12, denominator=14),
    "quality.d": {"area": "quality", "status": "not_available", "reason": "no source <yet>"},
}


def page(kpis=KPIS):
    return db.render(kpis, "2026-11-29")


def test_every_row_carries_the_label_its_area_dictates_never_a_hand_chosen_one():
    table = {r["id"]: r["label"] for r in db.rows(KPIS)}
    assert table == {
        "coverage.a": "status",
        "cost.b": "demonstration",
        "aiops.c": "exploratory",
        "quality.d": "status",
    }
    assert set(db.ALLOWED) <= set(db.VOCABULARY) and "confirmatory" not in db.ALLOWED
    assert "pilot" not in db.ALLOWED


def test_the_html_shows_each_label_on_its_row_and_defines_it_in_the_legend():
    text = page()
    for tag in ("status", "demonstration", "exploratory"):
        assert f'<span class="tag">{tag}</span>' in text and f"<dt>{tag}</dt>" in text
    assert text.count('<span class="tag">') == len(KPIS)
    assert "not a result" in text and "not real operations" in text


def test_a_label_that_would_claim_a_pilot_or_confirmatory_result_is_refused(monkeypatch):
    for claimed in ("pilot", "confirmatory"):
        monkeypatch.setitem(db.LABEL_BY_AREA, "coverage", claimed)
        with pytest.raises(ValueError, match="claims a result that does not exist"):
            db.rows({"x": computed("coverage")})
    with pytest.raises(ValueError, match="no label rule for area 'mystery'"):
        db.rows({"x": computed("mystery")})


def test_every_kpi_of_the_real_catalog_has_a_label():
    table = db.rows(kc.compute())
    assert table and {r["label"] for r in table} <= set(db.ALLOWED)


def test_a_ratio_shows_numerator_and_denominator_and_a_measurement_shows_its_unit():
    text = page()
    assert '<td class="num">1 / 2</td>' in text and '<td class="num">12 / 14</td>' in text
    assert "0.571" not in text and "0.857" in text
    assert "0.57 seconds" in text and "0.57 / none" in text


def test_a_missing_source_is_not_available_with_its_reason_never_zero():
    text = page()
    row = re.search(r"<tr[^>]*>(?:(?!</tr>).)*quality\.d.*?</tr>", text, re.S).group(0)
    assert "not available" in row and "no source &lt;yet&gt;" in row
    assert ">0<" not in row and "0.000" not in row


def test_a_ratio_without_a_value_is_shown_as_no_value():
    entry = computed("coverage", value=None, numerator=0, denominator=0)
    assert db.rows({"x": entry})[0]["value"] == "no value"


def test_the_page_is_offline_and_framework_free():
    text = page()
    assert not re.search(r"https?://|//cdn|@import|<link |src=", text)
    assert text.count("<script>") == 1 and "<noscript" not in text
    assert 'lang="en"' in text and "viewport" in text


def test_values_are_escaped_so_a_definition_cannot_inject_markup():
    hostile = {"x.y": computed("coverage", definition="<script>alert(1)</script>")}
    text = page(hostile)
    assert "<script>alert(1)" not in text and "&lt;script&gt;alert(1)&lt;/script&gt;" in text


def test_the_rows_are_in_the_html_without_javascript_and_filters_have_labels():
    text = page()
    assert text.count("<tr data-area=") == len(KPIS)
    for control in ("<label>Area ", "<label>Label ", "<label>Search "):
        assert control in text
    assert 'id="area"' in text and 'id="label"' in text and 'id="q"' in text
    assert '<th scope="row">coverage.a</th>' in text and "<caption" in text


def test_the_filter_options_list_the_areas_and_labels_present():
    text = page()
    assert "<option>aiops</option>" in text and "<option>exploratory</option>" in text
    assert "<option>confirmatory</option>" not in text


def test_build_and_the_command_line_write_the_same_page(tmp_path):
    out = db.build(tmp_path / "a.html", "2026-11-29", KPIS)
    assert out.read_text() == page()
    import json

    source = tmp_path / "k.json"
    source.write_text(json.dumps(KPIS))
    assert (
        db.main(
            ["--output", str(tmp_path / "b.html"), "--date", "2026-11-29", "--kpis", str(source)]
        )
        == 0
    )
    assert (tmp_path / "b.html").read_text() == page()


def test_values_have_exact_text_for_each_kind_of_entry():
    table = {r["id"]: r for r in db.rows(KPIS)}
    assert table["aiops.c"]["value"] == "0.857" and table["coverage.a"]["value"] == "0.500"
    assert table["cost.b"]["value"] == "0.57 seconds"
    assert table["quality.d"]["value"] == "not available"
    assert table["quality.d"]["base"] == "no source &lt;yet&gt;"
    assert table["quality.d"]["definition"] == "no source <yet>"
    assert table["coverage.a"]["definition"] == "d" and table["coverage.a"]["base"] == "1 / 2"


def test_a_missing_reason_gives_an_empty_definition_not_none():
    entry = {"area": "quality", "status": "not_available", "reason": ""}
    assert db.rows({"q": entry})[0]["definition"] == ""


def test_the_page_header_shows_the_date_and_the_lists_are_joined_in_order():
    text = page()
    assert "generated 2026-11-29." in text
    assert "<option>aiops</option><option>coverage</option><option>cost</option>" not in text
    assert (
        "<option>aiops</option><option>cost</option><option>coverage</option><option>quality</option>"
        in text
    )
    assert (
        "<option>demonstration</option><option>exploratory</option><option>status</option>" in text
    )
    assert (
        text.index("<dt>status</dt>")
        < text.index("<dt>demonstration</dt>")
        < text.index("<dt>exploratory</dt>")
    )
    assert "</tr>\n<tr data-area=" in text


def test_build_without_kpis_computes_the_catalog(tmp_path, monkeypatch):
    monkeypatch.setattr(db.kpi_catalog, "compute", lambda: KPIS)
    assert db.build(tmp_path / "a.html", "2026-11-29").read_text() == page()
    assert db.build(tmp_path / "b.html", "2026-11-29", {}).read_text() != page()


def test_the_command_line_requires_an_output_and_a_date_and_types_the_output_as_a_path(tmp_path):
    with pytest.raises(SystemExit):
        db.main(["--date", "2026-11-29"])
    with pytest.raises(SystemExit):
        db.main(["--output", str(tmp_path / "x.html")])
    import json

    source = tmp_path / "k.json"
    source.write_text(json.dumps(KPIS))
    db.main(["--output", str(tmp_path / "x.html"), "--date", "2030-01-02", "--kpis", str(source)])
    assert "generated 2030-01-02." in (tmp_path / "x.html").read_text()
