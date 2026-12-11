"""The round-2 literature parsers read the two index formats without any network access."""

from __future__ import annotations

from tools import literature_search_round2 as ls

ARXIV = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<id>http://arxiv.org/abs/2604.09277v1</id><title>A  Catalog
 of Data Errors</title><published>2026-04-10T00:00:00Z</published>
<summary> Data errors are widespread. </summary></entry></feed>"""


def test_arxiv_entries_are_normalised():
    (work,) = ls.parse_arxiv(ARXIV)
    assert work["id"] == "2604.09277v1" and work["title"] == "A Catalog of Data Errors"
    assert work["year"] == "2026" and work["abstract"] == "Data errors are widespread."


def test_dblp_hits_are_normalised_and_an_empty_result_is_empty():
    body = {"result": {"hits": {"hit": [{"info": {"key": "k/1", "title": "T.", "year": "2020"}}]}}}
    (work,) = ls.parse_dblp(body)
    assert work == {
        "id": "k/1",
        "title": "T.",
        "year": "2020",
        "venue": "",
        "doi": "",
        "abstract": "",
    }
    assert ls.parse_dblp({"result": {"hits": {}}}) == []


def test_titles_compare_without_case_or_punctuation():
    assert ls.normal("A Catalog of Data-Errors!") == ls.normal("a catalog of data errors")
