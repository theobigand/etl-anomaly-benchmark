"""Candidate list of independent unexposed clusters for the tabular confirmatory contrast.

Composes the list from existing evidence only: the earlier unexposed reserved groups, the OpenML
protected-reserve tables that meet the floor, and the Zenodo tables that meet the floor, each minus
the tables that left the reserve in their origin reading. Every record carries the view digest and
a cluster under two readings of independence: the best case (each table its own cluster, except
tables of one source) and the cautious case (Kaggle mirrors, course exercises and records of one
event are one block each). The list is not frozen: nothing here opens a table, reads a label or a
score, or authorizes a run.

    python -m tools.confirmatory_candidates --out <file>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import protocol_engine as pe  # noqa: E402

EV = ROOT / "verification/evidence"
#: origin class -> block name under the cautious reading
BLOCKS = {
    "kaggle_mirror": "kaggle",
    "course_scraping_project": "course",
    "same_event_family": "event_wwv",
    "world_bank_ibrd": "world_bank",
}
WWV_FIRST_RECORD = "3468654"  # the first record of the radio event the second draw repeats


def _load(path: Path):
    return json.loads(path.read_text())


def earlier() -> list[dict]:
    reg = EV / "dataset_registry_v2"
    facts = _load(reg / "readiness_facts.json")["facts"]
    views = _load(reg / "experimental_views.json")
    audit = _load(reg / "corpus_technical_audit.json")["groups"]
    disp = _load(EV / "coverage/corpus_disposition_2026-12-06.json")["dispositions"]
    out = []
    for group, value in sorted(disp.items()):
        if (
            value != "reserved_holdout"
            or not audit[group]["confirmatory_eligibility"]["eligible_strict_unexposed"]
        ):
            continue
        digests = {
            view: {n: f["sha256"] for n, f in views.get(view, {}).get("files", {}).items()}
            for view in sorted(
                {v["view"] for v in facts.values() if v["independent_group"] == group}
            )
        }
        cluster = audit[group]["cluster_id"]
        out.append(_record("earlier", group, cluster, cluster, digests))
    return out


def _record(source, group, best, cautious, digests, rows=None):
    return {
        "cluster_best": best,
        "cluster_cautious": cautious,
        "group": group,
        "rows": rows,
        "source": source,
        "view_sha256": digests,
    }


def openml() -> list[dict]:
    reg = EV / "confirmatory_registry_2026-12-19"
    leave = {r["did"] for r in _load(reg / "origin_reading.json")["rows"] if r["leaves_reserve"]}
    cls = {r["did"]: r["origin_class"] for r in _load(reg / "origin_reading.json")["rows"]}
    views = _load(reg / "experimental_views.json")
    out = []
    for row in _load(reg / "dispositions.json")["rows"]:
        did = row["did"]
        if row["disposition"] != "protected_reserve_floor_met" or did in leave:
            continue
        view = f"openml_{did}"
        digests = {view: {n: f["sha256"] for n, f in views[view]["files"].items()}}
        block = BLOCKS.get(cls[did])
        best = "world_bank" if cls[did] == "world_bank_ibrd" else view
        out.append(_record("openml", view, best, f"block:{block}" if block else view, digests))
    return out


def zenodo(draw_dirs: list[Path]) -> list[dict]:
    leave, cls = set(), {}
    for d in draw_dirs:
        for r in _load(d / "origin_reading.json")["rows"]:
            cls[r["did"]] = r["origin_class"]
            if r["leaves_reserve"]:
                leave.add(r["did"])
    reg = draw_dirs[-1]  # the last draw's registry holds every table of all draws
    facts = _load(reg / "views_registry/readiness_facts.json")["facts"]
    views = _load(reg / "views_registry/experimental_views.json")
    out = []
    for fact in sorted(facts.values(), key=lambda f: f["view"]):
        rid = fact["view"].split("_")[1]
        if rid not in cls or rid in leave:
            continue
        if not pe.meets_floor("P-TAB", min(fact["units"], 200000)):
            continue
        digests = {fact["view"]: {n: f["sha256"] for n, f in views[fact["view"]]["files"].items()}}
        block = "event_wwv" if rid == WWV_FIRST_RECORD else BLOCKS.get(cls[rid])
        out.append(
            _record(
                "zenodo",
                fact["view"],
                fact["view"],
                f"block:{block}" if block else fact["view"],
                digests,
                fact["units"],
            )
        )
    return out


def build() -> dict:
    zen = [
        EV / "acquisition_zenodo_2026-12-19",
        EV / "acquisition_zenodo_draw2_2026-12-19",
        EV / "acquisition_zenodo_draw3_2026-12-20",
    ]
    records = earlier() + openml() + zenodo(zen)
    by_source = {
        s: [r for r in records if r["source"] == s] for s in ("earlier", "openml", "zenodo")
    }
    return {
        "frozen": False,
        "records": records,
        "summary": {
            "clusters_best": len({r["cluster_best"] for r in records}),
            "clusters_cautious": len({r["cluster_cautious"] for r in records}),
            "records": len(records),
            "records_by_source": {s: len(v) for s, v in by_source.items()},
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = build()
    args.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["summary"]))


if __name__ == "__main__":
    main()
