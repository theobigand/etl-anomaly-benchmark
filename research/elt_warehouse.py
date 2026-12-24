"""Load the raw tables of the research and operational warehouse (#341).

It copies, and never computes a result: the dataset catalog (``dataset_inventory --out``), the KPI
catalog output (``kpi_catalog --output``), the committed utilization ledger, exposure inventory and
study reports, the project's own job records (``telemetry_jobs``) and one seeded synthetic order
scenario. Models, tests and lineage are the dbt project ``platform/dbt_warehouse``. No dataset file,
row-level label or raw score is opened. Loading again replaces the snapshot tables and only appends
to the job tables. ``make warehouse`` runs the whole flow.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

import scenario as sc
import telemetry_jobs

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "verification/evidence/dataset_registry_v2"
#: columns of the lineage index written by research/report_lineage.py
LINEAGE_COLUMNS = (
    "report_path",
    "report_sha256",
    "arm",
    "cluster",
    "group_id",
    "detector",
    "directory",
    "run_origin",
    "run",
    "digest",
    "result_sha256",
)
CATALOG_COLUMNS = [
    "dataset_id",
    "kind",
    "group_id",
    "licence",
    "licence_evidence",
    "publisher_version",
    "acquisition_revision",
    "content_hash",
    "origin",
    "partition",
    "protected_reserve",
    "exposure",
    "disposition",
    "registry",
]
STAGES = ("acquired", "structurally_compatible", "executable", "executed")


def _table(con: Any, name: str, columns: str, rows: Iterable[Sequence[Any]]) -> int:
    """Replace one snapshot table."""
    con.execute(f"create or replace table {name} ({columns})")
    rows = [list(row) for row in rows]
    if rows:
        con.executemany(f"insert into {name} values ({','.join('?' * len(rows[0]))})", rows)
    return len(rows)


def catalog_rows(text: str) -> Iterable[list[Any]]:
    for line in text.splitlines():
        record = json.loads(line)
        yield [record[name] for name in CATALOG_COLUMNS]


def ledger_rows(root: Path) -> Iterable[list[Any]]:
    """One row per provenance group and stage it has reached or not."""
    ledger = json.loads((root / REGISTRY / "utilization_ledger.json").read_text())["groups"]
    exposed = json.loads((root / REGISTRY / "exposure_inventory.json").read_text())["inventory"]
    clusters = set(exposed["outcome_exposed_clusters"])
    for group, entry in sorted(ledger.items()):
        for stage in STAGES:
            yield [
                group,
                entry["cluster"],
                stage,
                entry["stages"][stage]["status"] == "yes",
                entry["cluster"] in clusters,
            ]


def study_rows(root: Path) -> Iterable[list[Any]]:
    """The arm estimates of the committed study reports, with the file they come from."""
    for path in sorted((root / "verification" / "evidence").glob("*/analysis/*.json")):
        content = path.read_bytes()
        report = json.loads(content)
        arms = report.get("arms") if isinstance(report, dict) else None
        if not isinstance(arms, dict):
            continue
        for arm, value in sorted(arms.items()):
            found = value.get("analysis") if isinstance(value, dict) else None
            if not isinstance(found, dict) or "mean" not in found:
                continue
            low, high = found.get("t_ci95") or (None, None)
            yield [
                path.parents[1].name,
                path.name,
                arm,
                found.get("n"),
                found.get("curators"),
                found["mean"],
                found.get("median"),
                low,
                high,
                path.relative_to(root).as_posix(),
                hashlib.sha256(content).hexdigest(),
            ]


def lineage_rows(root: Path) -> Iterable[list[Any]]:
    """The stored runs behind each published estimate, from the committed lineage indexes."""
    for path in sorted((root / "verification" / "evidence").glob("report_lineage_*/*.csv.gz")):
        with gzip.open(path, "rt", newline="") as handle:
            yield from ([row[f] for f in LINEAGE_COLUMNS] for row in csv.DictReader(handle))


CONNECTOR_COUNTS = (
    "delivered",
    "loaded",
    "quarantined",
    "duplicates",
    "deferred",
    "refused",
    "late",
    "retries",
)


def connector_rows(log: Path | None) -> Iterable[list[Any]]:
    """One row per connector run of a ``connectors`` run log; none without a log."""
    if log is None:
        return
    for line in log.read_text().splitlines():
        record = json.loads(line)
        yield [record["batch"], record["connector"], *(record[n] for n in CONNECTOR_COUNTS)]


AIOPS_COLUMNS = {
    "raw_incident": "incident_id varchar, pipeline_run_id varchar, component varchar, "
    "status varchar, leading_cause varchar, candidates varchar, confidence_margin double, "
    "also_suspected varchar, propagation varchar, interacting varchar, advice varchar, "
    "model_version varchar, model_status varchar, provenance varchar",
    "raw_model_window": "window_name varchar, model_version varchar, largest_input_psi double, "
    "recall double, false_per_1000 double, action varchar",
    "raw_aiops_method": "pool varchar, task varchar, method varchar, coverage double, "
    "correct_of_all double, average_precision double, recall double, false_per_1000 double",
}


def aiops_rows(directory: Path | None) -> dict[str, list[list[Any]]]:
    """Incidents, monitored windows and compared methods of ``make aiops``; empty without it."""
    rows: dict[str, list[list[Any]]] = {name: [] for name in AIOPS_COLUMNS}
    if directory is None:
        return rows
    incidents = [c.split()[0] for c in AIOPS_COLUMNS["raw_incident"].split(", ")]
    for line in (directory / "incidents.jsonl").read_text().splitlines():
        record = json.loads(line)
        rows["raw_incident"].append([record[name] for name in incidents])
    lifecycle = json.loads((directory / "lifecycle.json").read_text())
    for name, window in lifecycle["windows"].items():
        seen = window["monitor"]
        quality = seen["quality"]
        rows["raw_model_window"].append(
            [name, seen["model"], seen["largest_input_psi"], quality["recall"],
             quality["false_per_1000_healthy_runs"], window["adaptation"]["action"]]
        )  # fmt: skip
    report = json.loads((directory / "diagnosis.json").read_text())
    methods = rows["raw_aiops_method"]
    for method, entry in report["detection"]["methods"].items():
        for pool, found in entry["primary"].items():
            methods.append(
                [pool, "detection", method, None, None, None, found["recall"],
                 found["false_per_1000_healthy_runs"]]
            )  # fmt: skip
    for pool, tasks in report["diagnosis"].items():
        for task in ("component", "type"):
            for method, found in tasks[task].items():
                methods.append(
                    [pool, task, method, found["coverage"], found["correct_of_all"],
                     None, None, None]
                )  # fmt: skip
    for pool, horizons in report["prediction"].items():
        for horizon, entry in horizons.items():
            for method, found in entry.items():
                if isinstance(found, dict):
                    score = found["average_precision"]
                    methods.append(
                        [pool, f"prediction_{horizon}", method, None, None, score, None, None]
                    )
    return rows


def scenario_tables(data: dict[str, Any]) -> dict[str, tuple[str, list[list[Any]]]]:
    """The synthetic scenario as delivered by its sources, before any contract."""
    events = data["events"]
    placed = [e for e in events if e["type"] == "order_placed"]
    oracle = sc.expected(data)
    return {
        "raw_scn_customers": (
            "customer_id bigint, tier varchar",
            [list(r) for r in data["customers"]],
        ),
        "raw_scn_products": (
            "sku varchar, price_cents bigint",
            [list(r) for r in data["products"]],
        ),
        "raw_scn_orders": (
            "event_id varchar, order_id bigint, customer_id bigint, ordered_at varchar",
            [[e["event_id"], e["order_id"], e["customer_id"], e["event_time"]] for e in placed],
        ),
        "raw_scn_lines": (
            "event_id varchar, order_id bigint, line_no bigint, sku varchar, qty bigint, "
            "unit_price_cents bigint",
            [
                [e["event_id"], e["order_id"], *(line[c] for c in sc.COLUMNS["order_lines"][1:])]
                for e in placed
                for line in e["lines"]
            ],
        ),
        "raw_scn_status": (
            "event_id varchar, order_id bigint, status varchar",
            [
                [e["event_id"], e["order_id"], e["type"].removeprefix("order_")]
                for e in events
                if e["type"] != "order_placed"
            ],
        ),
        "raw_scn_shipments": (
            "order_id bigint, carrier varchar, shipped_at varchar",
            [list(r) for r in sc.read_shipments(sc.shipments_csv(data["shipments"]))],
        ),
        "raw_scn_expected_revenue": (
            "day varchar, tier varchar, orders bigint, amount_cents bigint",
            oracle["daily_revenue"],
        ),
    }


def load_scenario(
    con: Any, data: dict[str, Any], fail: Callable[[], None] | None = None
) -> dict[str, int]:
    """Replace the scenario raw tables in one transaction: every table is new, or none is."""
    counts = {}
    con.execute("begin")
    try:
        for name, (columns, rows) in scenario_tables(data).items():
            counts[name] = _table(con, name, columns, rows)
            if fail:
                fail()
        con.execute("commit")
    except BaseException:
        con.execute("rollback")
        raise
    return counts


def failure_rows(report: Path | None) -> Iterable[list[Any]]:
    """One row per failure scenario of a ``scenario_failures`` report; none without a report."""
    if report is None:
        return
    for entry in json.loads(report.read_text())["scenarios"]:
        yield [
            entry["scenario"],
            entry["recovered"],
            entry["stable"],
            entry["retried"],
            len(entry["failures"]),
            entry["seconds"],
            entry["recovery_seconds"],
        ]


def load(
    con: Any,
    catalog: Path,
    kpis: Path,
    data: dict[str, Any],
    job_sources: Sequence[Path] = (),
    job_root: Path = ROOT,
    root: Path = ROOT,
    failures: Path | None = None,
    connectors: Path | None = None,
    aiops: Path | None = None,
) -> dict[str, int]:
    """Fill every raw table; return the rows of each (job tables: rows added)."""
    counts = {
        "raw_catalog": _table(
            con,
            "raw_catalog",
            ", ".join(
                f"{name} {'boolean' if name == 'protected_reserve' else 'varchar'}"
                for name in CATALOG_COLUMNS
            ),
            catalog_rows(catalog.read_text()),
        ),
        "raw_group_stage": _table(
            con,
            "raw_group_stage",
            "group_id varchar, cluster varchar, stage varchar, reached boolean, "
            "cluster_outcome_exposed boolean",
            ledger_rows(root),
        ),
        "raw_study_arm": _table(
            con,
            "raw_study_arm",
            "study varchar, report varchar, arm varchar, n integer, curators integer, "
            "mean double, median double, ci_low double, ci_high double, source_path varchar, "
            "source_sha256 varchar",
            study_rows(root),
        ),
        "raw_estimate_run": _table(
            con,
            "raw_estimate_run",
            ", ".join(f"{name} varchar" for name in LINEAGE_COLUMNS),
            lineage_rows(root),
        ),
        "raw_kpi": _table(
            con,
            "raw_kpi",
            "name varchar, status varchar, numerator double, denominator double, source varchar",
            [
                [n, k["status"], k.get("numerator"), k.get("denominator"), k.get("source")]
                for n, k in sorted(json.loads(kpis.read_text()).items())
            ],
        ),
    }
    counts["raw_scn_failures"] = _table(
        con,
        "raw_scn_failures",
        "scenario varchar, recovered boolean, stable boolean, retried boolean, "
        "failures integer, seconds double, recovery_seconds double",
        failure_rows(failures),
    )
    counts["raw_connector_run"] = _table(
        con,
        "raw_connector_run",
        "batch varchar, connector varchar, " + ", ".join(f"{n} bigint" for n in CONNECTOR_COUNTS),
        connector_rows(connectors),
    )
    for name, found in aiops_rows(aiops).items():
        counts[name] = _table(con, name, AIOPS_COLUMNS[name], found)
    counts.update(load_scenario(con, data))
    counts.update(telemetry_jobs.ingest(con, job_sources, job_root))
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--kpis", type=Path, required=True)
    parser.add_argument("--orders", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--failures", type=Path, help="report of scenario_failures")
    parser.add_argument("--connectors", type=Path, help="run log of connectors")
    parser.add_argument("--aiops", type=Path, help="output directory of make aiops")
    parser.add_argument("--jobs-root", type=Path, default=ROOT)
    parser.add_argument("job_sources", type=Path, nargs="*")
    args = parser.parse_args(argv)
    import duckdb

    args.db.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(args.db))
    try:
        counts = load(
            con,
            args.catalog,
            args.kpis,
            sc.generate(args.seed, args.orders),
            args.job_sources,
            args.jobs_root,
            failures=args.failures,
            connectors=args.connectors,
            aiops=args.aiops,
        )
    finally:
        con.close()
    print(json.dumps(counts, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
