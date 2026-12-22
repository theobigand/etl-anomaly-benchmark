"""Contract tests of the file, API and event connectors (#352): loaded, held back or refused."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")

import connector_postgres as cp  # noqa: E402
import connectors as cn  # noqa: E402
import obs_failures  # noqa: E402
import scenario as sc  # noqa: E402
import scenario_pipeline as sp  # noqa: E402

DATA = sc.generate(3, 200)


@pytest.fixture
def con(tmp_path):
    connection = cn.open_sink(tmp_path / "sink.duckdb")
    yield connection
    connection.close()


def count(con, table):
    return con.execute(f"select count(*) from {table}").fetchone()[0]


def test_the_three_connectors_together_build_the_oracle_marts_and_rerun_changes_nothing(tmp_path):
    first = cn.run(tmp_path, 3, 200)
    assert first["matches_oracle"] == {"files_api_events": True}
    api, files, events = first["records"]
    assert (api["connector"], api["loaded"], api["retries"]) == ("api", 70, 2)
    assert (files["delivered"], files["loaded"]) == (len(DATA["shipments"]),) * 2
    assert events["loaded"] == len(DATA["events"]) and events["quarantined"] == 0
    again = cn.run(tmp_path, 3, 200)
    assert again["matches_oracle"] == {"files_api_events": True}
    assert again["records"][1]["duplicates"] == 2 and again["records"][1]["delivered"] == 0
    assert again["records"][2]["delivered"] == 0
    lines = (tmp_path / "connector_runs.jsonl").read_text().splitlines()
    assert [json.loads(line)["connector"] for line in lines] == ["api", "file", "events"] * 2
    assert {json.loads(line)["batch"] for line in lines} == {"3-200"}


def test_a_partial_file_waits_and_loads_once_it_is_complete(tmp_path, con):
    text = sc.shipments_csv(DATA["shipments"])
    cn.deliver(tmp_path, "s.csv", text)
    (tmp_path / "s.csv").write_text(text[: len(text) // 2])
    record = cn.ingest_files(tmp_path, con)
    assert (record["deferred"], record["loaded"], count(con, "shipments")) == (1, 0, 0)
    (tmp_path / "s.csv.sha256").unlink()
    assert cn.ingest_files(tmp_path, con)["deferred"] == 1
    cn.deliver(tmp_path, "s.csv", text)
    record = cn.ingest_files(tmp_path, con)
    assert (record["loaded"], count(con, "shipments")) == (len(DATA["shipments"]),) * 2


@pytest.mark.parametrize(
    "text",
    [
        "order_id,transporter,shipped_at\n1,postal,2026-01-01T00:00:00\n",
        "order_id,carrier,shipped_at\n1,postal\n",
        "",
    ],
)
def test_a_file_with_another_shape_is_refused_whole(tmp_path, con, text):
    cn.deliver(tmp_path, "s.csv", text)
    record = cn.ingest_files(tmp_path, con)
    assert (record["refused"], record["reasons"], count(con, "shipments")) == (1, {"schema": 1}, 0)


def test_bad_rows_are_quarantined_with_each_broken_rule_and_good_rows_load(tmp_path, con):
    good = f"1,{sc.CARRIERS[0]},2026-01-01T00:00:00"
    lines = [
        good,
        f",{sc.CARRIERS[0]},2026-01-01T00:00:00",
        f"x,{sc.CARRIERS[0]},2026-01-01T00:00:00",
        "2,pigeon,yesterday",
        f"3,{sc.CARRIERS[0]},2026-01-01T00:00:00",
        f"3,{sc.CARRIERS[1]},2026-01-01T00:00:00",
    ]
    cn.deliver(tmp_path, "s.csv", "order_id,carrier,shipped_at\n" + "\n".join(lines) + "\n")
    record = cn.ingest_files(tmp_path, con)
    assert (record["loaded"], record["quarantined"]) == (1, 5)
    assert record["reasons"] == {
        "order_id_missing": 1,
        "order_id_not_a_number": 1,
        "order_id_repeated": 2,
        "unknown_carrier": 1,
        "shipped_at_not_a_time": 1,
    }


def test_the_api_pages_waits_retries_and_resumes_from_its_cursor(con):
    rows = [[i, "basic"] for i in range(1, 8)]
    cursors, naps = {}, []
    faults = (429, 503, 0, 500)
    with cn.mock_api({"customers": rows, "products": []}, "t", page_size=3, faults=faults) as url:
        record = cn.ingest_api(url, "t", con, cursors, naps.append)
    assert (record["loaded"], record["retries"], naps) == (7, 3, [0.02])
    assert cursors == {"customers": 7, "products": 0}
    changed = [*rows, [8, "plus"]]
    with cn.mock_api({"customers": changed, "products": []}, "t") as url:
        assert cn.ingest_api(url, "t", con, cursors)["loaded"] == 1
    assert count(con, "customers") == 8


def test_a_refused_credential_is_not_retried_and_loads_nothing(con):
    with (
        cn.mock_api({"customers": [[1, "basic"]]}, "right", faults=(0, 0)) as url,
        pytest.raises(cn.AuthenticationFailure, match="401"),
    ):
        cn.ingest_api(url, "wrong", con, {})
    assert count(con, "customers") == 0


def test_an_api_that_stays_down_fails_and_keeps_the_committed_pages(con):
    rows = [[i, "basic"] for i in range(1, 5)]
    cursors = {}
    with (
        cn.mock_api({"customers": rows}, "t", page_size=2, faults=(0,) + (503,) * 5) as url,
        pytest.raises(obs_failures.InfrastructureFailure),
    ):
        cn.ingest_api(url, "t", con, cursors)
    assert cursors == {"customers": 2} and count(con, "customers") == 2


def load_reference(con):
    for name in cn.MUTABLE:
        cn.upsert(con, name, DATA[name])


def stream(tmp_path, events):
    path = tmp_path / "log.jsonl"
    path.write_text("".join(line + "\n" for line in sc.event_lines(events)))
    return cn.log_source(path)


def test_a_consumer_that_dies_before_commit_resumes_without_loss_or_repeat(tmp_path, con):
    load_reference(con)
    cn.upsert(con, "shipments", DATA["shipments"])
    calls = []

    def die():
        calls.append(1)
        if len(calls) == 2:
            raise OSError("killed")

    poll = stream(tmp_path, DATA["events"])
    with pytest.raises(OSError):
        cn.consume(poll, con, "s", batch_size=50, fail=die)
    assert cn.position(con, "s") == 50 and count(con, "applied_event") == 50
    record = cn.consume(poll, con, "s", batch_size=50)
    assert record["loaded"] == len(DATA["events"]) - 50 and record["duplicates"] == 0
    assert sp.marts(con) == sc.expected(DATA)


def test_duplicates_late_events_and_contract_breaks_are_counted(tmp_path, con):
    load_reference(con)
    cn.upsert(con, "shipments", DATA["shipments"])
    broken = dict(DATA["events"][0], event_id="order_placed:999", order_id=999, customer_id=-1)
    old = DATA["events"][0]
    held = [e for e in DATA["events"] if e["order_id"] == 1]
    events = [*(e for e in DATA["events"] if e["order_id"] != 1), broken, *held, old]
    record = cn.consume(stream(tmp_path, events), con, "s")
    assert record["duplicates"] == 1 and record["quarantined"] == 1
    assert record["reasons"] == {"unknown_customer": 1}
    assert record["late"] == len(held)  # a repeat or a refused event is not a late one
    assert sp.marts(con) == sc.expected(DATA)


def test_decoded_changes_are_read_back_as_typed_values():
    line = (
        "table public.orders: INSERT: order_id[bigint]:7 customer_id[bigint]:null "
        "ordered_at[text]:'it''s 10:00'"
    )
    assert cp.parse(line) == (
        "orders",
        "INSERT",
        {"order_id": 7, "customer_id": None, "ordered_at": "it's 10:00"},
    )
    assert cp.parse("BEGIN") is None and cp.parse("COMMIT") is None


def test_a_captured_update_replaces_and_a_delete_removes(con):
    cp.apply_change(con, "order_status", "INSERT", {"order_id": 1, "status": "paid"})
    cp.apply_change(con, "orders", "INSERT", {"order_id": 1, "customer_id": 1, "ordered_at": "a"})
    cp.apply_change(con, "orders", "UPDATE", {"order_id": 1, "customer_id": 2, "ordered_at": "b"})
    assert con.execute("select * from orders").fetchall() == [(1, 2, "b")]
    cp.apply_change(con, "orders", "DELETE", {"order_id": 1})
    cp.apply_change(con, "unknown_table", "INSERT", {"a": 1})
    assert count(con, "orders") == 0
