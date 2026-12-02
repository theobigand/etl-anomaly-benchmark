import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import experimental_views as ev  # noqa: E402
import openalex_nested as on  # noqa: E402

WORK = {
    "id": "https://openalex.org/W2",
    "publication_year": 2020,
    "type": "article",
    "cited_by_count": 3,
    "language": "en",
    "open_access": {"is_oa": True},
    "primary_location": {"source": {"id": "https://openalex.org/S9", "display_name": "J"}},
    "referenced_works": ["https://openalex.org/W1"],
    "topics": [{"id": "https://openalex.org/T1", "display_name": "x", "score": 0.9}],
    "authorships": [
        {
            "author_position": "first",
            "author": {"id": "https://openalex.org/A7", "display_name": "N", "orcid": "o"},
            "raw_author_name": "N Name",
            "raw_affiliation_strings": ["Some Lab, City"],
            "affiliations": [{"raw_affiliation_string": "Some Lab", "institution_ids": ["I3"]}],
            "institutions": [
                {"id": "https://openalex.org/I3", "display_name": "U", "country_code": "FR"}
            ],
        }
    ],
}


def test_documents_keep_nesting_and_drop_personal_fields():
    docs = on.nested_works([WORK])
    assert len(docs) == 1
    text = json.dumps(docs)
    for forbidden in ("display_name", "orcid", "N Name", "Some Lab", "raw_"):
        assert forbidden not in text
    ship = docs[0]["authorships"][0]
    assert ship["institutions"][0]["country_code"] == "FR"
    assert ship["author_id"] == ev.pseudonym("A7") and "author" not in ship
    assert docs[0]["topics"][0]["score"] == 0.9 and docs[0]["work_id"] == "W2"


def test_order_is_fixed_and_input_untouched():
    other = {**WORK, "id": "https://openalex.org/W1"}
    before = json.dumps([WORK, other], sort_keys=True)
    docs = on.nested_works([WORK, other])
    assert [d["work_id"] for d in docs] == ["W1", "W2"]
    assert json.dumps([WORK, other], sort_keys=True) == before
