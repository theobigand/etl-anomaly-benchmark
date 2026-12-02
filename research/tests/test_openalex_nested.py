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


def test_whole_document_is_exact():
    assert on.nested_works([WORK]) == [
        {
            "work_id": "W2",
            "publication_year": 2020,
            "type": "article",
            "cited_by_count": 3,
            "language": "en",
            "open_access": {"is_oa": True},
            "primary_location": {"source": {"id": "https://openalex.org/S9"}},
            "referenced_works": ["https://openalex.org/W1"],
            "topics": [{"id": "https://openalex.org/T1", "score": 0.9}],
            "authorships": [
                {
                    "author_position": "first",
                    "institutions": [{"id": "https://openalex.org/I3", "country_code": "FR"}],
                    "author_id": ev.pseudonym("A7"),
                }
            ],
        }
    ]


def test_every_dropped_key_is_removed_at_every_depth():
    dropped = sorted(on._DROP)
    assert dropped == sorted(
        [
            "display_name",
            "orcid",
            "observed_orcids",
            "raw_orcid",
            "raw_author_name",
            "raw_affiliation_string",
            "raw_affiliation_strings",
            "affiliations",
            "landing_page_url",
            "pdf_url",
        ]
    )
    junk = {k: "x" for k in dropped}
    work = {
        "id": "W/9",
        "keep": 1,
        **junk,
        "nested": [{"keep": 2, **junk}],
        "authorships": [
            {"author": {"id": "A/1", **junk}, "keep": 3, **junk, "inst": {"keep": 4, **junk}}
        ],
    }
    assert on.nested_works([work], "s") == [
        {
            "work_id": "9",
            "keep": 1,
            "nested": [{"keep": 2}],
            "authorships": [{"keep": 3, "inst": {"keep": 4}, "author_id": ev.pseudonym("1", "s")}],
        }
    ]


def test_salt_default_and_override_and_missing_parts():
    work = {
        "id": "https://openalex.org/W5",
        "authorships": [{"author": {"id": "https://openalex.org/A1"}}],
    }
    default = on.nested_works([work])[0]["authorships"][0]["author_id"]
    assert default == ev.pseudonym("A1", ev.SALT)
    salted = on.nested_works([work], "other")[0]["authorships"][0]["author_id"]
    assert salted == ev.pseudonym("A1", "other") and salted != default
    assert on.nested_works([{"id": "W/1"}]) == [{"work_id": "1", "authorships": []}]
    assert on.nested_works([{"id": "W/1", "authorships": None}]) == [
        {"work_id": "1", "authorships": []}
    ]
    anonymous = on.nested_works([{"id": "W/1", "authorships": [{"author": None}, {}]}])
    assert anonymous == [
        {"work_id": "1", "authorships": [{"author_id": None}, {"author_id": None}]}
    ]
    assert on.nested_works([]) == []


def test_key_order_places_authorships_last_whatever_the_input_order():
    work = {"authorships": [], "id": "W/1", "year": 2020}
    assert list(on.nested_works([work])[0]) == ["work_id", "year", "authorships"]
