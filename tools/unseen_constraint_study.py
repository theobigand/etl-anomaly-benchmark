"""Documented constraints on natural faults not read before.

Protocol: docs/roadmap/SEMANTIC_CONSTRAINTS_UNSEEN_PROTOCOL_2026-12-30.md.
The identity rules below were written from series titles only, before any value was read.

    python -m tools.unseen_constraint_study --files DIR --out FILE
"""

from __future__ import annotations

import argparse
import json
import re
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from tools import ons_constraint_study as cons
from tools import ons_detector_study as det
from tools import ons_incident_study as ons
from tools import ons_mapping_study as study
from tools.unseen_constraint_cases import CASES

SEED = 20261230
DECLARED = ("codes", "identities")
NOT_ADDITIVE = re.compile(
    r"index|%|percent|ratio|rate|growth|deflator|CVM|chained|per annum|ULC", re.I
)
SIDES = (
    (r"BOP:EX\b|\bExports\b|\(Credits\)|\bCredits\b", 0),
    (r"BOP:IM\b|\bImports\b|\(Debits\)|\bDebits\b", 1),
    (r"BOP:BAL\b|\bBalance\b", 2),
)
SITC = re.compile(r"^(.*?BOP:(?:EX|IM|BAL):(?:SA|NSA)):.*\bSITC ?(\d+)\)?\s*$")
UNIT = re.compile(r"\s*:?\s*£ ?(?:m|bn|million)\b.*$|\s*\(£ ?(?:m|bn|million)\).*$", re.I)


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip(" :").lower()


def relation(total: str, parts: list[str], signs=None) -> dict:
    found = {"kind": "classification", "series": total, "parts": parts}
    return found | ({"signs": signs} if signs else {})


def codes(titles: dict[str, str]) -> list[dict]:
    """A SITC code is the sum of the codes one digit below it, same flow and adjustment."""
    groups: dict[str, dict[str, str]] = defaultdict(dict)
    for series, title in titles.items():
        match = SITC.match(title)
        if match and not NOT_ADDITIVE.search(title):
            groups[squash(match.group(1))][match.group(2)] = series
    out = []
    for by_code in groups.values():
        for code, total in by_code.items():
            parts = [
                s for c, s in by_code.items() if len(c) == len(code) + 1 and c.startswith(code)
            ]
            if len(parts) > 1:
                out.append(relation(total, parts))
    return out


def balances(titles: dict[str, str]) -> list[dict]:
    """Balance = credits minus debits (exports minus imports), titles equal but for that word."""
    groups: dict[str, dict[int, str]] = defaultdict(dict)
    for series, title in titles.items():
        hits = [(p, side) for p, side in SIDES if re.search(p, title)]
        if len(hits) == 1 and not NOT_ADDITIVE.search(title):
            pattern, side = hits[0]
            groups[squash(re.sub(pattern, " § ", title, count=1))][side] = series
    return [relation(g[2], [g[0], g[1]], [1, -1]) for g in groups.values() if len(g) == 3]


def public_sector(titles: dict[str, str]) -> list[dict]:
    """Receipt and expenditure totals by title segment; borrowing = deficit + investment."""
    out = []
    plain = {s: squash(UNIT.sub("", t)) for s, t in titles.items() if not NOT_ADDITIVE.search(t)}
    by_name = {name: s for s, name in plain.items()}
    for name, series in by_name.items():
        head, _, last = name.rpartition(": ")
        total = re.fullmatch(r"total (current receipts|current expenditure)", last)
        stem = f"{head}: {total.group(1)}" if total else name
        parts = [
            s
            for n, s in by_name.items()
            if n.startswith(stem + ": ") and ": " not in n[len(stem) + 2 :] and "of which" not in n
        ]
        if len(parts) > 1:
            out.append(relation(series, parts))
        borrowing = re.fullmatch(r"(.*)net borrowing(.*)", name)
        if borrowing:
            before, after = borrowing.groups()
            deficit = by_name.get(f"{before}current budget deficit{after}")
            investment = by_name.get(f"{before}net investment{after}")
            if deficit and investment:
                out.append(relation(series, [deficit, investment]))
    return out


def claimants(titles: dict[str, str]) -> list[dict]:
    """People = men + women; vacancies total = sum over enterprise size."""
    by_name = {squash(t): s for s, t in titles.items()}
    out = []
    for name, series in by_name.items():
        if ": people :" in name and "%" not in name and "percentage" not in name:
            parts = [by_name.get(name.replace(": people :", f": {w} :")) for w in ("men", "women")]
            if all(parts):
                out.append(relation(series, parts))
    size = [s for n, s in by_name.items() if n.startswith("uk vacancies by size of enterprise")]
    total = by_name.get("uk vacancies (thousands) - total")
    if total and len(size) > 1:
        out.append(relation(total, size))
    return out


def capital(titles: dict[str, str]) -> list[dict]:
    """Current-price stock of all industries = sum of industries, else same dimensions."""
    groups: dict[str, dict[str, str]] = defaultdict(dict)
    for series, title in titles.items():
        match = re.match(r"(.*): Ind (.*): CP\s*$", title)
        if match:
            groups[squash(match.group(1))][match.group(2).strip()] = series
    out = []
    for by_industry in groups.values():
        total = by_industry.pop("TOTAL", None)
        sections = [s for name, s in by_industry.items() if re.match(r"[A-U]+\b", name)]
        if total and len(sections) > 1:
            out.append(relation(total, sections))
    return out


def declared(dataset: str, titles: dict[str, str]) -> dict[str, list[dict]]:
    identities = balances(titles)
    if dataset == "publicsectorfinances":
        identities += public_sector(titles)
    if dataset == "claimantcountandvacanciesdataset":
        identities += claimants(titles)
    if dataset == "capitalstock":
        identities += capital(titles)
    return {"codes": codes(titles), "identities": identities}


def temporal(table: pd.DataFrame) -> dict[tuple[str, str, str], pd.DataFrame]:
    """Per (frequency, sum or mean), (year by series) |annual - parts| / rounding bound."""
    unit = cons.units(table)
    annual = table[ons.frequency(table.index) == "A"]
    annual.index = ons.years(annual.index)
    out = {}
    for freq, count in (("Q", 4), ("M", 12)):
        part = table[ons.frequency(table.index) == freq]
        if not len(part):
            continue
        groups = part.groupby(ons.years(part.index))
        full = (groups.count() == count).reindex(annual.index, fill_value=False)
        for how, whole, width in (
            ("sum", groups.sum(), count + 1),
            ("mean", groups.mean(), 2),
        ):
            gap = (annual - whole.reindex(annual.index)).abs().where(full)
            out[freq, how, "ratio"] = gap / (0.5 * unit * width)
    return out


def inferred(before: pd.DataFrame) -> list[tuple[str, str, str]]:
    """(series, frequency, kind) the preceding release satisfies in every evaluable year."""
    out, taken = [], set()
    for (freq, how, _), ratio in temporal(before).items():
        ok = (ratio.count() >= 5) & ~(ratio > 1).any()
        for series in ratio.columns[ok]:
            if (series, freq) not in taken:
                taken.add((series, freq))
                out.append((series, freq, how))
    return out


def temporal_frame(table: pd.DataFrame, found: list[tuple[str, str, str]]) -> pd.DataFrame:
    """Residual ratio on every cell of the faulty table that takes part; NaN elsewhere."""
    out = np.full(table.shape, np.nan)
    ratios = temporal(table)
    column = {name: i for i, name in enumerate(table.columns)}
    freqs = ons.frequency(table.index)
    years = ons.years(table.index)
    for series, freq, how in found:
        if series not in column or (freq, how, "ratio") not in ratios:
            continue
        for year, ratio in ratios[freq, how, "ratio"][series].dropna().items():
            rows = (years == year) & np.isin(freqs, ["A", freq])
            out[rows, column[series]] = np.fmax(out[rows, column[series]], ratio)
    return pd.DataFrame(out, index=table.index, columns=table.columns)


def residual_frames(
    table: pd.DataFrame, rels: list[dict], history: list
) -> dict[str, pd.DataFrame]:
    present = [r for r in rels if set(study.names(r)) <= set(table.columns)]
    values = cons.residuals(table, present)["classification"] if present else np.nan
    return {
        "relations": pd.DataFrame(values, index=table.index, columns=table.columns),
        "temporal": temporal_frame(table, history),
    }


def evaluate(case: dict, text: str, titles: dict, tables: dict) -> dict:
    version = case["version"]
    out = {"key": case["key"], "group": case["group"]}
    earlier = [tables[v] for v in sorted(tables) if v < version]
    if version not in tables or version + 1 not in tables or not earlier:
        return out | {"held": False}
    faulty, right, before = tables[version], tables[version + 1], earlier[-1]
    _, moved, _, _, _, wrong = ons.labels(case, text, faulty, right)
    cells = int(wrong.to_numpy().sum())
    out |= {"held": True, "wrong_values": cells}
    if not cells:
        return out
    shared = faulty.notna() & right.reindex(index=faulty.index, columns=faulty.columns).notna()
    index = faulty.stack().index
    positive = index[wrong.stack().reindex(index).to_numpy(dtype=bool)]
    negative = index[(shared & ~moved).stack().reindex(index).to_numpy(dtype=bool)]

    # previous-release check: change from the preceding release over its largest earlier change
    past = [ons.change(b, a).max() for a, b in zip(earlier[:-1], earlier[1:], strict=True)]
    usual = pd.concat(past, axis=1).max(axis=1).reindex(faulty.columns) if past else None
    history_score = (
        (ons.change(faulty, before) / usual.where(usual > 0)).stack().reindex(index).fillna(0)
        if past
        else None
    )

    found = declared(case["dataset"], titles)
    all_declared = found["codes"] + found["identities"]
    kept_on_history = [r for r in all_declared if study.holds(before, r)]
    periods = inferred(before)
    arms = {
        "kept": (all_declared, periods),
        "dropped": (kept_on_history, periods),
        "declared only": (all_declared, []),
    }
    out["relations"] = {k: len(v) for k, v in found.items()} | {
        "broken on the preceding release": len(all_declared) - len(kept_on_history),
        "period aggregations": len(periods),
    }
    out["arms"] = {}
    for arm, (rels, history) in arms.items():
        now = residual_frames(faulty, rels, history)
        fixed = residual_frames(
            right.reindex(index=faulty.index, columns=faulty.columns), rels, history
        )
        state = study.status(now, positive, faulty)
        then = study.status(fixed, positive, faulty)
        score = np.fmax(now["relations"].to_numpy(), now["temporal"].to_numpy())
        score = pd.DataFrame(score, faulty.index, faulty.columns).fillna(0).stack(future_stack=True)
        pos, neg = score.reindex(positive).to_numpy(), score.reindex(negative).to_numpy()
        false = float(np.mean(neg > 1)) if len(neg) else np.nan
        row = {
            "coverage": float(np.mean(state != "unavailable")),
            "violated": float(np.mean(state == "broken")),
            "specific": float(np.mean((state == "broken") & (then == "preserved"))),
            "false_alerts": false,
            "localisation": study.localisation(pos, neg, 1.0),
        }
        if history_score is not None and len(neg):
            cut = np.quantile(history_score.reindex(negative).to_numpy(), 1 - false)
            row["history_recall_same_rate"] = float(
                np.mean(history_score.reindex(positive).to_numpy() > cut)
            )
        out["arms"][arm] = row
    return out


def summarise(incidents: list[dict], arm: str) -> dict:
    rows = pd.DataFrame(
        [{"group": i["group"]} | i["arms"][arm] for i in incidents if i.get("arms")]
    )
    if not len(rows):
        return {"clusters": 0}
    means = rows.groupby("group").mean()
    out: dict = {"clusters": len(means), "incidents": len(rows)}
    for name in means.columns:
        values = means[name].dropna()
        out[name] = {
            "mean": float(values.mean()),
            "interval": det.interval(values.to_numpy(), list(values.index)),
            "clusters": len(values),
        }
    return out


def verdict(summary: dict, wrong_values: int) -> str:
    if summary["clusters"] < 5 or wrong_values < 30:
        return "inconclusive: too few incidents or values"
    low, high = summary["specific"]["interval"]
    if low > 0.25:
        return "challenged"
    if high < 0.25 and summary["coverage"]["mean"] >= 0.5:
        return "supported"
    if high < 0.25:
        return "inconclusive: coverage below one half"
    return "inconclusive: interval spans one quarter"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--files", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    notices = ons.notices(args.files / "pages")
    warnings.filterwarnings("ignore")
    det.SEED = SEED
    incidents = []
    for case in CASES:
        tables = det.load(args.files, case)
        path = args.files / "raw" / f"{case['key']}.csv"
        titles = cons.metadata(path.read_bytes()) if path.exists() else {}
        text = notices[case["dataset"], case["version"]][1]
        incidents.append(evaluate(case, text, titles, tables))
        print(case["key"], incidents[-1].get("wrong_values"), flush=True)
    scored = [i for i in incidents if i.get("arms")]
    total = sum(i["wrong_values"] for i in scored)
    summary = {arm: summarise(incidents, arm) for arm in ("kept", "dropped", "declared only")}
    out = {
        "wrong_values": total,
        "summary": summary,
        "verdict": {arm: verdict(s, total) for arm, s in summary.items()},
        "incidents": incidents,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("wrong_values", "summary", "verdict")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
