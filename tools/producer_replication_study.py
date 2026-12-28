"""Reference revisions across producers: replay, operating points and revision logs (#521).

Protocol: docs/roadmap/PRODUCER_REPLICATION_PROTOCOL_2026-12-28.md.

    python -m tools.producer_replication_study --cache DIR --pudl DIR --store DIR --out DIR
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from tools import clustered_revision_study as cr
from tools import pudl_eligibility as pl
from tools import pudl_revisions as rv
from tools import staged_reconciliation_study as st

MATERIAL = 1e-3
BUDGETS = (0.01, 0.05, 0.10)
MAGNITUDES = (0.0005, 0.0009, 0.0011, 0.002, 0.01, 0.1)
LOGS = ("complete", "lost01", "lost10", "spurious10", "delayed", "published")
PERSISTENT = (("missing_random", 0.05), ("scaled", 0.05))
FAULT_WORD = r"error|incorrect|mistake|bug|typo|duplicat|wrong"

STATES = ("ak", "al", "ar", "az", "ca", "co")
QWI_RELEASES = ("R2026Q2", "R2026Q3", "R2026Q4")
QWI_MEASURES = ["Emp", "EmpEnd", "HirA", "Sep", "EarnS"]
DATES = [f"{y}-{m:02d}-01" for y in (2020, 2021, 2022) for m in (1, 4, 7, 10)][2:] + ["2023-01-01"]
JHU = ("CSSEGISandData/COVID-19", "csse_covid_19_data/csse_covid_19_time_series/")
DPC = ("pcm-dpc/COVID-19", "dati-province/dpc-covid19-ita-province.csv")


def get(url: str, path: Path) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "research-script/1.0"})
        with urllib.request.urlopen(request) as response:
            partial = path.with_name(path.name + ".part")
            partial.write_bytes(response.read())
        partial.replace(path)
    return path


def commit_before(repo: str, file: str, date: str, cache: Path) -> tuple[str, str]:
    """(sha, commit time) of the last commit of a file before a date."""
    name = f"{repo.split('/')[0]}-{Path(file).stem}-{date}.json"
    url = f"https://api.github.com/repos/{repo}/commits?path={file}&until={date}T00:00:00Z"
    found = json.loads(get(url + "&per_page=1", cache / "commits" / name).read_text())[0]
    return found["sha"], found["commit"]["committer"]["date"]


def keyed(table: pd.DataFrame, key: list[str]) -> pd.DataFrame:
    """Add a per-record identifier that survives the alignment as a measure that never differs."""
    hashed = pd.util.hash_pandas_object(table[key].astype(str), index=False).to_numpy()
    return table.assign(__kid=(hashed % (2**50)).astype("float64"))


# Each loader yields (series, version, table); key and total column are fixed per series.


def qwi(state: str, release: str, cache: Path) -> pd.DataFrame:
    name = f"qwi_{state}_sa_f_gc_ns_op_u.csv.gz"
    url = f"https://lehd.ces.census.gov/data/qwi/{release}/{state}/{name}"
    text = ["geography", "industry", "ownercode", "sex", "agegrp"]
    raw = pd.read_csv(
        get(url, cache / release / name),
        usecols=[*text, "year", "quarter", *QWI_MEASURES],
        dtype={c: str for c in text},
    )
    raw[QWI_MEASURES] = raw[QWI_MEASURES].astype("float64")
    raw["report_date"] = raw.pop("year").astype(str) + "Q" + raw.pop("quarter").astype(str)
    return raw.rename(columns={"agegrp": "energy_source_code"})


def jhu(date: str, cache: Path) -> pd.DataFrame:
    repo, folder = JHU
    parts = []
    for measure in ("confirmed", "deaths"):
        file = f"{folder}time_series_covid19_{measure}_US.csv"
        sha, _ = commit_before(repo, file, date, cache)
        url = f"https://raw.githubusercontent.com/{repo}/{sha}/{file}"
        wide = pd.read_csv(get(url, cache / sha[:10] / Path(file).name))
        dates = [c for c in wide.columns if c[:1].isdigit()]
        long = wide.melt(
            ["UID", "Combined_Key", "Province_State"], dates, "report_date", value_name=measure
        )
        long[measure] = long[measure].astype("float64")
        parts.append(long)
    both = parts[0].merge(parts[1].drop(columns="Province_State"), how="outer",
                          on=["UID", "Combined_Key", "report_date"])  # fmt: skip
    both["report_date"] = pd.to_datetime(both["report_date"], format="%m/%d/%y")
    both["report_date"] = both["report_date"].dt.strftime("%Y-%m-%d")
    return both.rename(columns={"Province_State": "energy_source_code"})


def dpc(date: str, cache: Path) -> pd.DataFrame:
    repo, file = DPC
    sha, _ = commit_before(repo, file, date, cache)
    url = f"https://raw.githubusercontent.com/{repo}/{sha}/{file}"
    raw = pd.read_csv(
        get(url, cache / sha[:10] / Path(file).name),
        usecols=["data", "codice_regione", "codice_provincia", "totale_casi"],
        dtype={"codice_regione": str, "codice_provincia": str},
        encoding="utf-8-sig",
    )
    raw["report_date"] = raw.pop("data").str[:10]
    raw["totale_casi"] = raw["totale_casi"].astype("float64")
    return raw.rename(columns={"codice_regione": "energy_source_code"})


def series(cache: Path, pudl: Path):
    """(name, producer, key, total column, versions, loader) for every series."""
    for table, total in cr.TOTALS.items():
        key = pl.primary_key(rv.RELEASES[-1], table, pudl)

        def load(release, table=table):
            return pd.read_parquet(pl.fetch(release, f"{table}.parquet", pudl))

        yield table.split("__monthly_")[1], "PUDL", key, total, rv.RELEASES, load
    for state in STATES:
        key = ["report_date", "geography", "industry", "ownercode", "sex", "energy_source_code"]

        def load(release, state=state):
            return qwi(state, release, cache)

        yield f"qwi_{state}", "LEHD", key, "Emp", QWI_RELEASES, load
    key = ["report_date", "UID", "energy_source_code"]
    yield "jhu_us", "JHU", key, "confirmed", DATES, lambda d: jhu(d, cache)
    key = ["report_date", "energy_source_code", "codice_provincia"]
    yield "dpc_province", "DPC", key, "totale_casi", DATES, lambda d: dpc(d, cache)


def published_log(errata: pd.DataFrame, records: pd.DataFrame, after: str, until: str):
    """Identifiers listed between two version times, and the counts needed to describe the log."""
    us = errata[errata["File"].str.lower().str.contains("_us")]
    when = pd.to_datetime(us["Update Date"], format="mixed")
    start, end = (pd.Timestamp(t).tz_localize(None) for t in (after, until))
    us = us[(when > start) & (when <= end)]
    rows = us.assign(day=us["Field Updated"].str.split(";")).explode("day")
    day = pd.to_datetime(rows["day"].str.strip(), format="mixed", errors="coerce")
    rows = rows.assign(report_date=day.dt.strftime("%Y-%m-%d"), Combined_Key=rows["Location"])
    listed = rows[["report_date", "Combined_Key"]].dropna().drop_duplicates()
    found = records.merge(listed, on=["report_date", "Combined_Key"])
    return found["__kid"].to_numpy(), {"entries": len(listed), "matched": len(found)}


def cases(m: cr.Month, logged: np.ndarray, rng_of):
    """(case name, share, output) of one load: clean first, then every fault."""
    yield "none", 0.0, (m.old, m.a, np.zeros(len(m.old), dtype=int))
    number = 0
    for kind in cr.FAULTS:
        for share in st.SHARES:
            number += 1
            yield kind, share, cr.faulted(m, kind, share, rng_of(number))
    rows = np.flatnonzero(m.old)
    for share in (0.05, 0.20):
        for d in MAGNITUDES:
            number += 1
            at = rng_of(number).choice(rows, max(2, round(share * len(rows))), replace=False)
            a = m.a.copy()
            a[at, m.total] *= 1 + d
            yield f"times_{d}", share, (m.old, a, np.zeros(len(m.old), dtype=int))
    k = max(2, round(0.05 * len(rows)))
    sides = {"revised": np.flatnonzero(m.old & logged)}
    sides["unrevised"] = np.flatnonzero(m.old & ~logged)
    if min(len(v) for v in sides.values()) >= k:
        for side, pool in sides.items():
            for kind in ("scaled", "missing"):
                number += 1
                at = rng_of(number).choice(pool, k, replace=False)
                present, a = m.old.copy(), m.a.copy()
                if kind == "scaled":
                    a[at, m.total] *= 1.1
                else:
                    present[at] = False
                yield f"{kind}_on_{side}", 0.05, (present, a, np.zeros(len(m.old), dtype=int))


def logs_of(m: cr.Month, kid: int, previous: np.ndarray, listed, rng) -> dict[str, np.ndarray]:
    complete = (m.old ^ m.new) | (m.old & m.new & cr.disagrees(m.a, m.b, 0.0))
    ids = np.where(m.old, m.a[:, kid], m.b[:, kid])
    logs = {
        "complete": complete,
        "lost01": complete & (rng.random(len(ids)) >= 0.01),
        "lost10": complete & (rng.random(len(ids)) >= 0.10),
        "spurious10": complete | (rng.random(len(ids)) < 0.10),
        "delayed": np.isin(ids, previous),
    }
    if listed is not None:
        logs["published"] = np.isin(ids, listed)
    return logs


def replay(name: str, producer: str, key: list[str], total: str, versions, load, cache: Path):
    """Raw scores (one row per pair, load, seed and case) and per-pair descriptions."""
    scores: list[dict] = []
    described: list[dict] = []
    revised: list[np.ndarray] = []
    previous = np.empty(0)
    errata = None
    if producer == "JHU":
        url = f"https://raw.githubusercontent.com/{JHU[0]}/master/{JHU[1]}Errata.csv"
        errata = pd.read_csv(get(url, cache / "Errata.csv"), dtype=str, encoding="utf-8-sig")
    old = keyed(load(versions[0]), key)
    for p, (first, second) in enumerate(zip(versions, versions[1:], strict=False)):
        new = keyed(load(second), key)
        pair = f"{first}..{second}"
        info = {"series": name, "producer": producer, "pair": pair}
        for label, table in (("before", old), ("after", new)):
            info[f"repeated_keys_{label}"] = float(table.duplicated(key).mean())
        info["no_history"] = float((~new["__kid"].isin(old["__kid"])).mean())
        listed = None
        if errata is not None:
            file = f"{JHU[1]}time_series_covid19_confirmed_US.csv"
            times = [commit_before(JHU[0], file, v, cache)[1] for v in (first, second)]
            listed, counts = published_log(errata, new, *times)
            info |= counts
        shared = [c for c in old.columns if c in new and c not in key]
        measures = [c for c in shared if old[c].dtype.kind == "f"]  # as cr.months orders them
        kid = measures.index("__kid")
        changed, material, matched, rounding, added, removed = [], [], 0, 0, 0, 0
        per_load: list[tuple[int, bool]] = []
        hits = 0
        for i, (month, m) in enumerate(cr.months(old, new, key, total)):
            both = m.old & m.new
            exact = both & cr.disagrees(m.a, m.b, 0.0)
            big = both & cr.disagrees(m.a, m.b, MATERIAL)
            ids = np.where(m.old, m.a[:, kid], m.b[:, kid])
            matched += int(both.sum())
            rounding += int((exact & ~big).sum())
            added += int((m.new & ~m.old).sum())
            removed += int((m.old & ~m.new).sum())
            apart = big | (m.old ^ m.new)
            per_load.append((int(apart.sum()), bool((exact | (m.old ^ m.new)).any())))
            material.append(ids[apart])
            changed.append(ids[exact | (m.old ^ m.new)])
            if listed is not None:
                hits += int(np.isin(ids[exact], listed).sum())
            for seed in st.SEEDS:
                logs = logs_of(m, kid, previous, listed, np.random.default_rng([seed, p, i]))
                if p == 0:
                    logs.pop("delayed")

                def rng_of(c, seed=seed, p=p, i=i):
                    return np.random.default_rng([seed, p, i, c])

                for fault, share, out in cases(m, logs["complete"], rng_of):
                    row = {"pair": pair, "load": month, "seed": seed, "fault": fault}
                    row["share"] = share
                    for tau, method, value in cr.score(m, *out, logs):
                        row[f"{method}@{tau:g}"] = value
                    scores.append(row)
        counts = np.sort([n for n, _ in per_load])[::-1]
        top = int(np.ceil(len(counts) / 10))
        info |= {
            "loads": len(counts),
            "loads_any_exact": float(np.mean([e for _, e in per_load])),
            "loads_any_material": float(np.mean(counts > 0)),
            "rounding_records": rounding / max(matched, 1),
            "added_records": added / max(matched, 1),
            "removed_records": removed / max(matched, 1),
            "material_records": float(counts.sum() / max(matched, 1)),
            "top_tenth_share": float(counts[:top].sum() / max(counts.sum(), 1)),
        }
        if listed is not None:
            altered = np.concatenate(changed)
            in_both = info["matched"] and int(np.isin(listed, altered).sum())
            info |= {"revised_listed": hits / max(int(np.isin(altered, new["__kid"]).sum()), 1)}
            info |= {"listed_changed": in_both / max(info["matched"], 1)}
        described.append(info)
        revised.append(np.unique(np.concatenate(material)))
        previous = np.unique(np.concatenate(changed))
        old = new
        print(name, pair, info["loads"], flush=True)
    keys, times = np.unique(np.concatenate(revised), return_counts=True)
    repeated = float((times >= 2).sum() / max(len(keys), 1))
    for info in described:
        info["revised_keys_repeating"] = repeated
    return pd.DataFrame(scores), described


def matched_cut(clean: np.ndarray, budget: float) -> float:
    """The lowest cutoff that keeps the share of these clean scores above it within the budget."""
    ordered = np.sort(clean)
    return float(ordered[int(np.ceil(len(ordered) * (1 - budget) - 1e-9)) - 1])


def states(now: pd.DataFrame, pair: str) -> list[dict]:
    out = []
    for column in [c for c in now.columns if c.split("@")[0] in LOGS]:
        method, tau = column.split("@")
        if now[column].isna().all():
            continue
        clean = now.loc[now["fault"] == "none", column]
        for (fault, share), faults in now[now["fault"] != "none"].groupby(["fault", "share"]):
            s = faults[column]
            row = dict(method=method, tau=float(tau), point="three_state", pair=pair)
            row |= dict(world="", fault=fault, share=share)
            row |= dict(recall=(s == cr.FAULT).mean(), far=(clean == cr.FAULT).mean())
            row |= dict(missed=(s == cr.CONSISTENT).mean())
            row |= dict(abstain_clean=(clean == cr.CANNOT_TELL).mean())
            row |= dict(abstain_faulty=(s == cr.CANNOT_TELL).mean())
            row["coverage"] = float((pd.concat([clean, s]) != cr.CANNOT_TELL).mean())
            out.append(row)
    return out


def summarise(raw: pd.DataFrame) -> pd.DataFrame:
    """Recall and false alerts per evaluated pair, seed, method, operating point and fault."""
    pairs = list(dict.fromkeys(raw["pair"]))
    columns = [c for c in raw.columns if c.split("@")[0] in ("record", "key", "aggregate")]
    out: list[dict] = []
    for seed, mine in raw.groupby("seed"):
        by_pair = {p: g for p, g in mine.groupby("pair", sort=False)}
        for e, pair in enumerate(pairs[1:], start=1):
            now, past = by_pair[pair], pd.concat(by_pair[q] for q in pairs[:e])
            clean_now = now[now["fault"] == "none"]
            faults = now[now["fault"] != "none"].groupby(["fault", "share"])
            for column in columns:
                method, tau = column.split("@")
                tau = float(tau)
                clean = clean_now[column].to_numpy()
                earlier = past.loc[past["fault"] == "none", column].to_numpy()
                points = {"strict": tau if method == "aggregate" else 0.0}
                budgets = BUDGETS if method == "record" else (0.05,)
                for b in budgets:
                    points[f"percentile_{round(100 * b)}"] = st.cutoff(earlier, b)
                    if method == "record":
                        points[f"matched_{round(100 * b)}"] = matched_cut(clean, b)
                worlds = [("", points)]
                for fault, share in PERSISTENT if method == "record" else ():
                    seen = past[(past["fault"] == fault) & (past["share"] == share)][column]
                    worlds.append(
                        (f"persistent_{fault}", {"percentile_5": st.cutoff(seen.to_numpy())})
                    )
                for world, cuts in worlds:
                    for point, cut in cuts.items():
                        far = float((clean > cut).mean())
                        for (fault, share), part in faults:
                            if world and world != f"persistent_{fault}":
                                continue
                            if world and share != 0.05:
                                continue
                            row = dict(seed=seed, method=method, tau=tau, point=point, pair=pair)
                            row |= dict(world=world, fault=fault, share=share, far=far)
                            row["recall"] = float((part[column] > cut).mean())
                            out.append(row)
            out += [dict(r, seed=seed) for r in states(now, pair)]
    return pd.DataFrame(out)


def break_even(recall_s, far_s, recall_p, far_p, prior):
    """Cost of a missed faulty load, in unnecessary alerts, above which strict is cheaper.

    None when one rule is at least as good on both counts.
    """
    gain, price = recall_s - recall_p, far_s - far_p
    if gain * price <= 0:
        return None
    return float((1 - prior) * price / (prior * gain))


def over_pairs(per_pair: pd.DataFrame) -> pd.DataFrame:
    keys = ["producer", "series", "world", "method", "tau", "point", "fault", "share"]
    values = [c for c in ("recall", "far", "missed", "abstain_clean", "abstain_faulty", "coverage")
              if c in per_pair]  # fmt: skip
    mean = per_pair.groupby([*keys, "pair"])[values].mean().reset_index()
    grouped = mean.groupby(keys)
    out = grouped[values].mean()
    for name in ("recall", "far"):
        out[f"{name}_low"], out[f"{name}_high"] = grouped[name].min(), grouped[name].max()
    out["pairs"] = grouped.size()
    for prior in (0.01, 0.1):
        flagged = prior * out["recall"] + (1 - prior) * out["far"]
        out[f"precision_at_{round(100 * prior)}pct"] = prior * out["recall"] / flagged
    return out.reset_index()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("cache", "pudl", "store", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    args.store.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    per_pair, described = [], []
    for name, producer, key, total, versions, load in series(args.cache, args.pudl):
        raw_path = args.store / f"{name}.parquet"
        info_path = args.store / f"{name}.json"
        if info_path.exists():
            raw, info = pd.read_parquet(raw_path), json.loads(info_path.read_text())
        else:
            raw, info = replay(name, producer, key, total, versions, load, args.cache)
            raw.to_parquet(raw_path, index=False)
            info_path.write_text(json.dumps(info, indent=1) + "\n")
        described += info
        per_pair.append(summarise(raw).assign(series=name, producer=producer))
    full = pd.concat(per_pair, ignore_index=True)
    full.to_parquet(args.store / "per_pair.parquet", index=False)
    over_pairs(full).round(4).to_csv(args.out / "over_pairs.csv.gz", index=False)
    pd.DataFrame(described).round(4).to_csv(args.out / "revisions.csv", index=False)
    commits = {
        p.stem: json.loads(p.read_text())[0]["sha"] for p in (args.cache / "commits").glob("*.json")
    }
    (args.out / "versions.json").write_text(json.dumps(commits, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
