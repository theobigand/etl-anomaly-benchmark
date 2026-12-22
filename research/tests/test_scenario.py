"""The reference scenario is deterministic and every arrangement gives the same result (#467)."""

import json
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scenario as sc  # noqa: E402

CUSTOMERS = [(1, "basic"), (2, "plus")]
PRODUCTS = [("a", 100), ("b", 250)]


def _placed(order_id, customer, at, *lines):
    rows = [
        {"line_no": n, "sku": sku, "qty": qty, "unit_price_cents": price}
        for n, (sku, qty, price) in enumerate(lines, 1)
    ]
    return sc._event("order_placed", order_id, at, {"customer_id": customer, "lines": rows})


def _status(kind, order_id, at):
    return sc._event(kind, order_id, at, {})


def small():
    """Five orders with a hand-computed result."""
    day = sc.START
    later = day.replace(hour=1)
    return {
        "customers": CUSTOMERS,
        "products": PRODUCTS,
        "events": [
            _status("order_paid", 1, later),
            _placed(1, 1, day, ("a", 2, 100), ("b", 1, 250)),
            _placed(2, 2, day, ("b", 4, 250)),
            _status("order_paid", 2, later),
            _placed(3, 1, day, ("a", 1, 100)),
            _status("order_paid", 3, later),
            _status("order_cancelled", 3, later),
            _placed(4, 1, day, ("a", 1, 100)),
            _placed(5, 1, day, ("b", 3, 250)),
            _status("order_paid", 5, later),
        ],
        "shipments": [(2, "north", "2026-01-02T00:00:00")],
    }


RESULT = {
    "daily_revenue": [["2026-01-01", "basic", 2, 1200], ["2026-01-01", "plus", 1, 1000]],
    "unshipped_paid_orders": [[1], [5]],
}


def test_the_expected_result_of_a_hand_computed_case():
    assert sc.expected(small()) == RESULT


def test_repeated_and_reordered_events_change_nothing():
    data = small()
    data["events"] = data["events"][::-1] + data["events"]
    assert sc.expected(data) == RESULT


def test_the_same_seed_gives_the_same_content_and_another_seed_does_not():
    assert sc.digest(sc.generate(7, 200)) == sc.digest(sc.generate(7, 200))
    assert sc.digest(sc.generate(7, 200)) != sc.digest(sc.generate(8, 200))
    # pinned: a change of the generator is a change of the workload and must be seen
    assert sc.digest(sc.generate(1, 100)) == (
        "52d923f7aab8aeb81d9b5823e307156a090c61918f529989f28664db34f74e29"
    )


def test_generated_data_is_consistent():
    data = sc.generate(3, 500)
    events = data["events"]
    assert sc.violations(data) == []
    assert len(data["customers"]) == 50 and len(data["products"]) == 50
    assert [e["event_time"] for e in events] == sorted(e["event_time"] for e in events)
    assert len({e["event_id"] for e in events}) == len(events)
    paid = {e["order_id"] for e in events if e["type"] == "order_paid"}
    assert {row[0] for row in data["shipments"]} < paid
    assert len(sc.expected(data)["unshipped_paid_orders"]) > 0
    assert len(sc.generate(3, 1)["customers"]) == 2


def test_no_order_is_refused():
    with pytest.raises(ValueError, match="^orders must be at least 1$"):
        sc.generate(1, 0)


def test_the_contract_names_every_reason_and_quarantined_orders_leave_the_result():
    data = small()
    data["events"] += [
        _placed(6, 9, sc.START, ("z", 0, 100)),
        _placed(7, 1, sc.START, ("a", 1, -1)),
        _status("order_paid", 6, sc.START),
        _status("order_paid", 7, sc.START),
    ]
    assert sc.violations(data) == [
        {
            "event_id": "order_placed:6",
            "reasons": ["unknown_customer", "unknown_product", "invalid_amount"],
        },
        {"event_id": "order_placed:7", "reasons": ["invalid_amount"]},
    ]
    assert sc.expected(data) == RESULT


def test_an_unknown_event_type_is_refused():
    with pytest.raises(ValueError, match="^unknown event type: 'order_lost'$"):
        sc.rows_of([_status("order_lost", 1, sc.START)])


def test_the_partner_file_round_trips_and_a_changed_schema_is_refused():
    rows = small()["shipments"]
    text = sc.shipments_csv(rows)
    assert text == "order_id,carrier,shipped_at\n2,north,2026-01-02T00:00:00\n"
    assert sc.read_shipments(text) == rows
    with pytest.raises(ValueError, match="^partner file schema changed: \\['order_id'\\]$"):
        sc.read_shipments("order_id\n1\n")
    with pytest.raises(ValueError, match="^partner file schema changed: \\[\\]$"):
        sc.read_shipments("")
    with pytest.raises(ValueError, match="^partner file row has 2 fields"):
        sc.read_shipments("order_id,carrier,shipped_at\n1,north\n")


def test_the_event_stream_is_one_json_object_per_line():
    events = small()["events"]
    assert [json.loads(line) for line in sc.event_lines(events)] == events


@pytest.mark.parametrize(
    "measured, reason",
    [
        ((20.0, 600.0, 6.0), None),
        ((19.9, 1.0, 1.0), "free disk below the guard"),
        ((99.0, 600.1, 1.0), "run time over the budget"),
        ((99.0, 1.0, 6.1), "memory headroom exhausted"),
    ],
)
def test_stop_criteria(measured, reason):
    values = dict(zip(("free_disk_gb", "seconds", "peak_rss_gb"), measured, strict=True))
    assert sc.stop_reason(values) == reason


@pytest.fixture
def pipeline():
    pytest.importorskip("duckdb")
    pytest.importorskip("pyarrow")
    import scenario_pipeline

    return scenario_pipeline


@pytest.mark.parametrize("commit_every", [None, 3, 1])
def test_every_arrangement_gives_the_hand_computed_result(pipeline, tmp_path, commit_every):
    con = pipeline.open_sink(tmp_path / "s.duckdb")
    assert pipeline.process(small(), con, commit_every) == RESULT
    con.close()


def test_a_crash_before_commit_keeps_whole_batches_and_a_replay_completes(pipeline, tmp_path):
    path, calls = tmp_path / "s.duckdb", []

    def crash_on_third():
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("killed")

    con = pipeline.open_sink(path)
    with pytest.raises(RuntimeError, match="killed"):
        pipeline.process(small(), con, 2, fail=crash_on_third)
    con.close()
    con = pipeline.open_sink(path)
    committed = sc.rows_of(small()["events"][:4])
    assert con.execute("select count(*) from orders").fetchone()[0] == len(committed["orders"])
    assert pipeline.process(small(), con, 2) == RESULT
    assert pipeline.process(small(), con, 2) == RESULT
    con.close()


def test_the_reference_service_serves_two_paths_only(pipeline):
    with pipeline.reference_api(small()) as url:
        assert pipeline.fetch(url + "/customers") == CUSTOMERS
        assert pipeline.fetch(url + "/products") == PRODUCTS
        with pytest.raises(urllib.error.HTTPError, match="404"):
            pipeline.fetch(url + "/orders")


def test_a_run_records_every_arrangement_against_the_oracle(pipeline, tmp_path):
    record = pipeline.run(tmp_path / "out", 1, 60)
    assert record == json.loads((tmp_path / "out/run.json").read_text())
    data = sc.generate(1, 60)
    assert record["evidence_class"] == "synthetic operational scenario"
    assert (record["seed"], record["orders"], record["events"]) == (1, 60, len(data["events"]))
    assert record["data_sha256"] == sc.digest(data)
    assert record["expected_sha256"] == sc.digest(sc.expected(data))
    assert record["unshipped_paid_orders"] == len(sc.expected(data)["unshipped_paid_orders"])
    assert sorted(record["arrangements"]) == ["batch", "event", "micro_batch"]
    assert record["equivalent"] is True
    for entry in record["arrangements"].values():
        assert entry["matches_oracle"] is True
        assert entry["result_sha256"] == record["expected_sha256"]
        assert 0 <= entry["seconds"] < 120
    assert pipeline.run(tmp_path / "out", 1, 60)["equivalent"] is True


def test_a_wrong_result_is_recorded_and_fails_the_command(pipeline, tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "marts", lambda con: {})
    record = pipeline.run(tmp_path / "out", 1, 30, ["batch"])
    assert record["equivalent"] is False
    assert record["arrangements"]["batch"]["matches_oracle"] is False
    argv = ["--out", str(tmp_path / "out2"), "--orders", "30"]
    monkeypatch.delenv("PG_DSN", raising=False)
    assert pipeline.main(argv) == 1
    monkeypatch.setattr(sc, "TIERS", (30,))
    assert pipeline.main(["--out", str(tmp_path / "out3")]) == 1


def test_archived_evidence_is_never_an_output_directory(pipeline):
    import elt_duckdb

    with pytest.raises(elt_duckdb.ArchivedPathError):
        pipeline.run(elt_duckdb.ROOT / "experiments/results/x", 1, 10)


def test_tiers_climb_until_a_criterion_and_events_run_on_the_first_only(
    pipeline, tmp_path, monkeypatch
):
    monkeypatch.setattr(sc, "TIERS", (20, 40))
    monkeypatch.delenv("PG_DSN", raising=False)
    summary = pipeline.climb(tmp_path, 1)
    assert summary == json.loads((tmp_path / "tiers.json").read_text())
    assert [t["orders"] for t in summary["tiers"]] == [20, 40]
    assert sorted(summary["tiers"][0]["arrangements"]) == ["batch", "event", "micro_batch"]
    assert sorted(summary["tiers"][1]["arrangements"]) == ["batch", "micro_batch"]
    assert summary["stop_reason"] == "largest defined tier reached"
    assert summary["limits"] == sc.LIMITS
    measured = summary["tiers"][0]["measured"]
    assert 0.001 < measured["peak_rss_gb"] < 50 and measured["free_disk_gb"] > 0
    assert pipeline.main(["--out", str(tmp_path / "cli")]) == 0
    stopped = pipeline.climb(tmp_path, 1, {**sc.LIMITS, "seconds": 0.0})
    assert [t["orders"] for t in stopped["tiers"]] == [20]
    assert stopped["stop_reason"] == "run time over the budget"

    measured = stopped["tiers"][0]["measured"]["seconds"]
    projected = pipeline.climb(tmp_path, 1, {**sc.LIMITS, "seconds": measured * 1.2})
    assert [t["orders"] for t in projected["tiers"]] == [20]

    def full(*args):
        raise MemoryError

    monkeypatch.setattr(pipeline, "run", full)
    failed = pipeline.climb(tmp_path, 1)
    assert (failed["tiers"], failed["stop_reason"]) == ([], "engine or system failure: MemoryError")
