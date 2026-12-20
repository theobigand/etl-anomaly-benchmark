"""Sensitivity of the duplication audit to its matching rule, including the first (original) rule.

The audit rule was corrected twice after its first run (docs: verification/evidence/
duplication_audit_2026-12-19). A correction chosen after seeing results is a post-hoc choice, so
this tool reports, for a grid of defensible rules fixed here before the run, how many candidate
tables and how many independent-cluster-relevant pairs each rule flags. Sketches are computed once
per column (hashed distinct values, bottom-k) and every rule is evaluated on the same sketches.
No label or score is read.

Rule axes: count dense integer ranges as content (original) or skip them; count raw column pairs
(original) or distinct columns; minimum matching columns; Jaccard threshold.
The original rule is (dense=True, pairs=True, min_columns=3, match=0.8).

    python -m tools.duplication_sensitivity --root <data> --out <file> --candidates <glob>...
        --reference <glob>...
"""

from __future__ import annotations

import argparse
import itertools
import json
import pickle
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from tools import duplication_audit as da

GRID = {
    "dense": (True, False),  # True: dense integer ranges count as content (the original rule)
    "pairs": (True, False),  # True: count raw column pairs (the original rule)
    "min_columns": (2, 3, 5),
    "match": (0.6, 0.8, 0.9),
}
ORIGINAL = {"dense": True, "pairs": True, "min_columns": 3, "match": 0.8}


def column_sketches(frame: pd.DataFrame) -> dict[str, tuple[np.ndarray, bool]]:
    """Per column: the sketch and whether it is a dense integer range."""
    out = {}
    for name in frame.columns:
        if str(name).strip().lower() in da.SKIP:
            continue
        values = frame[name]
        distinct = pd.unique(values.dropna())
        if len(distinct) < da.MIN_DISTINCT:
            continue
        dense = bool(
            pd.api.types.is_integer_dtype(values)
            and int(distinct.max()) - int(distinct.min()) < 2 * len(distinct)
        )
        if pd.api.types.is_float_dtype(values):
            distinct = np.round(distinct.astype(float), 6)
        hashed = np.unique(pd.util.hash_array(np.asarray(distinct).astype(str).astype(object)))
        k = da.K
        s = np.sort(hashed[np.argpartition(hashed, k - 1)[:k]]) if len(hashed) > k else hashed
        out[str(name)] = (s, dense)
    return out


def pair_index(tables: dict, role: dict) -> tuple[list, list]:
    """Unique sketches (identical columns share one entry) and their Jaccard values, computed once.

    Returns the groups (key = sketch bytes and dense flag, members = (table, column) list) and the
    pairs ``(group_a, group_b, jaccard)`` of groups that share a hashed value. A group pair is
    evaluated once for every rule, whatever the number of identical columns behind it.
    """
    groups: dict[tuple, list] = {}
    sketches: dict[tuple, np.ndarray] = {}
    for t, cs in tables.items():
        for c, (s, dense) in cs.items():
            key = (s.tobytes(), dense)
            groups.setdefault(key, []).append((t, c))
            sketches[key] = s
    keys = list(groups)
    index = defaultdict(list)
    for gi, key in enumerate(keys):
        for h in sketches[key][: da.KEYS]:
            index[int(h)].append(gi)
    seen = set()
    pairs = [(gi, gi, 1.0) for gi, key in enumerate(keys) if len(groups[key]) > 1]
    for members in index.values():
        for i, a in enumerate(members):
            for b in members[i + 1 :]:
                if (a, b) in seen:
                    continue
                seen.add((a, b))
                pairs.append((a, b, da.jaccard(sketches[keys[a]], sketches[keys[b]])))
    return [(k[1], groups[k]) for k in keys], pairs


def evaluate(tables: dict, role: dict, rule: dict, grouped: tuple) -> dict:
    """Related pairs involving a candidate under one rule."""
    groups, pairs = grouped
    cols = {
        t: sum(1 for _, dense in cs.values() if rule["dense"] or not dense)
        for t, cs in tables.items()
    }
    matched: dict[tuple[str, str], set] = defaultdict(set)
    for a, b, jac in pairs:
        (dense_a, members_a), (dense_b, members_b) = groups[a], groups[b]
        if jac < rule["match"] or (not rule["dense"] and (dense_a or dense_b)):
            continue
        for t1, c1 in members_a:
            for t2, c2 in members_b:
                if t1 != t2 and "candidate" in (role[t1], role[t2]):
                    key = (t1, t2) if t1 < t2 else (t2, t1)
                    matched[key].add((c1, c2) if t1 < t2 else (c2, c1))
    related = []
    for (a, b), cs in sorted(matched.items()):
        n = len(cs) if rule["pairs"] else min(len({x for x, _ in cs}), len({y for _, y in cs}))
        smaller = min(cols[a], cols[b])
        if n >= rule["min_columns"] or (smaller >= 2 and n == smaller):
            related.append([a, b, n])
    flagged = sorted({t for a, b, _ in related for t in (a, b) if role[t] == "candidate"})
    return {
        "rule": rule,
        "pairs": len(related),
        "candidates_flagged": len(flagged),
        "flagged": flagged,
        "related": related,
    }


def cluster_impact(related: list, role: dict, records: list[dict]) -> dict:
    """Clusters of a candidate list after a rule: copies of reference tables leave, linked merge."""
    by_group = {r["group"]: r for r in records}
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    out = set()
    for a, b, _ in related:
        ga, gb = Path(a).stem, Path(b).stem
        if role[a] == "reference" or role[b] == "reference":
            out |= {g for g, t in ((ga, a), (gb, b)) if role[t] == "candidate"}
        elif ga in by_group and gb in by_group:
            for ra, rb in (("cluster_cautious",) * 2, ("cluster_best",) * 2):
                parent[find(f"{ra}:{by_group[ga][ra]}")] = find(f"{rb}:{by_group[gb][rb]}")
    kept = [r for r in records if r["group"] not in out]
    return {
        "records_left_as_copies_of_exposed_tables": len(records) - len(kept),
        **{
            name: len({find(f"{key}:{r[key]}") for r in kept})
            for name, key in (
                ("clusters_cautious", "cluster_cautious"),
                ("clusters_best", "cluster_best"),
            )
        },
    }


def build(tables: dict, role: dict, records: list[dict] | None = None) -> dict:
    runs = []
    grouped = pair_index(tables, role)
    for values in itertools.product(*GRID.values()):
        rule = dict(zip(GRID, values, strict=True))
        runs.append(evaluate(tables, role, rule, grouped))
    in_all = set.intersection(*(set(r["flagged"]) for r in runs))
    in_any = set.union(*(set(r["flagged"]) for r in runs))
    original = next(r for r in runs if r["rule"] == ORIGINAL)
    return {
        "candidates": sum(v == "candidate" for v in role.values()),
        "reference": sum(v == "reference" for v in role.values()),
        "original_rule": {k: original[k] for k in ("rule", "pairs", "candidates_flagged")},
        "runs": [
            {
                **{k: r[k] for k in ("rule", "pairs", "candidates_flagged")},
                **({"impact": cluster_impact(r["related"], role, records)} if records else {}),
            }
            for r in runs
        ],
        "flagged_under_every_rule": sorted(in_all),
        "flagged_under_some_rule": len(in_any),
        "original_rule_flagged": original["flagged"],
    }


def read_all(args) -> tuple[dict, dict]:
    tables, role = {}, {}
    for name, globs in (("candidate", args.candidates), ("reference", args.reference)):
        for path in sorted({p for g in globs for p in args.root.glob(g)}):
            tid = f"{path.parent.name}/{path.name}"
            if tid in role:
                continue
            frame = da.load(path)
            if frame is None:
                continue
            tables[tid] = column_sketches(frame)
            role[tid] = name
    return tables, role


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--candidates", nargs="+", required=True)
    parser.add_argument("--reference", nargs="+", required=True)
    parser.add_argument("--candidate-list", type=Path, help="candidate list for the cluster impact")
    parser.add_argument("--cache", type=Path, help="pickle of the sketches, reused when present")
    args = parser.parse_args()
    tables, role = {}, {}
    if args.cache and args.cache.is_file():
        tables, role = pickle.loads(args.cache.read_bytes())
    else:
        tables, role = read_all(args)
        if args.cache:
            args.cache.write_bytes(pickle.dumps((tables, role)))
    records = (
        json.loads(args.candidate_list.read_text())["records"] if args.candidate_list else None
    )
    out = build(tables, role, records)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(
        {k: out[k] for k in ("candidates", "reference", "original_rule", "flagged_under_some_rule")}
    )
    for r in out["runs"]:
        print(r["rule"], r["pairs"], r["candidates_flagged"])


if __name__ == "__main__":
    main()
