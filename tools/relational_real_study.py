"""Exploratory calibration study of the relational load rule on real sources with natural orphans.

Registered before the run in ``verification/studies/relational_real_calibration_2026-12-20.md``.
For each key that the orphan inventory lists as usable (at least 2,400 references, natural orphan
share between 0.1 and 30 percent), the child table is cut into consecutive loads in file order (no
load time exists), 40 percent of them are the reference loads, 20 percent the validation loads and
40 percent the test loads; 30 percent of the test loads receive injected orphans at severity level
1 or 2 (``relational_faults``). Four threshold procedures are compared on the same shares: the
registered rule (95th percentile of the validation shares), the pooled quantile, the conformal
quantile and the binomial bound (``relational_calibration_study.threshold``). Reported per key and
procedure: the false-alert rate on clean test loads (natural orphans are never labelled), its
share of runs above 0.10, and recall per level; with 40 loads and with 100 loads.

The run is gated by ``protocol_engine.check_unit_authorization`` for the purpose ``calibration``
(freeze lifted for a named, hashed panel, an exposure ledger and an authorization record). It does
not go through ``unit_executor.execute``, which loads the first declared key of a view only.

    python -m tools.relational_real_study --views <data/experimental> --inventory <file>
        --authorization <file> --out <file> [--seeds 20]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import protocol_engine as pe  # noqa: E402
import relational_faults as rf  # noqa: E402
import relational_units as rel  # noqa: E402

from tools import relational_calibration_study as cal  # noqa: E402

LOAD_COUNTS = (40, 100)
LEVELS = (1, 2)
SEEDS = 20
PURPOSE = "calibration"


def group_id(entry: dict) -> str:
    return f"{entry['view']}:{entry['child']}->{entry['parent']}"


def study_key(fk: rf.ForeignKey, tables: dict, loads_n: int, seeds: int) -> dict:
    """Clean false-alert rate and recall per procedure for one key and load count."""
    child = tables[fk.child]
    size = max(24, len(child) // loads_n)
    loads = [child.iloc[i * size : (i + 1) * size] for i in range(len(child) // size)]
    n = len(loads)
    ref_end, val_end = int(n * 0.4), int(n * 0.6)
    shares = np.array([rf.orphan_share(fk, tables, load) for load in loads])
    ref, val, test = shares[:ref_end], shares[ref_end:val_end], loads[val_end:]
    clean = shares[val_end:]
    breakable = np.array(
        [i for i, load in enumerate(test) if rf.reference_state(fk, tables, load)["resolved"].any()]
    )
    out = {name: {"far": [], **{f"recall_{lv}": [] for lv in LEVELS}} for name in cal.PROCEDURES}
    for seed in range(seeds):
        rng = np.random.default_rng([seed, loads_n])
        count = max(1, round(0.3 * len(test)))
        faulty = sorted(int(i) for i in rng.permutation(breakable)[:count])
        mask = np.isin(np.arange(len(test)), faulty)
        for level in LEVELS:
            injected = clean.copy()
            for i in faulty:
                broken, _ = rf.inject_orphans(fk, tables, test[i].copy(), level, rng)
                injected[i] = rf.orphan_share(fk, tables, broken)
            for name in cal.PROCEDURES:
                alerts = injected > cal.threshold(name, ref, val, size)
                out[name][f"recall_{level}"].append(float(alerts[mask].mean()))
                if level == LEVELS[0]:
                    out[name]["far"].append(
                        float((clean > cal.threshold(name, ref, val, size))[~mask].mean())
                    )
    summary = {}
    for name, runs in out.items():
        far = np.array(runs["far"])
        summary[name] = {
            "far_mean": float(far.mean()),
            "far_p90": float(np.quantile(far, 0.9)),
            "share_far_above_0.10": float((far > 0.10).mean()),
            **{f"recall_{lv}": float(np.mean(runs[f"recall_{lv}"])) for lv in LEVELS},
        }
    return {
        "loads": n,
        "rows_per_load": size,
        "test_loads": len(test),
        "test_loads_without_resolvable_reference": len(test) - len(breakable),
        "orphan_share": {
            "reference": float(ref.mean()),
            "validation": float(val.mean()),
            "test": float(clean.mean()),
        },
        "procedures": summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=SEEDS)
    args = parser.parse_args()
    entries = json.loads(args.inventory.read_text())["usable"]
    groups = [group_id(e) for e in entries]
    pe.check_unit_authorization(args.authorization, "P-REL", groups, purpose=PURPOSE)
    manifest = json.loads(rel.MANIFEST.read_text())
    supplement = json.loads(rel.SUPPLEMENT.read_text())
    declared = rel.declared_keys(manifest, supplement=supplement)
    results = []
    for entry in entries:
        keys = {f"{fk.child}.{fk.columns[0]}": fk for fk, _ in declared[entry["view"]]}
        fk = keys[entry["child"]]
        tables = rel.read_tables(args.views, entry["view"], {fk.child, fk.parent})
        per_count = {str(n): study_key(fk, tables, n, args.seeds) for n in LOAD_COUNTS}
        results.append(
            {"group": group_id(entry), "natural_share": entry["share"], "by_loads": per_count}
        )
        print(group_id(entry), flush=True)
    args.out.write_text(json.dumps({"seeds": args.seeds, "keys": results}, indent=1) + "\n")


if __name__ == "__main__":
    main()
