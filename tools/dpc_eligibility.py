"""Eligibility count on the Italian Civil Protection repository (issue #521).

Protocol: docs/roadmap/DPC_ELIGIBILITY_PROTOCOL_2026-12-27.md. Reads notes and history only; no
detector is run.

    python -m tools.dpc_eligibility --repo CLONE --out FILE
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import io
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from tools.jhu_pilot import stop_rule

VARIABLES = ("totale_casi", "deceduti", "dimessi_guariti", "tamponi")
NOTES = "note/dpc-covid19-ita-note.csv"
DAILY = re.compile(r"dati-regioni/dpc-covid19-ita-regioni-(\d{8})\.csv$")
FAULT = re.compile(r"duplicat|errore|errat|erroneamente|refuso", re.I)
CORRECTED = re.compile(r"n\.?\s*corrett[oi]\s*(?:è|e'|:)?\s*(\d[\d.]*)", re.I)
# the names a note uses, keyed by the name the data files use
REGIONS = {
    "Abruzzo": "abruzzo",
    "Basilicata": "basilicata",
    "Calabria": "calabria",
    "Campania": "campania",
    "Emilia-Romagna": "emilia[ -]romagna",
    "Friuli Venezia Giulia": "friuli",
    "Lazio": "lazio",
    "Liguria": "liguria",
    "Lombardia": "lombardia",
    "Marche": "marche",
    "Molise": "molise",
    "P.A. Bolzano": "bolzano",
    "P.A. Trento": "trento",
    "Piemonte": "piemonte",
    "Puglia": "puglia",
    "Sardegna": "sardegna",
    "Sicilia": "sicilia",
    "Toscana": "toscana",
    "Umbria": "umbria",
    "Valle d'Aosta": "valle d.?aosta",
    "Veneto": "veneto",
}
STARTS = re.compile(
    r"(?=\b(?:(?:la|alla|dalla)\s+)?(?:regione|p\.?\s?a\.|provincia autonoma)\b)", re.I
)


def segments(note: str) -> list[tuple[str, str]]:
    """(region, text) for each part of a note that names exactly one region."""
    out = []
    for part in STARTS.split(note):
        head = part[:80]
        found = [r for r, pattern in REGIONS.items() if re.search(pattern, head, re.I)]
        if found:
            out.append((found[0], part))
    return out


def fault_notes(text: str) -> list[tuple[dt.date, str, str]]:
    out = []
    for row in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        day = dt.date.fromisoformat(row["data"][:10])
        out += [(day, r, part) for r, part in segments(row["note"] or "") if FAULT.search(part)]
    return out


def number(value: str | None) -> int | None:
    digits = (value or "").replace(".", "").strip()
    return int(digits) if digits.isdigit() else None


def table(text: str) -> dict[str, dict[str, int | None]]:
    text = text.lstrip("\ufeff")
    # at least one published version uses semicolons
    delimiter = ";" if ";" in text.split("\n", 1)[0] else ","
    rows = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    out = {}
    for row in rows:
        out[row["denominazione_regione"]] = {
            v: int(float(row[v])) if row.get(v) else None for v in VARIABLES
        }
    return out


def marks(
    notes: list[tuple[dt.date, str, str]], versions: dict[dt.date, tuple[dict, dict]]
) -> list[dict[str, Any]]:
    """Primary marks from the notes and the (first, newest) version of each daily table."""
    found: dict[tuple[dt.date, str, str], dict[str, Any]] = {}
    for day, (first, newest) in versions.items():
        for region, values in first.items():
            dates = sorted(n for n, r, _ in notes if r == region and 0 <= (n - day).days <= 7)
            if not dates:
                continue
            for variable, value in values.items():
                later = newest.get(region, {}).get(variable)
                if value is not None and later is not None and value != later:
                    found[day, region, variable] = {
                        "route": "restated",
                        "incident": f"{region} {dates[0]}",
                        "published": value,
                        "corrected": later,
                    }
    for note_day, region, text in notes:
        match = CORRECTED.search(text)
        day = note_day - dt.timedelta(days=1)
        if not match or day not in versions:
            continue
        variable = "totale_casi"
        if re.search(r"decess|decedut", text, re.I):
            variable = "deceduti"
        elif re.search(r"guarit|dimess", text, re.I):
            variable = "dimessi_guariti"
        published = versions[day][0].get(region, {}).get(variable)
        corrected = number(match.group(1))
        if published is not None and corrected is not None and published != corrected:
            found[day, region, variable] = {
                "route": "stated",
                "incident": f"{region} {note_day}",
                "published": published,
                "corrected": corrected,
            }
    return [
        {"day": str(day), "region": region, "variable": variable} | mark
        for (day, region, variable), mark in sorted(found.items())
    ]


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, check=True, text=True
    )
    return done.stdout


def versions(repo: Path) -> dict[dt.date, tuple[dict, dict]]:
    """(first committed, newest) table of every daily regional file."""
    touched: dict[str, list[str]] = collections.defaultdict(list)
    log = git(repo, "log", "--no-renames", "--diff-filter=AM", "--format=@%H", "--name-only")
    commit = ""
    for line in log.splitlines():
        if line.startswith("@"):
            commit = line[1:]
        elif DAILY.match(line):
            touched[line].append(commit)  # newest first
    out = {}
    for path, commits in sorted(touched.items()):
        day = dt.datetime.strptime(DAILY.match(path).group(1), "%Y%m%d").date()
        first = table(git(repo, "show", f"{commits[-1]}:{path}"))
        newest = first if len(commits) == 1 else table(git(repo, "show", f"{commits[0]}:{path}"))
        out[day] = (first, newest)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    notes = fault_notes(git(args.repo, "show", f"HEAD:{NOTES}"))
    found = marks(notes, versions(args.repo))
    report = {
        "repository_commit": git(args.repo, "rev-parse", "HEAD").strip(),
        "fault_note_segments": len(notes),
        "routes": dict(collections.Counter(m["route"] for m in found)),
        "stop_rule": stop_rule(found),
        "marks": found,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
