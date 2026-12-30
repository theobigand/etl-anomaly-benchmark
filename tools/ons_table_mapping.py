"""Accounting relations read from the structure of the statistics office's published tables.

Protocol: docs/roadmap/ONS_MAPPING_PROTOCOL_2026-12-30.md. No incident file is read here.
Needs openpyxl and xlrd, which the project does not depend on:

    uv run --with openpyxl --with xlrd python -m tools.ons_table_mapping --tables DIR --out FILE
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from tools.ons_constraint_study import residuals

CDID = re.compile(r"^(?=.*[A-Z])[A-Z0-9]{4}$")
ESA = re.compile(r"^(AF|[BDPFK])\.\d+[A-Z]?(N\d+)?$", re.I)
QNA_MONEY = re.compile(r"^(A2|C1|C2|D|E[1-4]|F\w*|G\d|H\d|K\d|M) ")

# Quarterly national accounts tables, current prices only: chained volumes are not additive.
QNA = [
    ("C1", "YBIL", "ABJQ HAYE NMRP NPQS CAEX NPJQ", ""),
    ("C1", "ABMF", "YBIL IKBH", ""),
    ("C1", "YBHA", "ABMF IKBI GIXM", "+-+"),
    ("C1", "IKBJ", "IKBH IKBI", "+-"),
    ("A2", "ABML", "YBHA NTAP", "+-"),
    ("D", "DTWM", "DTWL DTWP", ""),
    ("D", "CGBZ", "CAER NHCZ CAEQ", ""),
    ("D", "CGCB", "DTWM CGBZ CGBX", ""),
    ("D", "CMVL", "NTAB AAXW", "+-"),
    ("D", "YBHA", "CGCB CMVL GIXQ", ""),
    ("F1a", "NPQS", "NPEK RPZG L62R L62S L62T L62U", ""),
    ("F1b", "NPQS", "TLPX TLPW GGAE EQED TLPK", ""),
    ("G1", "NZTP", "FAGF FADY FALR", ""),
    ("G1", "CAEX", "FAHS NZTP FAGI FBHE FAHA CWVD", ""),
    ("H1", "IKBH", "BOKG IKBB", ""),
    ("H1", "IKBI", "BOKH IKBC", ""),
    ("H1", "BOKI", "BOKG BOKH", "+-"),
    ("H1", "IKBD", "IKBB IKBC", "+-"),
    ("H1", "IKBJ", "BOKI IKBD", ""),
    ("H3", "BOKI", "BOKG BOKH", "+-"),
    ("H3", "BOKG", "L87M L87S", ""),
    ("H3", "BOKH", "L87O L87U", ""),
    ("H3", "FSIE", "FSIK FSIH", "+-"),
    ("H3", "FSIK", "FSL7 FSL4", ""),
    ("H3", "FSIH", "FSL8 FSL5", ""),
    ("H3", "L87K", "L87M L87O", "+-"),
    ("H3", "L87Q", "L87S L87U", "+-"),
    ("K1", "NMRP", "KSP4 KSP3 KSP7 KSP6 KSP5 KSQ2 KSQ3", ""),
]


def period(label) -> str:
    """'1997', '1997 Q1' or a three-month label, however the table writes it."""
    text = str(label).strip()
    text = re.sub(r"^(\d{4})\.0$", r"\1", text)
    text = re.sub(r"^Q([1-4]) (\d{4})$", r"\2 Q\1", text)
    return re.sub(r"^(\d{4}) ?Q([1-4])$", r"\1 Q\2", text)


def sheets(path: Path):
    if path.suffix == ".xlsx":
        import openpyxl

        for sheet in openpyxl.load_workbook(path, data_only=True).worksheets:
            yield sheet.title, [list(r) for r in sheet.iter_rows(values_only=True)]
    else:
        import xlrd

        for sheet in xlrd.open_workbook(path).sheets():
            yield sheet.name, [sheet.row_values(i) for i in range(sheet.nrows)]


def id_rows(rows: list) -> list[int]:
    """The rows that carry series identifiers; one sheet may hold several tables."""
    return [
        i
        for i, row in enumerate(rows)
        if sum(bool(CDID.match(str(c).strip())) for c in row[1:]) >= 3
    ]


def table(rows: list, start: int, end: int) -> pd.DataFrame:
    columns = {j: str(c).strip() for j, c in enumerate(rows[start]) if CDID.match(str(c).strip())}
    out: dict[str, dict] = {name: {} for name in columns.values()}
    for row in rows[start + 1 : end]:
        label = period(row[0]) if row else ""
        if not re.match(r"(\d{4}|[A-Z][a-z]{2}-)", label):
            continue
        for j, name in columns.items():
            if j < len(row) and isinstance(row[j], (int, float)):
                out[name].setdefault(label, float(row[j]))
    return pd.DataFrame(out)


def relation(kind: str, whole: str, parts: list[str], source: str, signs: str = "") -> dict:
    values = [-1 if s == "-" else 1 for s in signs] or [1] * len(parts)
    return {"kind": kind, "series": whole, "parts": parts, "signs": values, "source": source}


def esa_relations(name: str, codes: list[str], sides: list[str], ids: list[str]) -> list[dict]:
    """A column is the sum of the columns whose transaction code extends its own by one level,
    on the same side of the account (resources, uses, assets or liabilities)."""
    halves: dict[str, dict[str, str]] = {}
    for code, side, series in zip(codes, sides, ids, strict=False):
        if ESA.match(code) and CDID.match(series):
            halves.setdefault(side.lower().rstrip("s"), {}).setdefault(code.upper(), series)
    out = []
    for side, present in halves.items():
        for parent, whole in present.items():
            below = [c for c in present if c != parent and c.startswith(parent)]
            children = [c for c in below if not any(c != o and c.startswith(o) for o in below)]
            if len(children) >= 2:
                parts = [present[c] for c in children]
                source = f"UKEA {name} {parent} {side}"
                out.append(relation("classification", whole, parts, source))
    return out


def coicop_relations(name: str, rows: list, start: int) -> list[dict]:
    codes: dict[str, str] = {}
    for j, c in enumerate(rows[start]):
        series = str(c).strip()
        labels = [str(rows[k][j]).strip() for k in range(start) if j < len(rows[k]) and rows[k][j]]
        if CDID.match(series) and labels:
            codes.setdefault(labels[-1], series)
    out = []
    for code, series in codes.items():
        parts = [s for c, s in codes.items() if "." in c and c.rsplit(".", 1)[0] == code]
        if parts:
            out.append(relation("classification", series, parts, f"{name} COICOP {code}"))
    for whole, names in (
        ("NAT", ("TOUR", "0")),
        ("0", tuple(f"{n:02d}" for n in range(1, 13))),
        ("TG", ("TD", "TSD", "TND")),
        ("0", ("TG", "TS")),
    ):
        if whole in codes and all(n in codes for n in names):
            parts = [codes[n] for n in names]
            out.append(relation("classification", codes[whole], parts, f"{name} {whole}"))
    return out


def labour_relations(books: dict[str, list]) -> list[dict]:
    """Labour Force Survey tables: status, age and sex add up."""
    out = []
    ids = {}
    for key, rows in books.items():
        ids[key] = [str(c).strip() for c in rows[id_rows(rows)[0]]]
    for key in ("A01 1", "A02 People", "A02 Men", "A02 Women"):
        row = ids[key]
        for first in (1, 10):  # aged 16 and over, aged 16 to 64
            total, active, employed, unemployed, inactive = row[first : first + 5]
            out.append(relation("labour_force", total, [active, inactive], key))
            out.append(relation("labour_force", active, [employed, unemployed], key))
    for first in (1, 10):
        for column in range(first, first + 5):
            parts = [ids["A02 Men"][column], ids["A02 Women"][column]]
            out.append(relation("labour_force", ids["A02 People"][column], parts, "A02 sex"))
    row = ids["A01 2"]
    for first in (1, 9, 17, 25, 33, 41, 49, 57):  # employment, unemployment, activity
        employed, unemployed, active = row[first], row[first + 2], row[first + 4]
        out.append(relation("labour_force", active, [employed, unemployed], "A01 2 status"))
    for offset in (0, 2, 4, 6):  # employment, unemployment, activity, inactivity
        ages = [row[first + offset] for first in (17, 25, 33, 41, 49, 57)]
        out.append(relation("labour_force", row[1 + offset], ages, "A01 2 ages 16+"))
        out.append(relation("labour_force", row[9 + offset], ages[:-1], "A01 2 ages 16-64"))
    return out


def build(directory: Path) -> dict:
    relations: list[dict] = []
    flows: set[str] = set()
    tables: list[pd.DataFrame] = []
    books: dict[str, list] = {}
    for path in sorted(directory.glob("*.xls*")):
        for name, rows in sheets(path):
            starts = id_rows(rows)
            if not starts:
                continue
            if path.name.startswith("a01") and name in ("1", "2"):
                books[f"A01 {name}"] = rows
            elif path.name.startswith("a02") and name in ("People", "Men", "Women"):
                books[f"A02 {name}"] = rows
            for start, end in zip(starts, [*starts[1:], len(rows)], strict=True):
                frame = table(rows, start, end)
                if path.name.startswith(("a01", "a02")):
                    frame = (frame / 1000).round()  # persons on file; published in thousands
                tables.append(frame)
                if path.name.startswith(("cpsaq", "cpnsaq")):
                    if re.match(r"\d", name) and re.search(r"CS|CN", name):
                        relations += coicop_relations(name, rows, start)
                        flows |= set(frame.columns)
                elif path.name.startswith("quarterly"):
                    if QNA_MONEY.match(name + " "):
                        flows |= set(frame.columns)
                elif path.name.startswith("ukea"):
                    heading = " ".join(str(c) for row in rows[:4] for c in row if c).lower()
                    if "£ million" in heading and "balance sheet" not in heading:
                        flows |= set(frame.columns)
                    head = {str(r[0]).strip(): r for r in rows[max(start - 4, 0) : start] if r}
                    side = next(
                        (r for k, r in head.items() if k.lower().startswith(("resource", "asset"))),
                        None,
                    )
                    if "ESA code" in head:
                        codes = [str(c).strip() for c in head["ESA code"]]
                        sides = [str(c) for c in side] if side else [""] * len(codes)
                        ids = [str(c).strip() for c in rows[start]]
                        relations += esa_relations(name, codes, sides, ids)
    relations += labour_relations(books)
    relations += [relation("classification", w, p.split(), f"QNA {s}", g) for s, w, p, g in QNA]
    relations += [{"kind": "temporal_sum", "series": s} for s in sorted(flows)]

    # Transcription check on the producer's own tables: a relation they contradict was misread.
    merged = tables[0]
    for frame in tables[1:]:
        merged = merged.combine_first(frame) if not frame.empty else merged
    kept, dropped, seen = [], [], set()
    for item in relations:
        key = (item["kind"], item["series"], tuple(item.get("parts", ())))
        if key in seen:
            continue
        seen.add(key)
        names = [item["series"], *item.get("parts", [])]
        if not set(names) <= set(merged.columns):
            dropped.append(item | {"reason": "series absent from the tables"})
            continue
        # one table that holds every series is the fairest test; otherwise the tables combined
        holding = [t[names] for t in tables if set(names) <= set(t.columns)] or [merged[names]]
        ratios = [residuals(t, [item])[item["kind"]].to_numpy() for t in holding if len(t)]
        if any(np.nan_to_num(r).max(initial=0) > 1 for r in ratios):
            dropped.append(item | {"reason": "contradicted by the reference table"})
        else:
            kept.append(item | {"checked": any((~np.isnan(r)).any() for r in ratios)})
    return {
        "tables": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.glob("*.xls*"))
        },
        "relations": kept,
        "dropped": dropped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tables", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    out = build(args.tables)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(len(out["relations"]), "kept", len(out["dropped"]), "dropped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
