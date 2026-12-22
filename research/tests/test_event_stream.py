"""The event arrangement (#348) against an in-memory broker; the live test is separate."""

import json
import sys
from collections import namedtuple
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")

import connectors as cn  # noqa: E402
import event_stream as es  # noqa: E402
import scenario as sc  # noqa: E402

Partition = namedtuple("Partition", "topic partition")
Record = namedtuple("Record", "offset value")


class Broker:
    def __init__(self):
        self.logs, self.committed = {}, {}

    def send(self, topic, value, key):
        self.logs.setdefault((topic, int(key) % es.PARTITIONS), []).append(value)

    def flush(self):
        pass

    def close(self):
        pass


class Consumer:
    def __init__(self, broker, topic, group):
        self.broker, self.group = broker, group
        self.partitions = [Partition(topic, p) for p in range(es.PARTITIONS)]
        self.next = {p: broker.committed.get((group, p), 0) for p in self.partitions}

    def assignment(self):
        return set(self.partitions)

    def poll(self, timeout_ms=0):
        out = {}
        for p in self.partitions:
            log = self.broker.logs.get(tuple(p), [])
            found = log[self.next[p] : self.next[p] + es.BATCH]
            if found:
                out[p] = [Record(self.next[p] + i, v) for i, v in enumerate(found)]
                self.next[p] += len(found)
        return out

    def commit(self):
        for p, offset in self.next.items():
            self.broker.committed[self.group, p] = offset

    def committed(self, partition):
        return self.broker.committed.get((self.group, partition))

    def end_offsets(self, partitions):
        return {p: len(self.broker.logs.get(tuple(p), [])) for p in partitions}

    def seek_to_beginning(self):
        self.next = dict.fromkeys(self.partitions, 0)

    def close(self, autocommit=True):
        pass


@pytest.fixture
def broker(monkeypatch):
    found = Broker()
    killed = []
    monkeypatch.setattr(es, "producer", lambda bootstrap: found)
    monkeypatch.setattr(es, "consumer", lambda b, topic, group: Consumer(found, topic, group))
    monkeypatch.setattr(es, "create_topic", lambda b, topic: None)
    monkeypatch.setattr(es, "killed_member", lambda b, topic, group: killed.append(group))
    found.killed = killed
    return found


def test_the_arrivals_hold_back_whole_orders_and_repeat_some_events():
    events = sc.generate(1, 500)["events"]
    stream = es.arrivals(events)
    ids = [e["event_id"] for e in stream]
    assert set(ids) == {e["event_id"] for e in events} and len(ids) > len(events)
    held = {e["order_id"] for e in events if e["order_id"] % 97 == 0}
    tail = [e for e in stream if e["order_id"] in held]
    assert stream[-len(tail) :] == tail


def test_p95_is_the_value_ninety_five_percent_do_not_exceed():
    assert es.p95(range(1, 101)) == 95
    assert es.p95([3.0]) == 3.0
    assert es.p95([2, 1]) == 2


def test_every_scenario_gives_the_oracle_and_is_recorded(broker, tmp_path, monkeypatch):
    monkeypatch.setattr(es, "RATE", 100_000)
    restarted = []
    report = es.run("b", tmp_path, 1, 600, restart=lambda: restarted.append(1))
    assert es.passed(report), report
    assert restarted == [1] and len(broker.killed) == 1
    assert report["backlog_after_crash"] > 0 and report["redelivered_or_repeated"] > 0
    events = sc.generate(1, 600)["events"]
    held = sum(e["order_id"] % 97 == 0 for e in events)
    assert 0 < report["late"] <= held  # only the held back orders, not the interleaving
    record = report["record"]
    assert record["delivered"] == record["loaded"] + record["duplicates"] + record["quarantined"]
    line = json.loads((tmp_path / "connector_runs.jsonl").read_text())
    assert (line["connector"], line["batch"]) == ("kafka", "1-600")


def test_a_missing_event_is_a_timeout_not_a_pass(broker, tmp_path):
    con = es.sink(tmp_path / "s.duckdb", sc.generate(1, 20))
    reader = Consumer(broker, "t", "g")
    with pytest.raises(TimeoutError, match="0 of 1"):
        es.drain(reader, con, cn.run_record("kafka"), {}, 1, timeout_s=0.05)
    with pytest.raises(TimeoutError, match="read 0 of 1"):
        es.monitor(reader, 1, timeout_s=0.05)


def test_a_report_without_checks_or_too_slow_does_not_pass():
    assert not es.passed({"latency_p95_s": 1})
    assert not es.passed({"a_matches": True, "latency_p95_s": 3})
    assert not es.passed({"a_matches": False, "latency_p95_s": 1})
