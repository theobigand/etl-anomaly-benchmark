"""Faults from tab_err for one test partition. Runs in the pinned environment of requirements.txt,
never in the project environment, and imports nothing from the project.

    python tools/external_generator/generate.py IN.json OUT.json

IN: {"seed", "count", "columns": [{"name", "kind": "float"|"int"|"text", "values": [...]}]}
OUT: one entry per error type and drawn column, with the masked positions and their new values.
Protocol: docs/roadmap/EXTERNAL_GENERATOR_PROTOCOL_2026-12-27.md.
"""

from __future__ import annotations

import json
import random
import sys

import numpy as np
import pandas as pd
from tab_err import error_type
from tab_err.api import low_level
from tab_err.error_mechanism import ECAR

# the library's own default set (api/high_level.py)
TYPES = (
    "AddDelta",
    "CategorySwap",
    "Extraneous",
    "Mojibake",
    "Outlier",
    "Replace",
    "Typo",
    "WrongUnit",
    "MissingValue",
)
DRAWS, MAX_LEVELS = 3, 50
DTYPES = {"float": "float64", "int": "int64", "text": "object"}


def frame(columns: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        {c["name"]: pd.Series(c["values"], dtype=DTYPES[c["kind"]]) for c in columns}
    )


def plain(value: object) -> object:
    if pd.isna(value):
        return None
    return value.item() if isinstance(value, np.generic) else value


def generate(payload: dict) -> list[dict]:
    seed, data = payload["seed"], frame(payload["columns"])
    categorical = data.copy()
    for name in data.columns[[dtype == np.dtype(object) for dtype in data.dtypes]]:
        if 2 <= data[name].nunique() <= MAX_LEVELS:
            categorical[name] = data[name].astype("category")
    # half a row above the count, so that int(rows * rate) inside the library gives the count
    rate = (payload["count"] + 0.5) / len(data)
    out = []
    for position, kind in enumerate(TYPES):
        source = categorical if kind == "CategorySwap" else data
        maker = getattr(error_type, kind)
        valid = sorted(maker(seed=seed).get_valid_columns(source), key=str)
        rng = np.random.default_rng([seed, position])
        for draw, column in enumerate(rng.permutation(valid)[:DRAWS]):
            column = str(column)
            entry = {"type": kind, "draw": draw, "column": column}
            random.seed(seed)
            np.random.seed(seed % 2**32)
            try:
                dirty, mask = low_level.create_errors(
                    source, column, rate, ECAR(seed=seed), maker(seed=seed)
                )
                rows = np.flatnonzero(mask[column].to_numpy())
                values = dirty[column].astype(object).to_numpy()
                entry["rows"] = [int(i) for i in rows]
                entry["values"] = [plain(values[i]) for i in rows]
            except Exception as error:  # the library refused the column: no cell changes
                entry["error"] = f"{type(error).__name__}: {error}"[:200]
            out.append(entry)
    return out


if __name__ == "__main__":
    with open(sys.argv[1]) as handle:
        result = generate(json.load(handle))
    with open(sys.argv[2], "w") as handle:
        json.dump(result, handle)
