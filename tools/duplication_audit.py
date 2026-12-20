"""Content-based search for duplicated or derived tables, to protect the confirmatory reserve.

A table that is a copy, subset or column-subset of another table of the corpus is not an
independent cluster, and a candidate that copies a table already used in an outcome study cannot
be unexposed. Provenance reading by description misses these cases. This audit uses the data.

For every numeric or string column with at least ``MIN_DISTINCT`` distinct values it keeps a
bottom-k sketch of the hashed distinct values. Two columns match when the estimated Jaccard
index of their distinct values is at least ``MATCH``. Two tables are related when at least
``MIN_COLUMNS`` columns match, or when all sketched columns of the table with fewer sketched
columns match and there are at least two. Everything is fixed before the run; no label or score is
read, and a column whose name is in the ground-truth vocabulary is skipped.

    python -m tools.duplication_audit --out <file> --candidates "<glob>" --reference "<glob>" ...
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

K, MIN_DISTINCT, MATCH, MIN_COLUMNS, KEYS = 128, 30, 0.8, 3, 8
SKIP = {
    "label",
    "labels",
    "class",
    "target",
    "y",
    "anomaly",
    "outlier",
    "is_anomaly",
    "ground_truth",
}


def sketch(values: pd.Series) -> np.ndarray | None:
    distinct = pd.unique(values.dropna())
    if len(distinct) < MIN_DISTINCT:
        return None
    if pd.api.types.is_integer_dtype(values) and int(distinct.max()) - int(
        distinct.min()
    ) < 2 * len(distinct):
        return None  # a dense integer range is an index or counter, shared by unrelated tables
    if pd.api.types.is_float_dtype(values):
        distinct = np.round(distinct.astype(float), 6)
    hashed = pd.util.hash_array(np.asarray(distinct).astype(str).astype(object))
    hashed = np.unique(hashed)
    return (
        np.sort(hashed[np.argpartition(hashed, min(K, len(hashed)) - 1)[:K]])
        if len(hashed) > K
        else np.sort(hashed)
    )


def jaccard(a: np.ndarray, b: np.ndarray) -> float:
    union = np.union1d(a, b)[:K]
    return float(np.isin(union, a).__and__(np.isin(union, b)).mean()) if len(union) else 0.0


def table_sketches(frame: pd.DataFrame) -> dict[str, np.ndarray]:
    out = {}
    for name in frame.columns:
        if str(name).strip().lower() in SKIP:
            continue
        s = sketch(frame[name])
        if s is not None:
            out[str(name)] = s
    return out


def related(tables: dict[str, dict[str, np.ndarray]]) -> list[dict]:
    index: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for table, columns in tables.items():
        for column, s in columns.items():
            for key in s[:KEYS]:
                index[int(key)].append((table, column))
    pairs: dict[tuple[str, str], set[tuple[str, str]]] = defaultdict(set)
    seen: set[tuple] = set()
    for members in index.values():
        for i, (t1, c1) in enumerate(members):
            for t2, c2 in members[i + 1 :]:
                if t1 == t2:
                    continue
                key = (t1, c1, t2, c2) if t1 < t2 else (t2, c2, t1, c1)
                if key in seen:
                    continue
                seen.add(key)
                if jaccard(tables[key[0]][key[1]], tables[key[2]][key[3]]) >= MATCH:
                    pairs[(key[0], key[2])].add((key[1], key[3]))
    out = []
    for (a, b), cols in sorted(pairs.items()):
        smaller = min(len(tables[a]), len(tables[b]))
        cols = min(
            len({x for x, _ in cols}), len({y for _, y in cols})
        )  # distinct columns, one match each
        if cols >= MIN_COLUMNS or (smaller >= 2 and cols == smaller):
            out.append(
                {
                    "a": a,
                    "b": b,
                    "matching_columns": cols,
                    "sketched_columns": [len(tables[a]), len(tables[b])],
                }
            )
    return out


def load(path: Path, limit: int = 500_000) -> pd.DataFrame | None:
    try:
        if path.suffix == ".npz":
            data = np.load(path, allow_pickle=True)
            return pd.DataFrame(np.asarray(data["X"]))
        return pd.read_csv(path, nrows=limit, low_memory=False)
    except Exception:  # unreadable files are reported by the caller
        return None


def audit(candidates: list[Path], reference: list[Path]) -> dict:
    tables, unreadable, role = {}, [], {}
    for role_name, paths in (("candidate", candidates), ("reference", reference)):
        for path in paths:
            frame = load(path)
            table_id = f"{path.parent.name}/{path.name}"
            if table_id in role:  # a table named as a candidate stays a candidate
                continue
            if frame is None:
                unreadable.append(table_id)
                continue
            tables[table_id] = table_sketches(frame)
            role[table_id] = role_name
    pairs = [p for p in related(tables) if "candidate" in (role[p["a"]], role[p["b"]])]
    flagged = sorted({t for p in pairs for t in (p["a"], p["b"]) if role[t] == "candidate"})
    return {
        "tables": len(tables),
        "candidates": sum(r == "candidate" for r in role.values()),
        "reference": sum(r == "reference" for r in role.values()),
        "unreadable": unreadable,
        "related_pairs": pairs,
        "candidates_with_a_related_table": flagged,
        "parameters": {
            "k": K,
            "min_distinct": MIN_DISTINCT,
            "match": MATCH,
            "min_columns": MIN_COLUMNS,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--candidates", nargs="+", required=True)
    parser.add_argument("--reference", nargs="+", required=True)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()

    def expand(patterns):
        return sorted({p for g in patterns for p in args.root.glob(g)})

    result = audit(expand(args.candidates), expand(args.reference))
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    print(
        {k: (len(v) if isinstance(v, list) else v) for k, v in result.items() if k != "parameters"}
    )


if __name__ == "__main__":
    main()
