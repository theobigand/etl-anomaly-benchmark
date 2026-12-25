"""The manuscript and the defence deck say the same thing about review, capacity and counts.

Each surface (the manuscript with its generated macros expanded, the deck text, the speaker notes)
is held to the same retired-wording list and to the same figures, which are read from the archived
evidence rather than typed here.
"""

import json
import re
from pathlib import Path

import pytest

from tests.manuscript_text import manuscript

ROOT = Path(__file__).resolve().parents[1]
MATRIX = json.loads(
    (ROOT / "verification/evidence/coverage/group_coverage_matrix_2026-12-06.json").read_text()
)
SIZING = json.loads(
    (
        ROOT
        / "verification/evidence/pilot_2026-12-04/analysis/report_merged_with_rule_v2_rerun.json"
    ).read_text()
)["sizing"]
REQUIRED = next(r["clusters"] for r in SIZING["by_design_effect"] if r["design_effect"] == 1.3)
USABLE = MATRIX["clusters_by_disposition"]["reserved_holdout"]
DEFICIT = REQUIRED - USABLE
APPLICABILITY = json.loads(
    (ROOT / "verification/evidence/dataset_registry_v2/detector_applicability.json").read_text()
)["matrix"]
CELLS = len(APPLICABILITY)
NAMES = len({r["detector"] for r in APPLICABILITY})
INAPPROPRIATE = sum(r["status"] == "scientifically_inappropriate" for r in APPLICABILITY)


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _deck_text() -> str:
    html = (ROOT / "slides/deck.html").read_text(encoding="utf-8")
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    return _flat(re.sub(r"<[^>]+>", " ", html))


def _notes() -> str:
    return _flat((ROOT / "slides/notes.md").read_text(encoding="utf-8"))


SURFACES = {
    "manuscript": lambda: _flat(manuscript()),
    "deck": _deck_text,
    "notes": _notes,
}

# Wording that the thesis has retired, or that contradicts the recorded state.
RETIRED = [
    r"independent human review",
    r"independent methodological review",
    r"awaiting independent review",
    r"independent review of the (statistical )?design",
    r"requires independent",
    r"one primary contrast is feasible",
    r"which of these options the study adopts",
    r"match(es)? isolation forest",
    r"\bmatch(es)? on median",
]


@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.parametrize("pattern", RETIRED)
def test_no_surface_uses_retired_wording(surface, pattern):
    assert not re.search(pattern, _without_disclosures(SURFACES[surface]()), flags=re.I), pattern


# The only places that may name human review are the two sentences that disclose its absence.
DISCLOSURES = (
    "no independent human review of it took place",
    "no independent human review of those decisions took place",
)


def _without_disclosures(text: str) -> str:
    for sentence in DISCLOSURES:
        text = text.replace(sentence, " ")
    return text


def test_a_claim_of_human_review_still_fails_while_the_disclosure_passes():
    assert re.search(
        r"independent human review", "after independent human review it was approved", flags=re.I
    )
    assert not re.search(
        r"independent human review",
        _without_disclosures("(no independent human review of it took place)"),
        flags=re.I,
    )


@pytest.mark.parametrize("surface", ["manuscript", "deck", "notes"])
def test_every_surface_states_the_same_capacity_figures(surface):
    text = SURFACES[surface]()
    assert re.search(rf"\b{REQUIRED}\b", text)
    assert re.search(rf"\b{USABLE}\b[^.]{{0,80}}unexposed|unexposed[^.]{{0,80}}\b{USABLE}\b", text)
    assert re.search(rf"\b{DEFICIT}\b", text)


def test_the_manuscript_explains_where_each_capacity_figure_comes_from():
    text = SURFACES["manuscript"]()
    assert "superseded planning" in text  # the sigma 0.10 table is the pre-pilot assumption
    assert "confirmatory execution is not authorized" in text.lower()
    assert re.search(r"completed studies are exploratory", text, flags=re.I)
    assert f"{REQUIRED}" in text and f"{USABLE}" in text


@pytest.mark.parametrize("surface", ["manuscript", "deck"])
def test_detector_and_cell_counts_name_their_denominators(surface):
    text = SURFACES[surface]()
    assert re.search(rf"\b{NAMES} (distinct |named )?detector", text)
    assert f"{CELLS} " in text
    assert f"{CELLS - INAPPROPRIATE}" in text  # cells with a technical path


def test_the_readme_corpus_counts_are_the_ones_of_the_frozen_baseline():
    """The README repeats five counts by hand; each must be the row of the baseline it links."""
    readme = (ROOT / "README.md").read_text()
    name = "docs/roadmap/EXPLORATORY_EVIDENCE_BASELINE_2026-12-24.md"
    assert name in readme
    baseline = (ROOT / name).read_text()
    groups, clusters = re.search(r"coverage matrix \| (\d+) \((\d+) clusters\)", baseline).groups()
    reserved = re.search(r"reserved groups, never evaluated \| (\d+)", baseline).group(1)
    stored, new = re.search(r"\d+: (\d+) from the matrix, (\d+) newly acquired", baseline).groups()
    for claim in (
        f"{groups} registered provenance groups ({clusters} linked clusters)",
        f"on {stored} of them and on {new} newly acquired tables",
        f"{reserved} groups are reserved",
    ):
        assert claim in readme
