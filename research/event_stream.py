"""The order events through a Kafka broker into the scenario sink (#348).

Requirements: ``docs/roadmap/EVENT_REQUIREMENTS.md``. Producers key by order, so a partition keeps
the order of each order. The sink commits its rows and event identifiers first and the group offset
second: a crash in between redelivers and nothing is applied twice. A second consumer group reads
the same events on its own. ``run`` breaks things one at a time and records what was observed.
Synthetic data only, one broker node.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import connectors as cn
import scenario as sc
import scenario_pipeline as sp

PARTITIONS = 3
BATCH = 200
RATE = 200  # events per second of the latency measurement
SESSION_MS = 6000


def producer(bootstrap: str) -> Any:
    from kafka import KafkaProducer

    return KafkaProducer(bootstrap_servers=bootstrap)  # idempotent, acks=all by default


def consumer(bootstrap: str, topic: str, group: str) -> Any:
    from kafka import KafkaConsumer

    return KafkaConsumer(
        topic,
        bootstrap_servers=bootstrap,
        group_id=group,
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        max_poll_records=BATCH,
        session_timeout_ms=SESSION_MS,
        heartbeat_interval_ms=SESSION_MS // 3,
    )


def create_topic(bootstrap: str, topic: str) -> None:
    from kafka.admin import KafkaAdminClient

    admin = KafkaAdminClient(bootstrap_servers=bootstrap)
    try:
        admin.create_topics({topic: {"num_partitions": PARTITIONS, "replication_factor": 1}})
    finally:
        admin.close()


def publish(send: Any, topic: str, events: Sequence[Mapping[str, Any]], rate: float = 0) -> None:
    """Send the events keyed by order, each stamped with its production time."""
    started = time.monotonic()
    for index, event in enumerate(events):
        if rate:
            time.sleep(max(0.0, started + index / rate - time.monotonic()))
        value = json.dumps({**event, "produced_at": time.time()}).encode()
        send.send(topic, value=value, key=str(event["order_id"]).encode())
    send.flush()


def arrivals(
    events: Sequence[Mapping[str, Any]], late_every: int = 97, repeat_every: int = 89
) -> list[Mapping[str, Any]]:
    """The stream as it arrives: some whole orders at the end, some events twice."""
    held = {e["order_id"] for e in events if e["order_id"] % late_every == 0}
    on_time = [e for e in events if e["order_id"] not in held]
    out = []
    for index, event in enumerate(on_time):
        out.append(event)
        if index % repeat_every == 0:
            out.append(event)
    return out + [e for e in events if e["order_id"] in held]


def behind(source: Any) -> int:
    """Records produced that this group has not committed."""
    partitions = list(source.assignment())
    ends = source.end_offsets(partitions)
    return sum(ends[p] - (source.committed(p) or 0) for p in partitions)


def drain(
    source: Any,
    con: Any,
    record: dict[str, Any],
    seen: dict[str, str],
    expected: int,
    fail: Callable[[], None] | None = None,
    latencies: list[float] | None = None,
    timeout_s: float = 120,
) -> None:
    """Apply records until ``expected`` distinct events are in the sink and nothing is waiting."""
    deadline = time.monotonic() + timeout_s
    while True:
        polled = source.poll(timeout_ms=500)
        for partition, records in polled.items():
            batch = [(r.offset + 1, json.loads(r.value)) for r in records]
            stream = f"{partition.topic}:{partition.partition}"
            cn.apply_events(con, stream, batch, record, seen)
            if latencies is not None:
                now = time.time()
                latencies.extend(now - e["produced_at"] for _, e in batch)
            if fail:
                fail()  # between the sink commit and the offset commit
            source.commit()
        applied = con.execute("select count(*) from applied_event").fetchone()[0]
        if not polled and source.assignment() and applied >= expected and behind(source) == 0:
            return
        if time.monotonic() > deadline:
            raise TimeoutError(f"{applied} of {expected} events after {timeout_s} s")


def monitor(source: Any, total: int, timeout_s: float = 60) -> Counter[str]:
    """The second consumer: distinct events by type, with no sink of the first one."""
    seen: dict[str, str] = {}
    read = 0
    deadline = time.monotonic() + timeout_s
    while read < total:
        for records in source.poll(timeout_ms=500).values():
            for found in records:
                event = json.loads(found.value)
                seen[event["event_id"]] = event["type"]
                read += 1
            source.commit()
        if time.monotonic() > deadline:
            raise TimeoutError(f"the monitor read {read} of {total}")
    return Counter(seen.values())


def p95(values: Sequence[float]) -> float:
    ordered = sorted(values)
    return ordered[max(0, -(-95 * len(ordered) // 100) - 1)]


def sink(path: Path, data: Mapping[str, Any]) -> Any:
    path.unlink(missing_ok=True)
    con = cn.open_sink(path)
    for name in cn.MUTABLE:
        cn.upsert(con, name, data[name])
    cn.upsert(con, "shipments", data["shipments"])
    return con


def _die() -> None:
    raise OSError("consumer killed before committing its offset")


def hold(bootstrap: str, topic: str, group: str) -> None:
    """A group member that takes records and never commits; the caller kills it."""
    source = consumer(bootstrap, topic, group)
    while not source.poll(timeout_ms=500):
        pass
    print("holding", flush=True)
    time.sleep(600)


def killed_member(bootstrap: str, topic: str, group: str) -> None:
    process = subprocess.Popen(
        [sys.executable, __file__, "hold", bootstrap, topic, group],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        if process.stdout is None or process.stdout.readline().strip() != "holding":
            raise RuntimeError("the group member did not start")
    finally:
        process.kill()
        process.wait()


def run(
    bootstrap: str,
    out: Path,
    seed: int,
    orders: int,
    restart: Callable[[], None] | None = None,
) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    data = sc.generate(seed, orders)
    truth = sc.expected(data)
    topic = f"orders-{seed}-{orders}-{int(time.time())}"
    create_topic(bootstrap, topic)
    stream = arrivals(data["events"])
    send = producer(bootstrap)
    publish(send, topic, stream)
    if restart:
        restart()
    found: dict[str, Any] = {"topic": topic, "partitions": PARTITIONS, "produced": len(stream)}
    expected = len(data["events"])

    # the second group reads everything while the sink group has not started: its own offsets
    other = consumer(bootstrap, topic, f"{topic}-monitor")
    kinds = monitor(other, len(stream))
    other.close()
    found["monitor_matches"] = kinds == Counter(e["type"] for e in data["events"])

    record, seen = cn.run_record("kafka"), {}
    con = sink(out / "events.duckdb", data)
    first = consumer(bootstrap, topic, f"{topic}-sink")
    try:
        drain(first, con, record, seen, expected, fail=_die)
    except OSError:
        found["backlog_after_crash"] = behind(first)
    first.close(autocommit=False)
    again = consumer(bootstrap, topic, f"{topic}-sink")
    drain(again, con, record, seen, expected)
    again.close()
    found["crash_then_resume_matches"] = sp.marts(con) == truth
    found["redelivered_or_repeated"] = record["duplicates"]
    found["late"] = record["late"]
    con.close()

    replay = sink(out / "replay.duckdb", data)
    reader = consumer(bootstrap, topic, f"{topic}-sink")
    while not reader.assignment():
        reader.poll(timeout_ms=200)
    reader.seek_to_beginning()
    drain(reader, replay, cn.run_record("kafka"), {}, expected)
    reader.close()
    found["replay_matches"] = sp.marts(replay) == truth
    replay.close()

    killed_member(bootstrap, topic, f"{topic}-takeover")
    started = time.monotonic()
    taken = sink(out / "takeover.duckdb", data)
    survivor = consumer(bootstrap, topic, f"{topic}-takeover")
    drain(survivor, taken, cn.run_record("kafka"), {}, expected)
    survivor.close()
    found["takeover_matches"] = sp.marts(taken) == truth
    found["takeover_seconds"] = round(time.monotonic() - started, 2)
    taken.close()

    live = f"{topic}-live"
    create_topic(bootstrap, live)
    fresh = sink(out / "live.duckdb", data)
    reader = consumer(bootstrap, live, f"{live}-sink")
    while not reader.assignment():
        reader.poll(timeout_ms=200)
    thread = threading.Thread(target=publish, args=(send, live, data["events"], RATE))
    latencies: list[float] = []
    thread.start()
    drain(reader, fresh, cn.run_record("kafka"), {}, expected, latencies=latencies)
    thread.join()
    reader.close()
    send.close()
    found["live_matches"] = sp.marts(fresh) == truth
    found["latency_p95_s"] = round(p95(latencies), 3)
    found["rate_per_s"] = RATE
    fresh.close()

    with (out / "connector_runs.jsonl").open("a") as handle:
        handle.write(json.dumps({**record, "batch": f"{seed}-{orders}"}, sort_keys=True) + "\n")
    return {**found, "record": record}


def passed(report: Mapping[str, Any]) -> bool:
    checks = [v for k, v in report.items() if k.endswith("_matches")]
    return bool(checks) and all(checks) and report["latency_p95_s"] <= 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    member = commands.add_parser("hold")
    member.add_argument("bootstrap")
    member.add_argument("topic")
    member.add_argument("group")
    one = commands.add_parser("run")
    one.add_argument("--bootstrap", default="127.0.0.1:9092")
    one.add_argument("--out", type=Path, required=True)
    one.add_argument("--seed", type=int, default=1)
    one.add_argument("--orders", type=int, default=2000)
    one.add_argument("--restart-container", help="restart this broker container after producing")
    args = parser.parse_args(argv)
    if args.command == "hold":
        hold(args.bootstrap, args.topic, args.group)
        return 0
    restart = None
    if args.restart_container:

        def restart() -> None:
            subprocess.run(["docker", "restart", args.restart_container], check=True)

    report = run(args.bootstrap, args.out, args.seed, args.orders, restart)
    (args.out / "event_report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if passed(report) else 1


if __name__ == "__main__":
    sys.exit(main())
