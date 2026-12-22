"""The scenario's PostgreSQL source against a real server (#467); needs PG_DSN."""

import os
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pg_relational as pg  # noqa: E402
import scenario as sc  # noqa: E402
import scenario_pipeline as sp  # noqa: E402
import scenario_source as source  # noqa: E402

psycopg = pytest.importorskip("psycopg")
DSN = os.environ.get("PG_DSN")
if not DSN:
    pytest.skip("PG_DSN is not set", allow_module_level=True)


def test_concurrent_writers_give_the_same_result_as_the_events(tmp_path):
    record = sp.from_postgres(DSN, tmp_path, sc.generate(1, 300), writers=4, token="live1")
    assert record["matches_oracle"]
    with pg.connect(DSN) as admin:
        left = admin.execute("select 1 from pg_database where datname='etl_scn_live1'").fetchall()
    assert left == []


def test_a_bad_line_rolls_back_the_whole_order_and_racing_writers_pay_once(tmp_path):
    data = sc.generate(1, 20)
    order = dict(next(e for e in data["events"] if e["type"] == "order_placed"))
    bad = {**order, "lines": [*order["lines"], {**order["lines"][0], "line_no": 9, "qty": 0}]}
    paid = {"type": "order_paid", "order_id": order["order_id"]}
    with source.source_database(DSN, data, "live2") as name:
        with pg.connect(DSN, name) as conn:
            with pytest.raises(psycopg.errors.CheckViolation):
                source.apply_event(conn, bad)
            assert source.snapshot(conn)["orders"] == []
            with pytest.raises(psycopg.errors.ForeignKeyViolation):
                source.apply_event(conn, paid)
            source.apply_event(conn, order)
        gate = threading.Barrier(2)

        def pay():
            with pg.connect(DSN, name) as other:
                gate.wait()
                source.apply_event(other, paid)

        threads = [threading.Thread(target=pay) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        with pg.connect(DSN, name) as conn:
            assert source.snapshot(conn)["order_status"] == [(order["order_id"], "paid")]
