"""dbt build of the warehouse (#341, #333): every model family passes clean and catches its defect.

Needs DBT_BIN and duckdb.
"""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dataset_inventory  # noqa: E402
import elt_warehouse as w  # noqa: E402
import kpi_catalog  # noqa: E402
import scenario as sc  # noqa: E402

PROJECT = w.ROOT / "platform" / "dbt_warehouse"


def build(db: Path, out: Path) -> tuple[int, dict[str, str]]:
    """``dbt build`` on ``db``; the status of every node by its short name."""
    run = subprocess.run(
        [os.environ["DBT_BIN"], "build", "--profiles-dir", ".", "--target-path", str(out)]
        + ["--log-path", str(out / "logs")],
        cwd=PROJECT,
        env={**os.environ, "DBT_DUCKDB_PATH": str(db)},
        capture_output=True,
        timeout=600,
    )
    results = json.loads((out / "run_results.json").read_text())["results"]
    return run.returncode, {r["unique_id"].split(".")[2]: r["status"] for r in results}


@pytest.fixture(scope="module")
def inputs(tmp_path_factory):
    out = tmp_path_factory.mktemp("warehouse")
    catalog = out / "catalog.jsonl"
    catalog.write_text("".join(json.dumps(r) + "\n" for r in dataset_inventory.rows()))
    kpis = out / "kpis.json"
    kpis.write_text(json.dumps(kpi_catalog.compute()))
    jobs = out / "nightly.jsonl"
    jobs.write_text(
        "".join(
            json.dumps(record) + "\n"
            for record in (
                {"id": "a", "status": "failed", "attempt": 1, "returncode": 1},
                {"id": "a", "status": "ok", "attempt": 2, "returncode": 0},
                {"id": "b", "status": "deferred"},
            )
        )
    )
    delivery = {"connector": "events", "delivered": 3, "loaded": 2, "duplicates": 1}
    record = dict.fromkeys(w.CONNECTOR_COUNTS, 0) | {"batch": "1-200", **delivery}
    (out / "connector_runs.jsonl").write_text(json.dumps(record) + "\n")
    return out, catalog, kpis, jobs


def loaded(inputs, name: str, data) -> Path:
    out, catalog, kpis, jobs = inputs
    db = out / f"{name}.duckdb"
    con = duckdb.connect(str(db))
    w.load(con, catalog, kpis, data, [jobs], out, connectors=out / "connector_runs.jsonl")
    con.close()
    return db


def test_a_clean_load_passes_and_the_marts_hold_the_expected_values(inputs):
    data = sc.generate(1, 200)
    db = loaded(inputs, "clean", data)
    code, nodes = build(db, inputs[0] / "clean_target")
    assert code == 0 and set(nodes.values()) <= {"success", "pass"}
    con = duckdb.connect(str(db), read_only=True)
    assert con.execute(
        "select batch, jobs, jobs_succeeded, jobs_retried, attempts, deferrals "
        "from mart_job_reliability"
    ).fetchall() == [("nightly", 2, 1, 1, 2, 1)]
    assert con.execute(
        "select failure_class, failed_attempts, jobs_recovered from mart_failure_episode order by 1"
    ).fetchall() == [("deferred", 1, 0), ("unclassified", 1, 1)]
    unshipped = con.execute("select order_id from mart_scn_unshipped order by 1").fetchall()
    assert [list(r) for r in unshipped] == sc.expected(data)["unshipped_paid_orders"]


@pytest.mark.parametrize(
    "statement,failing",
    [
        (
            "update raw_catalog set disposition = null where kind = 'pool_table'",
            "not_null_stg_catalog_disposition",
        ),
        ("insert into raw_catalog select * from raw_catalog limit 1", "assert_unique_grains"),
        ("insert into raw_study_arm select * from raw_study_arm limit 1", "assert_unique_grains"),
        (
            "update raw_kpi set numerator = 0 where name = 'coverage.groups_executable'",
            "assert_kpi_parity",
        ),
        (
            "update raw_scn_expected_revenue set orders = orders + 1",
            "assert_revenue_matches_oracle",
        ),
        (
            "update raw_study_arm set arm = 'P-NOPE|registered|0.0|pooled'",
            "assert_study_arm_protocol",
        ),
        (
            "update raw_group_stage set stage = 'invented' where stage = 'executed'",
            "accepted_values_mart_corpus_coverage_kpi",
        ),
        (
            "delete from raw_estimate_run "
            "where cluster = (select min(cluster) from raw_estimate_run)",
            "assert_estimate_lineage",
        ),
        ("update raw_connector_run set loaded = 0", "assert_connector_accounting"),
        ("update job_attempt set status = 'lost'", "accepted_values_stg_job_attempt_status"),
        ("alter table raw_scn_lines drop column qty", "assert_source_schema"),
        ("alter table raw_scn_orders alter customer_id type varchar", "assert_source_schema"),
    ],
)
def test_a_seeded_defect_is_caught_by_the_check_that_owns_it(inputs, tmp_path, statement, failing):
    db = loaded(inputs, tmp_path.name, sc.generate(1, 50))
    con = duckdb.connect(str(db))
    con.execute(statement)
    con.close()
    code, nodes = build(db, tmp_path / "target")
    assert code != 0
    assert any(
        name.startswith(failing) and status in ("fail", "error") for name, status in nodes.items()
    ), nodes


def test_an_added_column_changes_nothing(inputs, tmp_path):
    db = loaded(inputs, "added", sc.generate(1, 50))
    con = duckdb.connect(str(db))
    con.execute("alter table raw_scn_orders add column coupon varchar")
    con.close()
    assert build(db, tmp_path / "target")[0] == 0


def test_contract_violations_are_quarantined_with_their_reason(inputs, tmp_path):
    data = copy.deepcopy(sc.generate(1, 200))
    placed = [e for e in data["events"] if e["type"] == "order_placed"]
    placed[0]["customer_id"] = -1
    placed[1]["lines"][0]["sku"] = "sku-none"
    placed[2]["lines"][0]["qty"] = 0
    db = loaded(inputs, "dirty", data)
    code, nodes = build(db, tmp_path / "target")
    assert code == 0, nodes
    con = duckdb.connect(str(db), read_only=True)
    assert con.execute(
        "select event_id, reason from mart_scn_quarantine order by 2"
    ).fetchall() == [
        (placed[2]["event_id"], "invalid_amount"),
        (placed[0]["event_id"], "unknown_customer"),
        (placed[1]["event_id"], "unknown_product"),
    ]
