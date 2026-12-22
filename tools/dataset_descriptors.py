"""Label-free descriptors of the training partition of each dataset (performance-map spec).

PYTHONPATH=research:. python tools/dataset_descriptors.py --ledger CSV --views DIR --output JSON
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import protocol_engine as pe
import unit_executor as ue

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = (
    "verification/evidence/confirmatory_registry_2026-12-19",
    "verification/evidence/dataset_registry_v2",
    "verification/evidence/dataset_registry",
)
COLUMN_CAP, ROW_CAP = 200, 20_000
NAMES = (
    "rows",
    "columns",
    "numeric_share",
    "missing_share",
    "cardinality",
    "zero_share",
    "dependence",
    "skew",
)


def describe(train: pd.DataFrame) -> dict[str, Any]:
    """The registered descriptors of one training table; no label and no score is read."""
    numeric = [
        c
        for c in train.columns
        if pd.api.types.is_numeric_dtype(train[c]) and not pd.api.types.is_bool_dtype(train[c])
    ]
    present = train.notna().sum()
    distinct = [train[c].nunique() / present[c] for c in train.columns if present[c]]
    values = train[numeric].astype("float64")
    seen = int(values.notna().sum().sum())
    varying = values.loc[:, values.nunique() > 1].iloc[:ROW_CAP, :COLUMN_CAP]
    dependence = None
    if varying.shape[1] > 1:
        corr = varying.corr().abs().to_numpy()
        pairs = corr[np.triu_indices(len(corr), 1)]
        dependence = float(np.nanmean(pairs))
    skew = varying.skew().abs()
    return {
        "rows": len(train),
        "columns": train.shape[1],
        "numeric_share": len(numeric) / train.shape[1],
        "missing_share": float(train.isna().to_numpy().mean()),
        "cardinality": float(np.median(distinct)) if distinct else None,
        "zero_share": float((values == 0).sum().sum() / seen) if seen else None,
        "dependence": dependence,
        "skew": float(skew.median()) if len(skew) else None,
    }


def load(group: str, category: str, views: Path) -> pd.DataFrame:
    """The registered view of a dataset from the first registry that knows it."""
    errors = []
    for evidence in EVIDENCE:
        try:
            raw, _ = ue.load_real("P-TAB", group, category, ROOT / evidence, views)
            return raw
        except Exception as error:  # the next registry may hold the group
            errors.append(f"{Path(evidence).name}: {type(error).__name__}: {error}")
    raise LookupError("; ".join(errors))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    ledger = pd.read_csv(args.ledger, low_memory=False)
    used = ledger[(ledger["protocol"] == "P-TAB") & ~ledger["superseded"]]
    found: dict[str, Any] = {}
    missing: dict[str, str] = {}
    for group, part in used.groupby("group"):
        category = part["category"].mode().iloc[0]
        try:
            raw = load(group, category, args.views)
            found[group] = describe(pe.partition_units("P-TAB", raw)[0]["train"])
        except Exception as error:  # a dataset that cannot be read is listed
            missing[group] = f"{type(error).__name__}: {str(error)[:200]}"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {"descriptors": found, "not_computed": missing}
    args.output.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"computed": len(found), "not_computed": len(missing)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
