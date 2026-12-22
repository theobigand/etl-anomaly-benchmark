"""No exploratory study spec of the fifth study onward names a table of the protected reserve."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "verification/evidence"


def reserved() -> set[str]:
    matrix = json.loads((EV / "coverage/group_coverage_matrix_2026-12-06.json").read_text())
    rows = {r["group"] for r in matrix["rows"] if "reserved" in r["disposition"]}
    holdout = json.loads(
        (EV / "exploratory-e5-non-uci-2026-12-19/reserved_holdout.json").read_text()
    )
    return rows | set(holdout["clusters"])


def test_every_spec_of_the_later_studies_is_clear_of_the_reserve():
    protected = reserved()
    specs = [
        p
        for pattern in ("exploratory-e[5-9]*", "exploratory-e10*")
        for p in EV.glob(f"{pattern}/study_spec*.json")
    ]
    assert len(specs) >= 13 and len(protected) >= 81
    for spec in specs:
        groups = {p["group"] for p in json.loads(spec.read_text())["participations"]}
        assert not groups & protected, spec.name


def test_the_isolated_cost_campaign_names_no_protected_table():
    spec = json.loads((EV / "isolated-cost-2026-12-21/study_spec.json").read_text())
    assert not {t["group"] for t in spec["tables"]} & reserved()


def test_the_rules_versus_models_specs_name_no_protected_table_and_match_the_generator():
    import sys

    sys.path.insert(0, str(ROOT))
    from tools import comparison_spec as cs

    folder = EV / "rules-versus-models-2026-12-21"
    expected = {
        "study_spec_equal_resource.json": cs.build("equal_resource"),
        "study_spec_equal_resource_seed2.json": cs.build("equal_resource", cs.REPLICATE_SEED),
        "study_spec_best_achievable.json": cs.build("best_achievable"),
    }
    for name, spec in expected.items():
        stored = json.loads((folder / name).read_text())
        assert stored == spec
        assert not {p["group"] for p in stored["participations"]} & reserved()


def test_the_mechanism_sensitivity_specs_name_no_protected_table_and_match_the_generator():
    import sys

    sys.path.insert(0, str(ROOT))
    from tools import mechanism_spec as ms

    folder = EV / "mechanism-sensitivity-2026-12-21"
    expected = {
        "study_spec_primary.json": ms.build(),
        "study_spec_replicate.json": ms.build(ms.REPLICATE_SEED),
    }
    for name, spec in expected.items():
        stored = json.loads((folder / name).read_text())
        assert stored == spec
        assert not {p["group"] for p in stored["participations"]} & reserved()


def test_the_robustness_extension_specs_name_no_protected_table_and_match_the_generator():
    import sys

    sys.path[:0] = [str(ROOT), str(ROOT / "research")]
    import campaign_runner as cr

    from tools import robustness_spec as rs

    folder = EV / "robustness-extension-2026-12-22"
    for name, spec in (
        ("study_spec_primary.json", rs.build()),
        ("study_spec_replicate.json", rs.build(rs.ms.REPLICATE_SEED)),
    ):
        stored = json.loads((folder / name).read_text())
        assert stored == spec
        assert not {p["group"] for p in stored["participations"]} & reserved()
        configs = [cr.config_for(row, stored) for row in cr.expand(stored)]
        assert len({c.digest() for c in configs}) == len(configs) == 510
        assert {c.prevalence for c in configs} == {0.0, *rs.PREVALENCES}
        assert {c.contamination for c in configs} == {0.0, *rs.CONTAMINATIONS}


def test_the_duplicate_study_specs_name_no_protected_table_and_match_the_generator():
    import sys

    sys.path[:0] = [str(ROOT), str(ROOT / "research")]
    import campaign_runner as cr

    from tools import duplicate_spec as ds

    folder = EV / "duplicates-2026-12-23"
    for name, spec in (
        ("study_spec_primary.json", ds.build()),
        ("study_spec_replicate.json", ds.build(ds.ms.REPLICATE_SEED)),
    ):
        stored = json.loads((folder / name).read_text())
        assert stored == spec
        assert not {p["group"] for p in stored["participations"]} & reserved()
        configs = [cr.config_for(row, stored) for row in cr.expand(stored)]
        assert len({c.digest() for c in configs}) == len(configs) == 36
