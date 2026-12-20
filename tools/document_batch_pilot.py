"""Synthetic validation pilot of the proposed document-batch unit (no real data, no registry).

Unit under test: consecutive documents of a nested store, delivered as batches whose size varies
around a mean (documents arrive at a roughly constant rate and batches close on a time span). The
documents have nested fields (``user.name``, ``user.age``, ``order.amount``, ``order.items``,
``address.city``), a few optional fields that are present with their own probability, and a
category with a fixed distribution. Each batch is profiled against the first 40 percent of batches.
Five faults carry over from the temporal-batch family and hit 30 percent of the test batches:

* partial_load: only a share of the documents arrive (kept 0.7, 0.4, 0.1)
* duplicate_load: a share of documents is delivered twice (0.2, 0.5, 1.0)
* stale_batch: the batch is replaced by the clean batch 1, 3 or 10 batches earlier
* null_spike: one field is null in a share of documents (0.1, 0.3, 1.0)
* schema_drop: one field is absent in every document, or the whole ``user`` subtree at level 2

The profile is the batch size, the share of duplicated documents, the mean number of present
fields per document, the absent share and null share of each field, and the category shares. The
four detectors, the 0.95-quantile threshold on clean validation batches and the reporting are those
of ``tools.event_window_pilot`` (its ``detect``). The documents are simulated: this validates the
mechanics and the calibration, not detector quality on real stores.

    python -m tools.document_batch_pilot --out <file> [--seeds 10]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools.event_window_pilot import DETECTORS, detect

MEAN_SIZE, N_BATCHES = 200, 100
REFERENCE, VALIDATION, FAULT_SHARE = 0.4, 0.2, 0.3
MECHANISMS = ("partial_load", "duplicate_load", "stale_batch", "null_spike", "schema_drop")
SEVERITY = {
    "partial_load": (0.7, 0.4, 0.1),
    "duplicate_load": (0.2, 0.5, 1.0),
    "stale_batch": (1, 3, 10),
    "null_spike": (0.1, 0.3, 1.0),
    "schema_drop": (1, 1, "user"),
}
FIELDS = ("user.name", "user.age", "order.amount", "order.items", "address.city")
OPTIONAL = {"coupon": 0.3, "note": 0.1, "gift.message": 0.05}
CATEGORIES = ("web", "app", "store")
SHAPES = {"narrow_fields": 0, "extra_optional_fields": 4}


def simulate_batch(rng: np.random.Generator, extra: int, size: int) -> pd.DataFrame:
    """One batch as a table of flattened document paths; an absent field is NaN, a null is None."""
    data = {
        "doc_id": rng.integers(0, 10**9, size),
        "user.name": rng.integers(0, 500, size).astype(object),
        "user.age": rng.normal(40, 12, size),
        "order.amount": rng.lognormal(3, 0.5, size),
        "order.items": rng.poisson(3, size).astype(float),
        "address.city": rng.choice(CATEGORIES, size, p=(0.5, 0.3, 0.2)),
    }
    optional = {**OPTIONAL, **{f"opt{i}": 0.5 for i in range(extra)}}
    for field, p in optional.items():
        values = rng.normal(0, 1, size).astype(object)
        values[rng.random(size) > p] = np.nan
        data[field] = values
    return pd.DataFrame(data)


def inject(batch: pd.DataFrame, mechanism: str, level: int, rng, history: list) -> pd.DataFrame:
    value = SEVERITY[mechanism][level]
    n = len(batch)
    if mechanism == "partial_load":
        return batch.iloc[np.sort(rng.choice(n, max(2, round(n * value)), replace=False))].copy()
    if mechanism == "duplicate_load":
        rows = batch.iloc[rng.choice(n, max(1, round(n * value)), replace=value > 1)]
        return pd.concat([batch, rows], ignore_index=True)
    if mechanism == "stale_batch":
        return history[-min(int(value), len(history))].copy()
    out = batch.copy()
    if mechanism == "null_spike":
        field = FIELDS[int(rng.integers(len(FIELDS)))]
        hit = rng.choice(n, max(1, round(n * value)), replace=False)
        out[field] = out[field].astype(object)
        out.iloc[hit, out.columns.get_loc(field)] = None
        return out
    if value == "user":
        return out.drop(columns=[c for c in out if c.startswith("user.")])
    return out.drop(columns=[FIELDS[int(rng.integers(len(FIELDS)))]])


def profile(batch: pd.DataFrame, fields: list[str]) -> dict[str, float]:
    n = len(batch)
    out = {
        "rows": float(n),
        "dup_share": float(batch.duplicated().mean()) if n else 0.0,
        "fields_present": float(batch.notna().sum(axis=1).mean()) if n else 0.0,
    }
    for f in fields:
        # absent = the key is missing from the documents (column or NaN); null = the key holds null
        absent = 1.0 if f not in batch or n == 0 else float(batch[f].isna().mean())
        none = 0.0 if f not in batch or n == 0 else float(batch[f].map(lambda v: v is None).mean())
        out[f"absent_{f}"], out[f"null_{f}"] = absent, none
    cities = batch["address.city"] if "address.city" in batch and n else pd.Series(dtype=object)
    for c in CATEGORIES:
        out[f"share_{c}"] = float((cities == c).mean()) if n else 0.0
    return out


def run_one(seed: int, extra: int) -> dict:
    rng = np.random.default_rng(seed)
    batches = [
        simulate_batch(rng, extra, max(30, int(rng.poisson(MEAN_SIZE)))) for _ in range(N_BATCHES)
    ]
    n = len(batches)
    a, b = int(n * REFERENCE), int(n * (REFERENCE + VALIDATION))
    fields = [*FIELDS, *OPTIONAL, *[f"opt{i}" for i in range(extra)]]
    chosen = sorted(rng.choice(range(b, n), int(FAULT_SHARE * (n - b)), replace=False))
    faulted = {
        i: (MECHANISMS[k % len(MECHANISMS)], int(rng.integers(3))) for k, i in enumerate(chosen)
    }
    delivered, truth = [], []
    for i, w in enumerate(batches):
        if i in faulted:
            delivered.append(inject(w, *faulted[i], rng, batches[:i]))
            truth.append(faulted[i])
        else:
            delivered.append(w)
            truth.append(None)
    table = pd.DataFrame([profile(w, fields) for w in delivered])
    completeness = [c for c in table if c.startswith(("absent_", "null_"))]
    return detect(table, delivered, truth, a, b, MECHANISMS, completeness)


def study(seeds: int) -> dict:
    rows = [
        {"shape": shape, "seed": s, "detector": d, **cell}
        for shape, extra in SHAPES.items()
        for s in range(seeds)
        for d, cell in run_one(s, extra).items()
    ]
    summary = {}
    for detector in DETECTORS:
        mine = [r for r in rows if r["detector"] == detector]
        entry = {"false_alert_rate": float(np.mean([r["false_alert_rate"] for r in mine]))}
        for mech in MECHANISMS:
            for level in range(3):
                cells = [r[f"{mech}_{level}"] for r in mine if r[f"{mech}_{level}"]]
                total = sum(c[1] for c in cells)
                hits = sum(c[0] * c[1] for c in cells)
                entry[f"{mech}_{level}"] = {
                    "recall": hits / total if total else None,
                    "batches": total,
                }
        summary[detector] = entry
    return {
        "seeds": seeds,
        "shapes": SHAPES,
        "mean_batch_size": MEAN_SIZE,
        "summary": summary,
        "runs": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=10)
    args = parser.parse_args()
    result = study(args.seeds)
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    for detector, entry in result["summary"].items():
        print(detector, round(entry["false_alert_rate"], 3))


if __name__ == "__main__":
    main()
