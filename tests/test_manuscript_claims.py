"""The verification figures in the manuscript match the recorded claims and the live matrix.

The manuscript is read with its generated macros expanded (``tests/manuscript_text.py``).
"""

import json
import re
from pathlib import Path

from tests.manuscript_text import manuscript
from tests.test_fault_matrix import FAULTS

ROOT = Path(__file__).resolve().parents[1]
PAPER = manuscript()
PAPER_WS = re.sub(r"\s+", " ", PAPER)
CLAIMS = json.loads((ROOT / "verification" / "claims.json").read_text())

WORDS = {23: "twenty-three", 14: "fourteen", 9: "nine", 3: "three"}


def _n(value):
    return f"{value:,}".replace(",", "\\,")


def _percent(killed, total):
    return f"{100 * killed / total:.2f}"


def test_the_fault_count_in_the_claims_is_the_live_matrix():
    assert CLAIMS["faults"] == len(FAULTS)
    assert f"{len(FAULTS)} deliberate scientific defects" in PAPER_WS
    assert f"and all {len(FAULTS)} are caught" in PAPER_WS


def test_fast_figures_match():
    fast = CLAIMS["fast"]
    assert f"suite of {_n(fast['tests'])} tests" in PAPER_WS
    assert fast["line_covered"] == fast["line_coverable"]
    assert fast["branch_covered"] == fast["branch_coverable"]
    assert f"A further {CLAIMS['real_tests']} tests verify the digests of real data" in PAPER_WS


def test_mutation_figures_match_and_add_up():
    m = CLAIMS["mutation"]
    assert m["scientific_total"] + m["other_total"] == m["total"]
    assert m["scientific_killed"] + m["other_killed"] == m["killed"]
    assert m["total"] - m["killed"] == m["survived"]
    assert f"{_n(m['killed'])} of {_n(m['total'])} mutants were killed" in PAPER_WS
    assert f"({_percent(m['killed'], m['total'])[:-1]}\\pct{{}})" in PAPER_WS
    assert f"{_n(m['scientific_killed'])} of {_n(m['scientific_total'])}" in PAPER_WS


def test_the_scientific_scope_is_not_hidden_behind_the_aggregate():
    m = CLAIMS["mutation"]
    assert m["scientific_killed"] / m["scientific_total"] >= 0.95
    assert "on the scientific scope" in PAPER_WS


def test_no_superseded_verification_figure_is_left_in_the_paper():
    for stale in ("561 tests", "1,467", "4,487", "4,594", "107 survivors", "fourteen deliberate"):
        assert stale not in PAPER_WS, stale
    assert not re.search(r"each one we examined leaves", PAPER_WS)


def test_the_benchmark_comparison_does_not_misstate_adbench():
    # ADBench reports training and inference times and generates four anomaly types; the paper
    # must say what it reports and must not deny either.
    assert "training and inference times" in PAPER_WS
    assert "four generated anomaly types" in PAPER_WS
    assert "evaluate algorithms \\emph{in vacuum}" not in PAPER_WS


def test_latency_is_described_as_the_detection_stage_only():
    assert "These are detection-stage times; reading, cleaning" in PAPER_WS


# --- external references (#47) ---

PAPER_DIR = ROOT / "paper"


def _bib_keys():
    return re.findall(r"^@\w+\{([^,]+),", (PAPER_DIR / "refs.bib").read_text(), flags=re.M)


def test_every_citation_resolves_and_every_entry_is_cited():
    tex = PAPER
    cited = {
        key.strip() for group in re.findall(r"\\cite\{([^}]*)\}", tex) for key in group.split(",")
    }
    assert cited == set(_bib_keys())


def test_no_bibliography_entry_hides_its_authors():
    bib = (PAPER_DIR / "refs.bib").read_text()
    assert "Various Authors" not in bib
    assert "Srinivasa" not in bib  # authors checked against the publisher page


def test_every_entry_has_a_verification_record():
    record = (ROOT / "verification" / "references.md").read_text()
    for key in _bib_keys():
        assert f"`{key}`" in record, key


def test_the_unsupported_cost_figure_is_not_attributed_to_the_cited_paper():
    tex = PAPER
    assert "12.9" not in tex
    assert "0.5094" not in tex
    assert "AUC-ROC of $0.51$" in tex and "resampled" in tex  # the 0.51 is qualified, not alone
