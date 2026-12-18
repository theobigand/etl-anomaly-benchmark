"""Seeded, outcome-blind selection from the logged OpenML candidates.

Amendment 1 (recorded before any file was acquired): the fixed rules did not exclude generated data.
Candidates whose tags, origin or description say the table is artificial, synthetic, simulated or a
sample of a Bayesian-network generator are removed, as are candidates above 500000 rows (acquisition
cost) and raw image or pixel tables. The rest are put in an order by a seeded shuffle; the first
``reserve`` form the candidate list for the protected reserve, the next ``exploratory`` the list for
exploratory use.

Amendment 2 (same day, still before any file was acquired): the logged candidates include
resampled copies of known benchmarks (names with ``_seed_<n>_nrows_``) and families of
near-identical series uploaded together (for example one currency pair per file). Resampled
copies are removed, and only the first member of a family (the name up to its first separator)
stays in the shuffled order, so one provenance cluster is never counted many times. Nothing but catalogue metadata is read.

    python -m tools.openml_select --disc <dir> --seed 20261218 --reserve 100 --exploratory 50
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

MAX_ROWS = 500_000
GENERATED = re.compile(r"artificial|synthetic|simulated|bnlearn|generated (?:data|by)", re.I)
RESAMPLED = re.compile(r"_seed_\d+_nrows_", re.I)
IMAGE = re.compile(r"\b(?:image|pixel|mnist|cifar|computer vision)\b", re.I)


def removed(entry: dict, detail: dict) -> str | None:
    d = detail["data_set_description"]
    tags = d.get("tag") or []
    tags = [tags] if isinstance(tags, str) else tags
    text = " ".join(
        [entry["name"], d.get("original_data_url") or "", d.get("description") or "", *tags]
    )
    if GENERATED.search(text):
        return "generated data (artificial, synthetic, simulated or a network sample)"
    if RESAMPLED.search(entry["name"]):
        return "resampled copy of a known benchmark"
    if IMAGE.search(text):
        return "raw image or pixel table"
    if (entry["rows"] or 0) > MAX_ROWS:
        return f"more than {MAX_ROWS} rows"
    return None


def select(disc: Path, seed: int, reserve: int, exploratory: int) -> dict:
    log = [json.loads(x) for x in (disc / "discovery_log.jsonl").read_text().splitlines()]
    pool, dropped = [], {}
    for entry in log:
        if entry["decision"] != "admitted_candidate":
            continue
        detail = json.loads((disc / "cache" / f"data_{entry['did']}.json").read_text())
        why = removed(entry, detail)
        if why:
            dropped[why] = dropped.get(why, 0) + 1
        else:
            pool.append(entry)
    pool.sort(key=lambda e: int(e["did"]))
    random.Random(seed).shuffle(pool)
    families: set[str] = set()
    kept = []
    for entry in pool:
        family = re.split(r"[-_ .]", entry["name"].lower())[0]
        if family in families:
            dropped["another member of a family already drawn"] = (
                dropped.get("another member of a family already drawn", 0) + 1
            )
        else:
            families.add(family)
            kept.append(entry)
    pool = kept
    pick = lambda items: [  # noqa: E731 - three identical projections
        {k: e[k] for k in ("did", "name", "rows", "features", "licence", "origin_url")}
        for e in items
    ]
    return {
        "seed": seed,
        "pool_after_amendment": len(pool),
        "removed_by_amendment": dropped,
        "reserve_candidates": pick(pool[:reserve]),
        "exploratory_candidates": pick(pool[reserve : reserve + exploratory]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--disc", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--reserve", type=int, required=True)
    parser.add_argument("--exploratory", type=int, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = select(args.disc, args.seed, args.reserve, args.exploratory)
    text = json.dumps(result, indent=1, sort_keys=True)
    if args.out:
        args.out.write_text(text + "\n")
    print(json.dumps({k: v for k, v in result.items() if not k.endswith("candidates")}, indent=1))


if __name__ == "__main__":
    main()
