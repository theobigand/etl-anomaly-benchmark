"""Independence signals for Zenodo candidates from public record metadata, never from data.

For each Zenodo record of a candidate list, the public metadata is read (concept record, uploader
account, creators with ORCID identifiers, related identifiers, grants, communities). Nothing of the
data files, labels or scores is read. Records are linked in three tiers, cumulative:
  1  versions of one record (same concept record) or a relation of the version family between
     two candidates (isVersionOf, hasVersion, isNewVersionOf, isPreviousVersionOf, isIdenticalTo)
  2  the same uploader account or the same ORCID identifier
  3  the same related-identifier target (a paper, repository or dataset), the same grant, the same
     community, or the same normalized creator name
The linkage is a union-find on the candidate clusters of the list, so each tier reports how many
clusters remain. With ``max_group``, a key shared by more records than that is reported as a
platform key (an aggregating uploader or a broad community) and does not link. A link is evidence
of possible dependence, not proof; the absence of a link is not proof of independence.

    python -m tools.zenodo_linkage fetch --list <candidate_list> --out <metadata.json>
    python -m tools.zenodo_linkage link --list <candidate_list> --metadata <metadata.json> --out <f>
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

API = "https://zenodo.org/api/records/{}"
VERSION_RELATIONS = {
    "isversionof",
    "hasversion",
    "isnewversionof",
    "ispreviousversionof",
    "isidenticalto",
}


def zenodo_id(group: str) -> str | None:
    match = re.fullmatch(r"zenodo_(\d+)", group)
    return match.group(1) if match else None


def slim(record: dict) -> dict:
    """The metadata kept: no file, no statistics, no description."""
    meta = record.get("metadata", {})
    return {
        "id": str(record.get("id")),
        "conceptrecid": str(record.get("conceptrecid", "")),
        "doi": record.get("doi"),
        "owners": [str(o.get("id")) for o in record.get("owners", [])],
        "creators": [
            {k: c.get(k) for k in ("name", "orcid", "affiliation")}
            for c in meta.get("creators", [])
        ],
        "related": [
            {"relation": r.get("relation"), "identifier": r.get("identifier")}
            for r in meta.get("related_identifiers", [])
        ],
        "grants": [str(g.get("code") or g.get("id")) for g in meta.get("grants", [])],
        "communities": [str(c.get("id")) for c in meta.get("communities", [])],
        "resource_type": meta.get("resource_type", {}),
        "publication_date": meta.get("publication_date"),
    }


def normalize_name(name: str) -> str:
    return re.sub(r"[^a-z]", "", (name or "").lower())


def normalize_target(identifier: str) -> str:
    return re.sub(r"^https?://(dx\.)?(doi\.org/)?", "", (identifier or "").strip().lower()).rstrip(
        "/"
    )


def signals(meta: dict) -> dict[int, set[str]]:
    """Tier -> the keys that link records of that tier when two records share one."""
    own = {meta["id"], normalize_target(meta.get("doi") or "")}
    tier1 = {f"concept:{meta['conceptrecid']}"} if meta["conceptrecid"] else set()
    tier1 |= {
        f"version:{normalize_target(r['identifier'])}"
        for r in meta["related"]
        if str(r["relation"]).lower() in VERSION_RELATIONS
    }
    tier1 |= {f"version:{o}" for o in own if o}
    tier2 = {f"owner:{o}" for o in meta["owners"]}
    tier2 |= {f"orcid:{c['orcid']}" for c in meta["creators"] if c.get("orcid")}
    tier3 = {
        f"target:{normalize_target(r['identifier'])}"
        for r in meta["related"]
        if str(r["relation"]).lower() not in VERSION_RELATIONS
    }
    tier3 |= {f"grant:{g}" for g in meta["grants"]}
    tier3 |= {f"community:{c}" for c in meta["communities"]}
    tier3 |= {f"name:{normalize_name(c['name'])}" for c in meta["creators"] if c.get("name")}
    return {1: tier1, 2: tier2, 3: tier3}


def link(records: list[dict], metadata: dict[str, dict], max_group: int | None = None) -> dict:
    """Clusters of the list after merging linked Zenodo records, cumulatively by tier."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def count(key: str) -> int:
        return len({find(f"{key}:{r[key]}") for r in records})

    base = {"cautious": count("cluster_cautious"), "best": count("cluster_best")}
    zenodo = {r["group"]: zenodo_id(r["group"]) for r in records if zenodo_id(r["group"])}
    by_group = {r["group"]: r for r in records}
    tiers, links, platform_keys = {}, {}, {}
    for tier in (1, 2, 3):
        index = defaultdict(set)
        for group, zid in zenodo.items():
            if zid in metadata:
                for key in signals(metadata[zid])[tier]:
                    index[key].add(group)
        merged, platform = [], []
        for key, groups in sorted(index.items()):
            if max_group is not None and len(groups) > max_group:
                platform.append({"key": key, "records": len(groups)})  # a platform, not a source
            elif len(groups) > 1:
                ordered = sorted(groups)
                merged.append({"key": key, "groups": ordered})
                for other in ordered[1:]:
                    for field in ("cluster_cautious", "cluster_best"):
                        a, b = (
                            f"{field}:{by_group[ordered[0]][field]}",
                            f"{field}:{by_group[other][field]}",
                        )
                        parent[find(a)] = find(b)
        links[str(tier)] = merged
        platform_keys[str(tier)] = platform
        tiers[str(tier)] = {"cautious": count("cluster_cautious"), "best": count("cluster_best")}
    return {
        "records": len(records),
        "zenodo_records": len(zenodo),
        "with_metadata": sum(1 for z in zenodo.values() if z in metadata),
        "clusters_before": base,
        "clusters_after_cumulative_tier": tiers,
        "max_group": max_group,
        "platform_keys_not_linked": platform_keys,
        "links": links,
    }


def fetch(ids: list[str], pause: float = 1.2, retries: int = 3) -> dict[str, dict]:
    out = {}
    for zid in ids:
        for attempt in range(retries):
            try:
                request = urllib.request.Request(
                    API.format(zid), headers={"User-Agent": "dataset-metadata-audit"}
                )
                with urllib.request.urlopen(request, timeout=30) as response:
                    out[zid] = slim(json.load(response))
                break
            except Exception as error:  # a record that cannot be read is reported, not dropped
                if attempt == retries - 1:
                    out[zid] = {"id": zid, "error": f"{type(error).__name__}: {error}"[:200]}
                time.sleep(pause * (attempt + 2))
        time.sleep(pause)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "link"):
        p = sub.add_parser(name)
        p.add_argument("--list", type=Path, required=True)
        p.add_argument("--out", type=Path, required=True)
        if name == "link":
            p.add_argument("--metadata", type=Path, required=True)
            p.add_argument(
                "--max-group", type=int, help="a key shared by more records is a platform"
            )
    args = parser.parse_args()
    records = json.loads(args.list.read_text())["records"]
    if args.cmd == "fetch":
        ids = sorted({zenodo_id(r["group"]) for r in records if zenodo_id(r["group"])})
        args.out.write_text(json.dumps(fetch(ids), indent=1, sort_keys=True) + "\n")
    else:
        metadata = {
            k: v for k, v in json.loads(args.metadata.read_text()).items() if "error" not in v
        }
        args.out.write_text(
            json.dumps(link(records, metadata, args.max_group), indent=1, sort_keys=True) + "\n"
        )


if __name__ == "__main__":
    main()
