"""Agreement of two coders on the primary taxonomy label of public incidents.

Reads two coding files (``{"coding": {id: {"primary": ..., "nearest": ..., "silent": ...}}}``) and
reports exact agreement, Cohen's kappa, agreement on the best-fit leaf (the primary label, or the
nearest leaf when the primary is NONE), the rate of NONE per coder, and the incidents they
disagree on. Kappa is undefined when both coders use one label for everything; it is then None.
A small sample gives a wide interval, so a percentile bootstrap over incidents (fixed seed) is
reported next to the point estimate.

    python -m tools.incident_agreement --a coding_C.json --b coding_D.json --out agreement.json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

SEED, RESAMPLES = 20261219, 2000


def kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    ca, cb = Counter(a), Counter(b)
    chance = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n**2
    return None if chance == 1 else (observed - chance) / (1 - chance)


def best_fit(entry: dict) -> str:
    return (
        entry["nearest"]
        if entry["primary"] == "NONE" and entry.get("nearest")
        else entry["primary"]
    )


def compare(a: dict, b: dict) -> dict:
    ids = sorted(set(a) & set(b), key=lambda k: int(k[1:]))
    pa, pb = [a[i]["primary"] for i in ids], [b[i]["primary"] for i in ids]
    fa, fb = [best_fit(a[i]) for i in ids], [best_fit(b[i]) for i in ids]
    rng = np.random.default_rng(SEED)
    boot = []
    for _ in range(RESAMPLES):
        pick = rng.integers(0, len(ids), len(ids))
        k = kappa([pa[i] for i in pick], [pb[i] for i in pick])
        if k is not None:
            boot.append(k)
    return {
        "incidents": len(ids),
        "exact_agreement": sum(x == y for x, y in zip(pa, pb, strict=True)) / len(ids),
        "kappa": kappa(pa, pb),
        "kappa_bootstrap_95": (
            [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))] if boot else None
        ),
        "best_fit_agreement": sum(x == y for x, y in zip(fa, fb, strict=True)) / len(ids),
        "none_rate": {"a": pa.count("NONE") / len(ids), "b": pb.count("NONE") / len(ids)},
        "silent_true": {
            "a": sum(a[i].get("silent") is True for i in ids),
            "b": sum(b[i].get("silent") is True for i in ids),
        },
        "disagreements": [
            {"id": i, "a": a[i]["primary"], "b": b[i]["primary"]}
            for i in ids
            if a[i]["primary"] != b[i]["primary"]
        ],
        "labels_a": dict(Counter(pa)),
        "labels_b": dict(Counter(pb)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("a", "b", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    a = json.loads(args.a.read_text())["coding"]
    b = json.loads(args.b.read_text())["coding"]
    result = compare(a, b)
    args.out.write_text(json.dumps(result, indent=1) + "\n")
    print({k: v for k, v in result.items() if k not in ("disagreements", "labels_a", "labels_b")})


if __name__ == "__main__":
    main()
