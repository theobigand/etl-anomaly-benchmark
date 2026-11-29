"""Build the portfolio case study from its template, with every figure taken from an output (#190).

The template holds placeholders, never numbers: ``{kpi:<id>}`` is a KPI of ``kpi_catalog`` shown as
its value with numerator and denominator (or "not available" with the reason), ``{case:<path>}``
is a value of the scripted investigation ``case_study.investigate`` addressed by a dotted path, and
``{snapshot}`` is the date given. A placeholder that does not resolve is an error, so a removed KPI
or a renamed field cannot leave a stale or invented figure behind. Synthetic and archived data only;
outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import case_study
import kpi_catalog

PLACEHOLDER = re.compile(r"\{(kpi|case|snapshot)(?::([A-Za-z0-9_.]+))?\}")
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "docs" / "portfolio" / "CASE_STUDY.template.md"


def kpi_text(entry: Mapping[str, Any]) -> str:
    if entry["status"] != "computed":
        return f"not available ({entry['reason']})"
    unit = entry["unit"]
    if entry["value"] is None:
        return "no value"
    if unit == "ratio":
        return f"{entry['value']:.3f} ({entry['numerator']:g} / {entry['denominator']:g})"
    return f"{entry['value']:g} {unit}"


def case_value(record: Mapping[str, Any], path: str) -> str:
    value: Any = record
    for part in path.split("."):
        if not isinstance(value, Mapping) or part not in value:
            raise KeyError(f"the investigation has no value {path!r}")
        value = value[part]
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value).replace("_", " ")


def render(
    template: str,
    kpis: Mapping[str, Mapping[str, Any]],
    case: Mapping[str, Any],
    snapshot: str,
) -> str:
    def substitute(match: re.Match[str]) -> str:
        kind, key = match.group(1), match.group(2)
        if kind == "snapshot":
            return snapshot
        if kind == "kpi":
            if key not in kpis:
                raise KeyError(f"the KPI catalog has no KPI {key!r}")
            return kpi_text(kpis[key])
        return case_value(case, key)

    return PLACEHOLDER.sub(substitute, template)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--date", required=True)
    args = parser.parse_args(argv)
    text = render(TEMPLATE.read_text(), kpi_catalog.compute(), case_study.investigate(), args.date)
    args.output.write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
