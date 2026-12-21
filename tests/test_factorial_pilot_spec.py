"""The factorial pilot specs: equal to the generator, balanced, clear of the reserve."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT))

import campaign_runner as cr  # noqa: E402
import detector_registry as dr  # noqa: E402
import unit_executor as ex  # noqa: E402

from tools import factorial_pilot_spec as fp  # noqa: E402

EVIDENCE = ROOT / "verification/evidence"
FIFTH = json.loads((EVIDENCE / "exploratory-e5-non-uci-2026-12-19/study_spec.json").read_text())
RESERVE = json.loads(
    (EVIDENCE / "exploratory-e5-non-uci-2026-12-19/reserved_holdout.json").read_text()
)
DIR = EVIDENCE / "exploratory-e10-factorial-2026-12-20"
MAIN = json.loads((DIR / "study_spec.json").read_text())
SIZES = {p["group"]: p["train_rows"] for p in MAIN["participations"]}


def test_every_planned_detector_is_constructible_and_the_panel_is_clear_of_the_reserve():
    known = {*dr.executor_table(), ex.RULE_BASELINE}
    assert set(MAIN["detectors"]) <= known
    assert not set(SIZES) & set(RESERVE["clusters"]) and max(SIZES.values()) <= fp.MAX_TRAIN_ROWS
    assert min(SIZES.values()) > fp.CAP  # the cap binds on every table


def test_committed_specs_equal_the_generator_and_the_design_is_balanced():
    for series, name, runs in (("main", "study_spec", 1080), ("seed2", "study_spec_seed2", 180)):
        committed = json.loads((DIR / f"{name}.json").read_text())
        assert committed == fp.build(series, FIFTH, SIZES)
        rows = cr.expand(committed)
        assert len(rows) == runs
        cells = {}
        for r in rows:
            cells.setdefault((r["group"], r["operator"], r["severity"]), set()).add(
                (r["detector"], r.get("fit_cap", 0))
            )
        assert (
            len({frozenset(v) for v in cells.values()}) == 1
            and len(next(iter(cells.values()))) == 18
        )
        assert len({r["seed"] for r in rows if r["group"] == rows[0]["group"]}) == 1


def test_a_cell_is_assigned_one_resource_level_and_one_family():
    assert fp.level_of("vae_tuned", 0) == ("vae", "tuned")
    assert fp.level_of("iqr", 5000) == ("iqr", "capped") and fp.level_of("knn", 0) == (
        "knn",
        "uncapped",
    )
    assert set(fp.FAMILY) == {*fp.RULES, *fp.LEARNED}
    planned = {(r["detector"], r.get("fit_cap", 0)) for r in cr.expand(MAIN)}
    assert {fp.level_of(d, c)[1] for d, c in planned} == {"capped", "uncapped", "tuned"}


def test_the_replicate_uses_new_owner_seeds_the_smallest_tables_and_fewer_arms():
    seed2 = json.loads((DIR / "study_spec_seed2.json").read_text())
    smallest = sorted(SIZES, key=lambda g: (SIZES[g], g))[: fp.REPLICATE_TABLES]
    assert [p["group"] for p in seed2["participations"]] == smallest
    used = {0.0, 2.0}
    assert {a["severity"] for a in seed2["arms"]} == used
    assert not set(fp.OWNER_SEEDS.values()) & {207645263, 20261221, 20261222, 20261223, 20261224}
