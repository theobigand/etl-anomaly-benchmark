"""Outcome-blind discovery and seeded draw of public transit feeds for the relational stratum.

Source: the Mobility Database catalogue (``feeds_v2.csv``), one public catalogue. Every GTFS entry
is logged with a decision and a reason. Rules fixed before any feed was downloaded:

1. status must be ``active`` and the entry must not be a redirect;
2. the download needs no authentication (``urls.authentication_type`` empty or 0) and a direct URL;
3. a licence URL must be stated and match the open-licence patterns below (Creative Commons, Open
   Data Commons, Open Government Licence, a national open-data portal licence page); an entry with
   no stated licence is excluded, not guessed;
4. French feeds are excluded from the draw: the relational stratum already draws a third of its
   groups from the French national access point, and the draw is meant to widen the source base;
5. one provider counts once (its first feed in catalogue order); one country contributes at most
   ``cap`` feeds, picked by the seeded shuffle, so no country dominates.

The draw is a seeded shuffle over the remaining providers; the first ``count`` form the candidate
list. Nothing but catalogue metadata is read: no feed is opened and no outcome exists for any.

    python -m tools.gtfs_candidates --catalogue feeds_v2.csv --out <dir> --seed 20261219 \
        --count 90 --cap 4
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from collections import Counter
from pathlib import Path

OPEN = re.compile(
    r"creativecommons\.org|opendatacommons\.org|nationalarchives\.gov\.uk/doc/open-government"
    r"|data\.gouv\.fr/(?:fr/)?licen[cs]es?|etalab|opendata|open-?data|datenlizenz|govdata"
    r"|trafiklab\.se|nap\.transportes\.gob\.es|transitfeeds",
    re.I,
)
EXCLUDED_COUNTRIES = {"FR"}


def decide(row: dict[str, str]) -> tuple[str, str]:
    """(decision, reason) of one catalogue row."""
    if row["data_type"] != "gtfs":
        return "exclude", "not a static GTFS feed"
    if row["status"] != "active" or row["redirect.id"]:
        return "exclude", "not active or redirected"
    if row["urls.authentication_type"] not in ("", "0") or not row["urls.direct_download"]:
        return "exclude", "needs authentication or has no direct download"
    licence = row["urls.license"].strip()
    if not licence:
        return "exclude", "no licence stated"
    if not OPEN.search(licence):
        return "exclude", "licence is not a recognised open licence"
    if row["location.country_code"] in EXCLUDED_COUNTRIES | {""}:
        return "exclude", "country already drawn from heavily (or unknown)"
    return "include", "meets the fixed rules"


def draw(rows: list[dict[str, str]], seed: int, count: int, cap: int) -> tuple[list, list]:
    """Log every row; select by seeded shuffle, one feed per provider, ``cap`` per country."""
    log, pool, seen = [], [], set()
    for row in rows:
        if row["data_type"] != "gtfs":
            continue
        decision, reason = decide(row)
        if decision == "include":
            key = row["provider"].strip().lower()
            if key in seen:
                decision, reason = (
                    "exclude",
                    "provider already has an earlier feed in the catalogue",
                )
            else:
                seen.add(key)
                pool.append(row)
        log.append(
            {
                "id": row["id"],
                "provider": row["provider"],
                "country": row["location.country_code"],
                "licence": row["urls.license"],
                "decision": decision,
                "reason": reason,
            }
        )
    random.Random(seed).shuffle(pool)
    per_country: Counter = Counter()
    chosen = []
    for row in pool:
        country = row["location.country_code"]
        if per_country[country] >= cap:
            continue
        per_country[country] += 1
        chosen.append(row)
        if len(chosen) == count:
            break
    return log, chosen


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogue", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261219)
    parser.add_argument("--count", type=int, default=90)
    parser.add_argument("--cap", type=int, default=4)
    args = parser.parse_args()
    with args.catalogue.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    log, chosen = draw(rows, args.seed, args.count, args.cap)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "discovery_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    keep = ("id", "provider", "location.country_code", "urls.direct_download", "urls.license")
    (args.out / "selection.json").write_text(
        json.dumps(
            {
                "seed": args.seed,
                "cap": args.cap,
                "candidates": [{k: r[k] for k in keep} for r in chosen],
            },
            indent=1,
        )
        + "\n"
    )
    print(json.dumps(Counter(r["decision"] for r in log)), len(chosen), "drawn")


if __name__ == "__main__":
    main()
