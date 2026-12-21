"""The fit-cap study specs: committed files equal the generator, panel clear of the reserve."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT))

import campaign_runner as cr  # noqa: E402

from tools import fit_cap_study_spec as spec_tool  # noqa: E402

EVIDENCE = ROOT / "verification/evidence"
FIFTH = json.loads((EVIDENCE / "exploratory-e5-non-uci-2026-12-19/study_spec.json").read_text())
RESERVE = json.loads(
    (EVIDENCE / "exploratory-e5-non-uci-2026-12-19/reserved_holdout.json").read_text()
)
SIZES = {p["group"]: p["train_rows"] for p in json.loads(
    (EVIDENCE / "exploratory-e8-fit-cap-2026-12-20/study_spec.json").read_text()
)["participations"]}  # fmt: skip


def test_the_panel_does_not_touch_the_protected_reserve():
    assert not set(spec_tool.PANEL) & set(RESERVE["clusters"])


def test_committed_specs_equal_the_generator_output():
    for series, name in (("main", "study_spec"), ("seed2", "study_spec_seed2")):
        committed = json.loads(
            (EVIDENCE / f"exploratory-e8-fit-cap-2026-12-20/{name}.json").read_text()
        )
        assert committed == spec_tool.build(series, FIFTH, SIZES)


def test_the_planned_run_counts_and_the_binding_caps():
    counts = {}
    for series in spec_tool.OWNER_SEEDS:
        rows = cr.expand(spec_tool.build(series, FIFTH, SIZES))
        counts[series] = len(rows)
        assert all(r.get("fit_cap", 0) < SIZES[r["group"]] for r in rows)
        assert {r["detector"] for r in rows if not r.get("fit_cap")} >= {"zscore", "lof"}
        assert not {r["detector"] for r in rows if r.get("fit_cap")} & set(spec_tool.RULES)
    assert counts == {"main": 624, "seed2": 312, "seed3": 312}
