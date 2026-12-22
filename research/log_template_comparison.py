"""Drain3 against the in-repo template miner on labelled synthetic log lines (#305).

The lines are filled from the format strings of the operational corpus, so the true template of
each line is known independently of both miners. Two families of each fault kind are used for
fitting and testing; the third appears only in testing. Operational tooling on synthetic text:
no benchmark view,
no detector, no scientific result, no real log.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
import tracemalloc
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import log_templates as lt
import operational_corpus as oc

SIMILARITY = 0.5
#: (text, true template, fault kind)
Line = tuple[str, str, str]


def lines(seed: int, per_template: int) -> tuple[list[Line], list[Line], list[Line]]:
    """Training lines, test lines of fitted families, test lines of held-out families."""
    rng = random.Random(seed)
    train: list[Line] = []
    seen: list[Line] = []
    unseen: list[Line] = []
    for kind, families in sorted(oc._LOG_TEMPLATES.items()):
        for family, message in enumerate(families):
            for row, template in enumerate(message.split("\n")):
                for index in range(per_template):
                    text = template.strip().format(
                        uid=f"{rng.randrange(10**9, 10**10):08x}-{rng.randrange(65536):04x}",
                        pipe=rng.choice(oc.TOPOLOGIES),
                        num=rng.randrange(10, 99),
                        ln=rng.randrange(40, 480),
                        dur=rng.randrange(1, 900),
                        att=rng.randrange(2, 9),
                        mem=rng.randrange(256, 8192),
                        rows=rng.randrange(1, 100000),
                    )
                    item = (text, f"{kind}/{family}/{row}", kind)
                    if family == 2:
                        unseen.append(item)
                    else:
                        (train if index < per_template * 7 // 10 else seen).append(item)
    rng.shuffle(train)
    return train, seen, unseen


def in_repo(train: Sequence[str]) -> Callable[[str], str | None]:
    miner = lt.Miner(similarity=SIMILARITY).fit(train)
    miner.freeze()
    return miner.match


def drain3(train: Sequence[str], masked: bool) -> Callable[[str], str | None]:
    from drain3 import TemplateMiner
    from drain3.template_miner_config import TemplateMinerConfig

    config = TemplateMinerConfig()
    config.drain_sim_th = SIMILARITY
    config.profiling_enabled = False
    miner = TemplateMiner(config=config)

    def prepare(text: str) -> str:
        return " ".join(lt.mask(text)) if masked else text

    for text in train:
        miner.add_log_message(prepare(text))

    def match(text: str) -> str | None:
        cluster = miner.match(prepare(text))
        return None if cluster is None else str(cluster.cluster_id)

    return match


MINERS: dict[str, Callable[[Sequence[str]], Callable[[str], str | None]]] = {
    "in_repo": in_repo,
    "drain3": lambda train: drain3(train, masked=False),
    "drain3_same_masks": lambda train: drain3(train, masked=True),
}


def exact_group_share(truth: Sequence[str], found: Sequence[str | None]) -> float:
    """Share of lines whose predicted group holds exactly the lines of their true template."""
    by_truth: dict[str, set[int]] = {}
    by_found: dict[str | None, set[int]] = {}
    for i, (a, b) in enumerate(zip(truth, found, strict=True)):
        by_truth.setdefault(a, set()).add(i)
        by_found.setdefault(b, set()).add(i)
    return sum(
        b is not None and by_found[b] == by_truth[a] for a, b in zip(truth, found, strict=True)
    ) / len(truth)


def evaluate(name: str, seed: int, per_template: int) -> dict[str, Any]:
    train, seen, unseen = lines(seed, per_template)
    texts = [t for t, _, _ in train]
    tracemalloc.start()
    started = time.perf_counter()
    match = MINERS[name](texts)
    fitted = time.perf_counter()
    found = {
        part: [match(t) for t, _, _ in rows] for part, rows in (("seen", seen), ("unseen", unseen))
    }
    matched = time.perf_counter()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    votes: dict[str | None, Counter[str]] = {}
    for text, _, kind in train:
        votes.setdefault(match(text), Counter())[kind] += 1
    kinds = sorted({k for _, _, k in train})
    label = {g: c.most_common(1)[0][0] for g, c in votes.items() if g is not None}
    predicted = [label.get(g) for g in found["seen"]]
    f1 = []
    for kind in kinds:
        true = [k == kind for _, _, k in seen]
        said = [p == kind for p in predicted]
        hit = sum(a and b for a, b in zip(true, said, strict=True))
        f1.append(2 * hit / (sum(true) + sum(said)) if hit else 0.0)
    truth = [t for _, t, _ in seen]
    return {
        "miner": name,
        "seed": seed,
        "train_lines": len(train),
        "seen_lines": len(seen),
        "unseen_lines": len(unseen),
        "true_templates": len({t for _, t, _ in train}),
        "found_templates": len({g for g in votes if g is not None}),
        "grouping_accuracy": round(lt.grouping_accuracy(truth, found["seen"]) or 0.0, 4),
        "exact_group_share": round(exact_group_share(truth, found["seen"]), 4),
        "unknown_rate_seen": round(found["seen"].count(None) / len(seen), 4),
        # a held-out template that is not reported as unknown is silently absorbed
        "absorbed_unseen": round(1 - found["unseen"].count(None) / len(unseen), 4),
        "kind_macro_f1": round(statistics.fmean(f1), 4),
        "fit_s": round(fitted - started, 4),
        "match_us_per_line": round(1e6 * (matched - fitted) / (len(seen) + len(unseen)), 1),
        "peak_mb": round(peak / 1e6, 2),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--per-template", type=int, default=40)
    parser.add_argument("--miners", nargs="*", default=list(MINERS), choices=list(MINERS))
    args = parser.parse_args(argv)
    runs = [
        evaluate(name, seed, args.per_template)
        for name in args.miners
        for seed in range(args.seeds)
    ]
    args.out.write_text(json.dumps({"similarity": SIMILARITY, "runs": runs}, indent=1) + "\n")
    print(json.dumps(runs[:: args.seeds], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
