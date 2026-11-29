"""Offline scientific and analytical dashboard built from the KPI catalog (#186).

``build`` renders ``kpi_catalog.compute()`` into one self-contained HTML file: no network, no
external script, font or stylesheet, and no framework (the project has no frontend stack, so
nothing is added). The table is written statically, so it reads without JavaScript; a few lines of
script only hide rows that a filter (area, label, text) does not match. It is distinct from the
Grafana dashboards, which show live operational telemetry; this one shows archived project
indicators.

Every row carries a label from ``LABELS``, derived from its area and never chosen by hand:
``status`` (a count from the registry, not a result), ``demonstration`` (a local measurement) or
``exploratory`` (synthetic scenarios). The labels ``pilot`` and ``confirmatory`` exist in the
vocabulary but no indicator may use them yet: no pilot or confirmatory result exists, and ``build``
refuses a row that would claim one. A KPI without a source is shown as not available with its
reason, never as zero, and every ratio shows its numerator and denominator. Synthetic and archived
data only; no benchmark view; outside the scientific fingerprint (ADR-0001).
"""

from __future__ import annotations

import argparse
import html
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import kpi_catalog

VOCABULARY = ("status", "demonstration", "pilot", "exploratory", "confirmatory")
ALLOWED = ("status", "demonstration", "exploratory")
LABEL_BY_AREA = {
    "coverage": "status",
    "execution": "status",
    "faults": "status",
    "detectors": "status",
    "reproducibility": "status",
    "cost": "demonstration",
    "telemetry": "demonstration",
    "aiops": "exploratory",
    "quality": "status",
}
MEANING = {
    "status": "a count from the registry or the verification records; not a result",
    "demonstration": "a local measurement on one machine; not a general claim",
    "exploratory": "synthetic scenarios; not real operations and not a confirmed result",
}


def label(area: str) -> str:
    chosen = LABEL_BY_AREA.get(area)
    if chosen is None:
        raise ValueError(f"no label rule for area {area!r}")
    if chosen not in ALLOWED:
        raise ValueError(f"label {chosen!r} claims a result that does not exist yet")
    return chosen


def _value(entry: Mapping[str, Any]) -> str:
    if entry["status"] != "computed":
        return "not available"
    if entry["value"] is None:
        return "no value"
    if entry["unit"] == "ratio":
        return f"{entry['value']:.3f}"
    return f"{entry['value']:g} {entry['unit']}"


def _base(entry: Mapping[str, Any]) -> str:
    if entry["status"] != "computed":
        return html.escape(entry["reason"])
    denominator = "none" if entry["denominator"] is None else f"{entry['denominator']:g}"
    return f"{entry['numerator']:g} / {denominator}"


def rows(kpis: Mapping[str, Mapping[str, Any]]) -> list[dict[str, str]]:
    result = []
    for name in sorted(kpis):
        entry = kpis[name]
        tag = label(entry["area"])
        result.append(
            {
                "id": name,
                "area": entry["area"],
                "label": tag,
                "value": _value(entry),
                "base": _base(entry),
                "definition": entry.get("definition", entry.get("reason", "")),
            }
        )
    return result


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ETL anomaly benchmark: indicators</title>
<style>
:root {{ color-scheme: light dark; --b: #8884; --muted: #666; }}
body {{
  font: 15px/1.5 system-ui, sans-serif; margin: 1.5rem auto; max-width: 70rem; padding: 0 1rem;
}}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{
  border-bottom: 1px solid var(--b); padding: .4rem .5rem; text-align: left; vertical-align: top;
}}
td.num {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}
.tag {{
  border: 1px solid currentColor; border-radius: .6rem; font-size: .8rem; padding: 0 .5rem;
}}
.controls {{ display: flex; flex-wrap: wrap; gap: 1rem; margin: 1rem 0; }}
.note {{ color: var(--muted); }}
</style>
</head>
<body>
<h1>Project and platform indicators</h1>
<p class="note">Archived indicators of the thesis platform, generated {date}. Not the live
Grafana dashboards. Every row has a label; none is a pilot or confirmatory result, because
none exists.</p>
<dl>{legend}</dl>
<div class="controls">
<label>Area <select id="area"><option value="">all</option>{areas}</select></label>
<label>Label <select id="label"><option value="">all</option>{labels}</select></label>
<label>Search <input id="q" type="search"></label>
</div>
<table>
<caption class="note">Ratios show numerator / denominator; a missing source is
"not available", never zero.</caption>
<thead><tr><th>Indicator</th><th>Area</th><th>Label</th><th>Value</th>
<th>Numerator / denominator</th><th>Definition</th></tr></thead>
<tbody id="rows">
{body}
</tbody>
</table>
<script>
const filters = ["area", "label", "q"].map(id => document.getElementById(id));
function apply() {{
  const [area, label, q] = filters.map(f => f.value.toLowerCase());
  for (const row of document.querySelectorAll("#rows tr")) {{
    const ok = (!area || row.dataset.area === area) && (!label || row.dataset.label === label)
      && (!q || row.textContent.toLowerCase().includes(q));
    row.hidden = !ok;
  }}
}}
filters.forEach(f => f.addEventListener("input", apply));
</script>
</body>
</html>
"""


def render(kpis: Mapping[str, Mapping[str, Any]], date: str) -> str:
    table = rows(kpis)
    esc = html.escape
    body = "\n".join(
        f'<tr data-area="{esc(r["area"])}" data-label="{r["label"]}">'
        f'<th scope="row">{esc(r["id"])}</th>'
        f'<td>{esc(r["area"])}</td><td><span class="tag">{r["label"]}</span></td>'
        f'<td class="num">{esc(r["value"])}</td><td class="num">{r["base"]}</td>'
        f"<td>{esc(r['definition'])}</td></tr>"
        for r in table
    )
    areas = "".join(f"<option>{esc(a)}</option>" for a in sorted({r["area"] for r in table}))
    labels = "".join(f"<option>{t}</option>" for t in sorted({r["label"] for r in table}))
    legend = "".join(f"<dt>{t}</dt><dd>{esc(MEANING[t])}</dd>" for t in ALLOWED)
    return PAGE.format(date=esc(date), legend=legend, areas=areas, labels=labels, body=body)


def build(out: Path, date: str, kpis: Mapping[str, Mapping[str, Any]] | None = None) -> Path:
    out = Path(out)
    out.write_text(render(kpis if kpis is not None else kpi_catalog.compute(), date))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--date", required=True, help="date shown on the page (YYYY-MM-DD)")
    parser.add_argument("--kpis", type=Path, help="a kpi_catalog JSON file instead of computing")
    args = parser.parse_args(argv)
    kpis = json.loads(args.kpis.read_text()) if args.kpis else None
    build(args.output, args.date, kpis)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
