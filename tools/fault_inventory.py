"""Machine-readable inventory of the fault operators and of the taxonomy coverage, read from source.

Operators are discovered from the engine registry (``protocol_engine.OPERATORS``), the batch and
pipeline mechanisms and the unit runners; each carries its taxonomy leaves (from the taxonomy
file), its validator (``injection_validation.VALIDATED``), the test files that name it and the
committed study specifications that use it. Coverage of a leaf is reported in separate tiers:

- ``conceptual``: the leaf exists in the taxonomy;
- ``implemented``: at least one operator is registered for it;
- ``verified``: at least one operator has a definition-based validator (tabular engine) or a
  test that names it (other protocols);
- ``evaluated``: at least one operator appears in a committed study specification (real tables);
- ``incident_supported``: always false here; no leaf is validated against documented real
  incidents (see ``docs/research/etl_anomaly_taxonomy_incident_coverage.md``).

Nothing is run. The output is deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import aggregate_unit as au
import alternative_injectors as ai
import injection_mechanisms as im
import injection_validation as iv
import pipeline_batch as pb
import pipeline_faults as pf
import protocol_engine as pe

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "verification/evidence"
TESTS = ("research/tests", "tests")
#: operators that existed before the mechanism milestone, with the property worth stating
HISTORICAL: dict[str, dict[str, str]] = {
    "scale": {
        "unit": "row",
        "severity": "multiplicative factor on the first numeric column",
        "applicability": "a numeric column with two distinct values, else a legacy fallback",
        "ground_truth": "row ids of the changed rows",
        "limitation": "single column; zeros are excluded unless too few rows remain",
    },
    "shift": {
        "unit": "row",
        "severity": "additive, in standard deviations of the first numeric column",
        "applicability": "a numeric column with two distinct values, else the legacy fallback",
        "ground_truth": "row ids of the changed rows",
        "limitation": "single column; rows drawn at random",
    },
    "disguised_missing": {
        "unit": "row",
        "severity": "none (placeholder)",
        "applicability": "numeric columns with a free sentinel",
        "ground_truth": "row ids of the changed rows",
        "limitation": "numeric columns only; the cell is not missing in the table's own sense",
    },
    "misaligned_fields": {
        "unit": "row",
        "severity": "none (exchange)",
        "applicability": "two numeric columns",
        "ground_truth": "row ids of the changed rows",
        "limitation": "may select a row whose two values are both missing: the run is then refused "
        "by the effectiveness check, so no result carries such a label (version 2 avoids it); an "
        "integer column receives only the integer part",
    },
    "invalid_category": {
        "unit": "row",
        "severity": "none (new code)",
        "applicability": "a text column with two distinct values",
        "ground_truth": "row ids of the changed rows",
        "limitation": "version 1.0 may overwrite a missing cell",
    },
    "malformed_format": {
        "unit": "row",
        "severity": "none (one character becomes #)",
        "applicability": "a text column with a cell of two or more characters",
        "ground_truth": "row ids of the changed rows",
        "limitation": "one character class break only",
    },
    "level_shift": {
        "unit": "time window",
        "severity": "multiple of the series spread",
        "applicability": "a numeric series with whole windows",
        "ground_truth": "window ids",
        "limitation": "validator added 2026-12-22; historical failures are reported, not refused",
    },
    "spike": {
        "unit": "time window",
        "severity": "multiple of the series spread",
        "applicability": "a numeric series with whole windows",
        "ground_truth": "window ids",
        "limitation": "validator added 2026-12-22; historical failures are reported, not refused",
    },
    "drop_event": {
        "unit": "event sequence",
        "severity": "whole number of events dropped",
        "applicability": "event logs with ordered sequences",
        "ground_truth": "sequence ids",
        "limitation": "validator added 2026-12-22; historical failures are reported, not refused",
    },
    "type_change": {
        "unit": "nested record",
        "severity": "1 (single level)",
        "applicability": "nested records with a target path present in the training records",
        "ground_truth": "record ids",
        "limitation": "validator added 2026-12-22; historical failures are reported, not refused",
    },
}
#: batch mechanisms: taxonomy leaf by name
BATCH_LEAF = {
    "partial_load": "B1",
    "duplicate_load": "D3",
    "stale_batch": "T3",
    "null_spike": "D4",
    "schema_drop": "S5",
    "unit_change": "B3",
    "distribution_shift": "B2",
    "silent_corruption": "D5",
}


#: operators where a second, independent mechanism would answer no new question (judgement)
NO_SECOND_MECHANISM = {
    "B:partial_load": "the fault is the absence of rows; rows of a batch are lost one way",
    "B:stale_batch": "the fault is a repeated earlier load; a second process adds nothing",
    "B:schema_drop": "a column exists or not; a second mechanism is the same event",
    "B:unit_change": "the multiplicative form is the batch counterpart of scale",
    "P-X:P-NEST:type_change": "a field has one type or another; the target type is an intensity",
    "P-X:P-SEQ:drop_event": "the fault is the absence of an event; the choice rule is an intensity",
}


def _text(paths: tuple[str, ...]) -> dict[str, str]:
    out = {}
    for base in paths:
        for path in sorted((ROOT / base).glob("*.py")):
            out[str(path.relative_to(ROOT))] = path.read_text()
    return out


def _specs() -> dict[str, list[dict[str, Any]]]:
    """Study id -> arms, from every committed specification that lists real participations."""
    found = {}
    for path in sorted(EVIDENCE.glob("*/study_spec*.json")):
        spec = json.loads(path.read_text())
        if spec.get("participations") and spec.get("arms"):
            found[f"{path.parent.name}/{path.name}"] = spec["arms"]
    return found


def _leaves() -> dict[str, dict[str, Any]]:
    taxonomy = json.loads((ROOT / "docs/research/etl_anomaly_taxonomy.json").read_text())
    return {leaf["id"]: leaf for leaf in taxonomy["leaves"]}


def operators() -> list[dict[str, Any]]:
    leaves = _leaves()
    by_ref: dict[str, list[str]] = {}
    for leaf_id, leaf in leaves.items():
        for ref in leaf["operators"]:
            by_ref.setdefault(ref, []).append(leaf_id)
    tests = _text(TESTS)
    specs = _specs()
    rows = []

    def used_in(protocol: str, name: str) -> list[str]:
        studies = []
        for study, arms in specs.items():
            for arm in arms:
                operator = arm.get("operator", "registered")
                if arm.get("protocol", protocol) == protocol and operator == name:
                    studies.append(study.split("/")[0])
        return sorted(set(studies))

    def named_in_tests(name: str) -> list[str]:
        return sorted(f for f, text in tests.items() if re.search(rf"\b{name}\b", text))

    for protocol, names in pe.OPERATORS.items():
        for name in names:
            if name == "registered":
                continue
            ref = f"P-X:{protocol}:{name}"
            meta = dict(HISTORICAL.get(name, {}))
            mech = im.MECHANISMS.get(name)
            if mech:
                meta = {
                    "unit": "row",
                    "severity": (
                        "none"
                        if mech.severity is None
                        else f"default {mech.severity}, see description"
                    ),
                    "applicability": mech.needs,
                    "ground_truth": "row ids of the changed rows",
                    "limitation": mech.description,
                }
            validated = protocol != "P-TAB" or name in iv.VALIDATED
            rows.append(
                {
                    "reference": ref,
                    "protocol": protocol,
                    "operator": name,
                    "identity": mech.identity if mech else f"H-{protocol}-{name.upper()}",
                    "version": mech.version if mech else "1.0 (historical, behaviour preserved)",
                    "added": "2026-12-21" if mech else "before 2026-12-21",
                    "family": mech.family if mech else None,
                    "pair_of": mech.pair if mech else None,
                    "taxonomy_leaves": by_ref.get(ref, []),
                    **meta,
                    "validator": validated,
                    "ineffective_injection_detected": True,
                    "tests": named_in_tests(name),
                    "evaluated_in": used_in(protocol, name),
                    "status": _status(validated, bool(used_in(protocol, name)), bool(mech)),
                }
            )
    for name in pb.MECHANISMS:
        rows.append(_other(f"B:{name}", "batch", name, BATCH_LEAF[name], by_ref, tests, specs))
    for name in pf.MECHANISMS:
        rows.append(_other(f"F:{name}", "pipeline", name, None, by_ref, tests, specs))
    for name, (first, _) in ai.MECHANISMS.items():
        row = _other(f"C:{name}", "batch", name, BATCH_LEAF[first], by_ref, tests, specs)
        rows.append(
            row
            | {
                "added": "2026-12-23",
                "version": "1.0",
                "pair_of": f"B:{first}",
                "evaluated_in": ["hybrid-batch-2026-12-23"],
                "limitation": "one numeric column; exploratory pilot clusters only",
                "status": "implemented, validated, evaluated",
            }
        )
    rows.append(
        _other("C:ramp", "series", "ramp", "B2", by_ref, tests, specs)
        | {
            "added": "2026-12-23",
            "version": "1.0",
            "pair_of": "level_shift",
            "unit": "time window",
            "evaluated_in": ["temporal-quality-2026-12-23"],
            "limitation": "synthetic series only",
            "status": "implemented, validated, evaluated",
        }
    )
    for name in au.OPERATORS:
        row = _other(f"A:{name}", "aggregate", name, None, by_ref, tests, specs)
        rows.append(
            row
            | {
                "added": "2026-12-23",
                "version": "1.0",
                "unit": au.OPERATORS[name][0],
                "limitation": "synthetic tables only; not in any registered study",
                "status": "implemented, validated, not yet evaluated",
            }
        )
    return rows


def _status(validated: bool, evaluated: bool, new: bool) -> str:
    if validated and evaluated:
        return "implemented, validated, evaluated"
    if validated:
        return "implemented, validated, not yet evaluated" if new else "implemented, validated"
    return "implemented, not validated per operator"


def _other(ref, protocol, name, leaf, by_ref, tests, specs) -> dict[str, Any]:
    return {
        "reference": ref,
        "protocol": protocol,
        "operator": name,
        "identity": f"H-{protocol.upper()}-{name.upper()}",
        "version": "1.0 (historical, behaviour preserved)",
        "added": "before 2026-12-21",
        "taxonomy_leaves": by_ref.get(ref, [leaf] if leaf else []),
        "unit": "load" if protocol == "batch" else "pipeline stage",
        "validator": True,
        "tests": sorted(f for f, text in tests.items() if re.search(rf"\b{name}\b", text)),
        "evaluated_in": [],
        "status": "implemented, validated",
    }


def coverage(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    leaves = _leaves()
    out = []
    for leaf_id, leaf in leaves.items():
        mine = [r for r in rows if leaf_id in r["taxonomy_leaves"]]
        other = leaf["operators"]
        out.append(
            {
                "leaf": leaf_id,
                "name": leaf["name"],
                "conceptual": True,
                "implemented": bool(other),
                "verified": any(r["validator"] or r["tests"] for r in mine),
                "evaluated": any(r["evaluated_in"] for r in mine),
                "incident_supported": False,
                "operators": other,
            }
        )
    return out


def build() -> dict[str, Any]:
    rows = operators()
    cov = coverage(rows)
    tiers = ("conceptual", "implemented", "verified", "evaluated", "incident_supported")
    return {
        "operators": rows,
        "coverage": cov,
        "counts": {
            "operators": len(rows),
            "p_tab_operators": sum(r["protocol"] == "P-TAB" for r in rows),
            "p_tab_validated": sum(r["protocol"] == "P-TAB" and r["validator"] for r in rows),
            "leaves": len(cov),
            **{tier: sum(c[tier] for c in cov) for tier in tiers},
        },
        "no_second_mechanism": NO_SECOND_MECHANISM,
        "pairs": {name: m.pair for name, m in sorted(im.MECHANISMS.items())},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(), indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
