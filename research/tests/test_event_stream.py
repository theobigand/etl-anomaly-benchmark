"""The event arrangement (#348) against an in-memory broker; the live test is separate."""

import io
import json
import sys
from collections import namedtuple
from pathlib import Path
from types import SimpleNamespace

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
    report = es.run("b", tmp_path / "deep" / "out", 1, 200, restart=lambda: restarted.append(1))
    # wall-clock latency depends on the load of the machine; the live test holds the 2 s requirement
    assert es.passed({**report, "latency_p95_s": 0}), report
    assert restarted == [1] and len(broker.killed) == 1
    assert report["backlog_after_crash"] > 0 and report["redelivered_or_repeated"] > 0
    events = sc.generate(1, 200)["events"]
    held = sum(e["order_id"] % 97 == 0 for e in events)
    assert 0 < report["late"] <= held  # only the held back orders, not the interleaving
    record = report["record"]
    assert record["delivered"] == record["loaded"] + record["duplicates"] + record["quarantined"]
    out = tmp_path / "deep" / "out"
    line = (out / "connector_runs.jsonl").read_text()
    assert line == json.dumps({**record, "batch": "1-200"}, sort_keys=True) + "\n"
    assert record == {
        "connector": "kafka",
        "retries": 0,
        "delivered": len(es.arrivals(events))
        + report["redelivered_or_repeated"]
        - (len(es.arrivals(events)) - len(events)),
        "loaded": len(events),
        "quarantined": 0,
        "duplicates": report["redelivered_or_repeated"],
        "deferred": 0,
        "refused": 0,
        "late": report["late"],
        "reasons": {},
    }
    assert set(report) == {
        "topic", "partitions", "produced", "monitor_matches", "backlog_after_crash",
        "crash_then_resume_matches", "redelivered_or_repeated", "late", "replay_matches",
        "takeover_matches", "takeover_seconds", "live_matches", "latency_p95_s", "rate_per_s",
        "record",
    }  # fmt: skip
    assert report["partitions"] == 3 and report["produced"] == len(es.arrivals(events))
    assert report["backlog_after_crash"] == report["produced"]
    assert report["rate_per_s"] == 100_000 and report["latency_p95_s"] >= 0
    assert report["topic"].startswith("orders-1-200-")
    assert broker.killed == [f"{report['topic']}-takeover"]
    assert sorted(p.name for p in out.iterdir()) == [
        "connector_runs.jsonl", "events.duckdb", "live.duckdb", "replay.duckdb", "takeover.duckdb",
    ]  # fmt: skip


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


def test_the_client_calls_carry_the_settings_the_requirements_need(monkeypatch):
    made = []

    def make(kind):
        def build(*args, **kwargs):
            made.append((kind, args, kwargs))
            admin = SimpleNamespace(
                create_topics=lambda topics: made.append(("create", topics)),
                close=lambda: made.append(("closed",)),
            )
            return admin

        return build

    kafka = SimpleNamespace(KafkaProducer=make("producer"), KafkaConsumer=make("consumer"))
    monkeypatch.setitem(sys.modules, "kafka", kafka)
    monkeypatch.setitem(sys.modules, "kafka.admin", SimpleNamespace(KafkaAdminClient=make("admin")))
    es.producer("b:1")
    es.consumer("b:1", "topic", "group")
    es.create_topic("b:1", "topic")
    assert made == [
        ("producer", (), {"bootstrap_servers": "b:1"}),
        (
            "consumer",
            ("topic",),
            {
                "bootstrap_servers": "b:1",
                "group_id": "group",
                "enable_auto_commit": False,
                "auto_offset_reset": "earliest",
                "max_poll_records": 200,
                "session_timeout_ms": 6000,
                "heartbeat_interval_ms": 2000,
            },
        ),
        ("admin", (), {"bootstrap_servers": "b:1"}),
        ("create", {"topic": {"num_partitions": 3, "replication_factor": 1}}),
        ("closed",),
    ]


def test_publishing_keys_by_order_stamps_and_paces(monkeypatch):
    sent, naps = [], []
    send = SimpleNamespace(
        send=lambda topic, value, key: sent.append((topic, json.loads(value), key)),
        flush=lambda: sent.append("flushed"),
    )
    monkeypatch.setattr(es.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(es.time, "time", lambda: 5.0)
    monkeypatch.setattr(es.time, "sleep", naps.append)
    es.publish(send, "t", [{"order_id": 7}, {"order_id": 8}, {"order_id": 9}], rate=4)
    assert naps == [0.0, 0.25, 0.5]
    assert sent[0] == ("t", {"order_id": 7, "produced_at": 5.0}, b"7")
    assert sent[-1] == "flushed" and len(sent) == 4
    naps.clear()
    es.publish(send, "t", [{"order_id": 1}])
    assert naps == []


def test_behind_counts_what_is_not_committed(broker):
    for key in range(5):
        broker.send("t", b"{}", str(key).encode())
    reader = Consumer(broker, "t", "g")
    assert es.behind(reader) == 5
    reader.poll()
    reader.commit()
    assert es.behind(reader) == 0


def test_a_member_is_started_waited_for_and_killed(monkeypatch):
    seen = []

    class Process:
        def __init__(self, command, stdout, text, line="holding\n"):
            seen.append((command[1:], stdout, text))
            self.stdout = io.StringIO(self.line)

        def kill(self):
            seen.append("kill")

        def wait(self):
            seen.append("wait")

    Process.line = "holding\n"
    monkeypatch.setattr(es.subprocess, "Popen", Process)
    es.killed_member("b", "t", "g")
    command = [es.__file__, "hold", "b", "t", "g"]
    assert seen == [(command, es.subprocess.PIPE, True), "kill", "wait"]
    seen.clear()
    Process.line = "no\n"
    with pytest.raises(RuntimeError, match="^the group member did not start$"):
        es.killed_member("b", "t", "g")
    assert seen[-2:] == ["kill", "wait"]


def test_a_holding_member_reports_once_it_has_records(monkeypatch, capsys):
    polls = [{}, {"p": [1]}]
    made = []

    def make(*args):
        made.append(args)
        return SimpleNamespace(poll=lambda timeout_ms: polls.pop(0))

    monkeypatch.setattr(es, "consumer", make)
    naps = []
    monkeypatch.setattr(es.time, "sleep", naps.append)
    es.hold("b", "t", "g")
    assert (made, polls, naps) == ([("b", "t", "g")], [], [600])
    assert capsys.readouterr().out == "holding\n"


def test_the_command_runs_holds_and_restarts_the_named_broker(tmp_path, monkeypatch, capsys):
    calls, held, commands = [], [], []
    report = {"a_matches": True, "latency_p95_s": 1}

    def fake(bootstrap, out, seed, orders, restart):
        calls.append((bootstrap, out, seed, orders, restart is None))
        if restart:
            restart()
        out.mkdir(exist_ok=True)
        return dict(report)

    monkeypatch.setattr(es, "run", fake)
    monkeypatch.setattr(es, "hold", lambda *a: held.append(a))
    monkeypatch.setattr(es.subprocess, "run", lambda *a, **k: commands.append((a, k)))
    assert es.main(["hold", "b", "t", "g"]) == 0 and held == [("b", "t", "g")]
    out = tmp_path / "o"
    assert es.main(["run", "--out", str(out)]) == 0
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    assert (out / "event_report.json").read_text() == text
    assert capsys.readouterr().out == text
    report["a_matches"] = False
    given = ["run", "--out", str(out), "--bootstrap", "x:1", "--seed", "3", "--orders", "5"]
    assert es.main([*given, "--restart-container", "broker"]) == 1
    assert calls == [("127.0.0.1:9092", out, 1, 2000, True), ("x:1", out, 3, 5, False)]
    assert commands == [((["docker", "restart", "broker"],), {"check": True})]
    for missing in ([], ["run"]):
        with pytest.raises(SystemExit):
            es.main(missing)
    monkeypatch.setenv("COLUMNS", "200")
    capsys.readouterr()
    with pytest.raises(SystemExit):
        es.main(["run", "--help"])
    text = capsys.readouterr().out
    assert "restart this broker container after producing\n" in text and "XX" not in text
    with pytest.raises(SystemExit):
        es.main(["--help"])
    assert "The order events through a Kafka broker" in capsys.readouterr().out
