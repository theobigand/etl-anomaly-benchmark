"""Native nested OpenAlex works: one JSON document per work, authorships with their institutions.

Additive to the frozen relational ``openalex`` view: it reads the same raw snapshot, changes no
committed digest and is not registered in the readiness evidence (that needs the S03 amendment for
P-NEST). Author identifiers are pseudonymised; display names and ORCID iDs are dropped at every
depth. Never runs detectors.
"""

from __future__ import annotations

from typing import Any

import experimental_views as ev

_DROP = frozenset(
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


def _document(work: dict[str, Any], salt: str) -> dict[str, Any]:
    ships = []
    for ship in work.get("authorships") or []:
        entry = {k: v for k, v in ship.items() if k != "author"}
        entry["author_id"] = ev.pseudonym(ev._short((ship.get("author") or {}).get("id")), salt)
        ships.append(ev._strip(entry, _DROP))
    body = {k: v for k, v in work.items() if k not in ("id", "authorships")}
    return {"work_id": ev._short(work["id"]), **ev._strip(body, _DROP), "authorships": ships}


def nested_works(works: list[dict[str, Any]], salt: str = ev.SALT) -> list[dict[str, Any]]:
    """Nested documents without personal fields, ordered by work id; the input is untouched."""
    return sorted((_document(w, salt) for w in works), key=lambda d: d["work_id"])
