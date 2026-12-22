"""Contract tests of the file, API and event connectors (#352): loaded, held back or refused."""

import json
import logging
import sys
import urllib.error
import urllib.request
from datetime import datetime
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


class Events(logging.Handler):
    def __init__(self):
        super().__init__()
        self.found = []

    def emit(self, record):
        fields = ("event", "stage", "rows", "failure_class", "attempt", "max_attempts")
        found = {k: getattr(record, k) for k in (*fields, "final_status") if hasattr(record, k)}
        self.found.append(found)


@pytest.fixture
def events():
    handler = Events()
    level = cn.LOG.level
    cn.LOG.addHandler(handler)
    cn.LOG.setLevel(logging.DEBUG)
    yield handler.found
    cn.LOG.removeHandler(handler)
    cn.LOG.setLevel(level)


def done(stage, rows):
    return {"event": "stage.completed", "stage": stage, "rows": rows}


def test_file_counts_add_up_over_deliveries_and_each_outcome_is_logged(tmp_path, con, events):
    inbox = tmp_path / "a" / "b"
    row = f"{sc.CARRIERS[0]},2026-01-01T00:00:00"
    for name, text in {
        "1.csv": "bad\n",
        "2.csv": "worse\n",
        "3.csv": f"order_id,carrier,shipped_at\n1,{row}\n,{row}\n",
        "4.csv": f"order_id,carrier,shipped_at\n2,{row}\n2,{row}\n",
        "5.csv": "order_id,carrier,shipped_at\n",
    }.items():
        cn.deliver(inbox, name, text)
    cn.deliver(inbox, "0.csv", "a")
    cn.deliver(inbox, "0b.csv", "b")
    (inbox / "0.csv").write_text("cut")
    (inbox / "0b.csv").write_text("cut")
    record = cn.ingest_files(inbox, con)
    assert record == {
        "connector": "file",
        "retries": 0,
        "delivered": 4,
        "loaded": 1,
        "quarantined": 3,
        "duplicates": 0,
        "deferred": 2,
        "refused": 2,
        "late": 0,
        "reasons": {"schema": 2, "order_id_missing": 1, "order_id_repeated": 2},
    }
    waiting = {"event": "stage.retrying", "stage": "file", "failure_class": "infrastructure"}
    refused = {
        "event": "stage.failed",
        "stage": "file",
        "failure_class": "data_quality",
        "attempt": 1,
        "max_attempts": 1,
        "final_status": "failed",
    }
    assert [{k: v for k, v in e.items() if k in refused or k == "rows"} for e in events] == [
        waiting,
        waiting,
        refused,
        refused,
        done("file", 1),
    ]
    assert con.execute("select * from shipments").fetchall() == [
        (1, sc.CARRIERS[0], "2026-01-01T00:00:00")
    ]
    again = cn.ingest_files(inbox, con)
    assert (again["duplicates"], again["loaded"], again["refused"]) == (3, 0, 2)


def test_refusals_name_what_is_wrong(tmp_path):
    with pytest.raises(cn.SchemaRefused, match=r"^partner file schema changed: \['a'\]$"):
        cn._read_delivery(b"a\n")
    wrong = "^partner file has a row with the wrong number of fields$"
    with pytest.raises(cn.SchemaRefused, match=wrong):
        cn._read_delivery(b"order_id,carrier,shipped_at\n1\n")


def test_a_check_that_reports_no_row_is_a_failure_not_a_pass(monkeypatch):
    monkeypatch.setattr(
        cn,
        "FILE_CONTRACT",
        (("odd", "ExpectColumnToExist", {"column": "nothing"}),),
    )
    with pytest.raises(obs_failures.ProcessingFailure, match="^the odd check could not run$"):
        cn.check_rows([["1", "x", "y"]])


def test_api_requests_wait_as_told_and_name_the_status(con, events, monkeypatch):
    rows = [[i, "basic"] for i in range(1, 5)]
    seen = []
    real = urllib.request.urlopen

    def spy(request, timeout=None):
        seen.append((request.get_header("Authorization"), timeout))
        return real(request, timeout=timeout)

    monkeypatch.setattr(urllib.request, "urlopen", spy)
    with cn.mock_api({"customers": rows, "products": []}, "t", page_size=2) as url:
        record = cn.ingest_api(url, "t", con, {})
    assert (record["delivered"], record["loaded"], record["retries"]) == (4, 4, 0)
    assert seen == [("Bearer t", 10)] * 3
    assert events == [done("api", 4)]
    events.clear()
    failures = obs_failures.InfrastructureFailure, obs_failures.ProcessingFailure
    for rows_served, faults, kind, message in (
        ({"customers": rows}, (503,) * 5, failures[0], "HTTP 503"),
        ({}, (), failures[1], "HTTP 404"),
        ({}, (403,), cn.AuthenticationFailure, "HTTP 403 from the reference service"),
    ):
        with cn.mock_api(rows_served, "t", faults=faults) as url, pytest.raises(kind) as caught:
            cn.ingest_api(url, "t", con, {})
        assert str(caught.value).split("\n")[0].startswith(message), caught.value
    assert {e["stage"] for e in events} == {"api.customers"}


@pytest.mark.parametrize(("headers", "naps"), [({"Retry-After": "7"}, [7.0]), ({}, [1.0])])
def test_a_429_waits_for_the_time_it_names_or_one_second(monkeypatch, headers, naps):
    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 429, "slow", headers, None)

    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    slept = []
    with pytest.raises(obs_failures.InfrastructureFailure, match="^HTTP 429"):
        cn._page("http://x", "t", slept.append)
    assert slept == naps


def test_event_counts_add_up_lateness_is_strict_and_completion_is_logged(tmp_path, con, events):
    load_reference(con)

    def placed(order, time, customer=1):
        line = {"line_no": 1, "sku": "sku-001", "qty": 1, "unit_price_cents": 5}
        return sc._event("order_placed", order, datetime.fromisoformat(time), {"lines": [line]}) | {
            "customer_id": customer
        }

    newest = placed(1, "2026-03-01T12:00:00")
    stream_events = [
        newest,
        placed(2, "2026-03-01T11:00:00"),  # exactly one hour behind: not late
        placed(3, "2026-03-01T10:59:59"),
        newest,
        newest,
        placed(4, "2026-03-01T12:00:00", customer=-1),
        placed(5, "2026-03-01T12:00:00", customer=-2),
    ]
    record = cn.consume(stream(tmp_path, stream_events), con, "s")
    assert record == {
        "connector": "events",
        "retries": 0,
        "delivered": 7,
        "loaded": 3,
        "quarantined": 2,
        "duplicates": 2,
        "deferred": 0,
        "refused": 0,
        "late": 1,
        "reasons": {"unknown_customer": 2},
    }
    assert events == [done("events", 3)]


def test_the_consumer_reads_five_hundred_at_a_time_unless_told(con):
    asked = []
    cn.consume(lambda position, limit: asked.append(limit) or [], con, "s")
    assert asked == [500]


def test_a_reference_row_changes_and_an_order_row_does_not(con):
    cn.upsert(con, "customers", [[1, "basic"]])
    cn.upsert(con, "customers", [[1, "plus"]])
    cn.upsert(con, "order_status", [])
    cn.upsert(con, "orders", [[1, 1, "a"]])
    cn.upsert(con, "orders", [[1, 2, "b"]])
    assert con.execute("select * from customers").fetchall() == [(1, "plus")]
    assert con.execute("select * from orders").fetchall() == [(1, 1, "a")]


def test_the_run_writes_its_files_and_adds_the_captured_record(tmp_path, monkeypatch):
    calls = []

    def fake(dsn, out, data):
        calls.append((dsn, out, data))
        return {**cn.run_record("postgres_capture"), "matches_oracle": True}

    monkeypatch.setattr(cp, "run", fake)
    out = tmp_path / "deep" / "out"
    found = cn.run(out, 3, 200, dsn="dsn")
    assert calls == [("dsn", out, DATA)]
    assert found["matches_oracle"] == {"files_api_events": True, "postgres_capture": True}
    assert "matches_oracle" not in found["records"][-1]
    assert sorted(p.name for p in out.iterdir()) == [
        "connector_runs.jsonl",
        "events.jsonl",
        "inbox",
        "ingest.duckdb",
    ]
    half = len(DATA["shipments"]) // 2
    assert (out / "inbox" / "shipments_1.csv").read_text() == sc.shipments_csv(
        DATA["shipments"][:half]
    )
    assert (out / "inbox" / "shipments_2.csv").read_text() == sc.shipments_csv(
        DATA["shipments"][half:]
    )
    first = (out / "connector_runs.jsonl").read_text().splitlines()[0]
    record = found["records"][0]
    assert first == json.dumps({**record, "batch": "3-200"}, sort_keys=True)


def test_the_command_passes_its_options_and_fails_on_any_mismatch(tmp_path, monkeypatch, capsys):
    calls = []
    results = [{"a": True, "b": True}, {"a": True, "b": False}]

    def fake(out, seed, orders, dsn):
        calls.append((out, seed, orders, dsn))
        return {"z": 1, "matches_oracle": results.pop(0)}

    monkeypatch.setattr(cn, "run", fake)
    assert cn.main(["--out", str(tmp_path)]) == 0
    text = capsys.readouterr().out
    assert (
        text
        == json.dumps({"matches_oracle": {"a": True, "b": True}, "z": 1}, indent=1, sort_keys=True)
        + "\n"
    )
    given = ["--out", "o", "--seed", "4", "--orders", "9", "--dsn", "d"]
    assert cn.main(given) == 1
    assert calls == [(tmp_path, 1, 1000, None), (Path("o"), 4, 9, "d")]
    with pytest.raises(SystemExit):
        cn.main([])
    assert "required: --out" in capsys.readouterr().err
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit):
        cn.main(["--help"])
    text = capsys.readouterr().out
    assert "Connectors of the reference scenario: partner file" in text
    assert "PostgreSQL with wal_level=logical\n" in text and "XX" not in text
