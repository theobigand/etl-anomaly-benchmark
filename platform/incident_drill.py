"""Inject faults into a real Kafka to PostgreSQL pipeline and diagnose what is observed (#356).

A producer, a Kafka broker, a consumer and a PostgreSQL load run on this machine; every second the
drill samples the same signals the simulator has (host signals are not measured). Faults are real:
a table lock, a paused broker container, a slowed or crashing consumer, a stopped or defective
producer. The injection schedule is the ground truth and is written apart from the observations.
Each run is one trial per fault, with its own containers and healthy baseline. --summarise counts
outcomes over several runs: counts of these injections on this machine, never an operational rate.

Needs ``POSTGRES_DSN``, a broker at ``KAFKA_BOOTSTRAP`` and, to pause it, its container name.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))

import incident_abstain as abstain  # noqa: E402
import incident_detect as idt  # noqa: E402
import incident_rca as rca  # noqa: E402
import incident_world as iw  # noqa: E402
import numpy as np  # noqa: E402

RATE = 100  # events per second
BASELINE, ACTIVE, QUIET = 90, 25, 40  # seconds
#: (name, component)
FAULTS = (
    ("warehouse_lock", "warehouse"),
    ("bad_data", "source"),
    ("duplicate_redelivery", "source"),
    ("processor_slow", "processor"),
    ("processor_crash_loop", "processor"),
    ("broker_paused", "broker"),
    ("source_stopped", "source"),
)
#: smallest spread per signal, so a silent baseline does not make any change infinite
FLOORS = {
    "rate": 10.0,
    "latency_ms": 5.0,
    "errors": 0.15,
    "backlog": 0.3,  # the backlog and freshness are compared on a logarithmic scale
    "restarts": 0.1,
    "lock_wait_ms": 20.0,
    "freshness_s": 0.3,
    "bad_fraction": 0.01,
    "duplicate_fraction": 0.01,
}


class Pipeline:
    def __init__(self, dsn: str, bootstrap: str) -> None:
        from kafka import KafkaConsumer, KafkaProducer
        from kafka.admin import KafkaAdminClient

        self.dsn, self.topic = dsn, f"drill-{uuid.uuid4().hex[:8]}"
        self.fault: str | None = None
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.count: dict[str, float] = {}
        admin = KafkaAdminClient(bootstrap_servers=bootstrap)
        admin.create_topics({self.topic: {"num_partitions": 1, "replication_factor": 1}})
        admin.close()
        self.producer = KafkaProducer(
            bootstrap_servers=bootstrap, max_block_ms=1000, request_timeout_ms=5000,
            delivery_timeout_ms=8000,
        )  # fmt: skip
        self.consumer_args = {
            "bootstrap_servers": bootstrap, "group_id": self.topic, "enable_auto_commit": False,
            "auto_offset_reset": "earliest", "max_poll_records": 200,
        }  # fmt: skip
        self.make_consumer = KafkaConsumer
        with self.connect() as con:
            con.execute("drop table if exists drill_orders")
            con.execute(
                "create table drill_orders "
                "(id bigint primary key, amount numeric, at double precision)"
            )

    def connect(self) -> Any:
        import psycopg

        return psycopg.connect(self.dsn, autocommit=True)

    def add(self, key: str, value: float) -> None:
        with self.lock:
            self.count[key] = self.count.get(key, 0.0) + value

    def produce(self) -> None:
        sent = 0
        tick = time.monotonic()
        while not self.stop.is_set():
            tick += 0.1
            if self.fault != "source_stopped":
                started = time.monotonic()
                for _ in range(RATE // 10):
                    sent += 1
                    ident = sent
                    if self.fault == "duplicate_redelivery" and sent % 4 == 0:
                        ident = max(1, sent - 50)
                    bad = self.fault == "bad_data" and sent % 3 == 0
                    value = {"id": ident, "amount": None if bad else 1.0, "at": time.time()}
                    try:
                        self.producer.send(self.topic, json.dumps(value).encode())
                        self.add("produced", 1)
                    except Exception:  # a paused broker refuses; that is the observation
                        self.add("source.errors", 1)
                        break
                self.add("produce_ms", 1000 * (time.monotonic() - started))
                self.add("produce_batches", 1)
            time.sleep(max(0.0, tick - time.monotonic()))

    def consume(self) -> None:
        consumer = self.make_consumer(self.topic, **self.consumer_args)
        con = self.connect()
        batches = 0
        while not self.stop.is_set():
            try:
                started = time.monotonic()
                polled = consumer.poll(timeout_ms=200, max_records=200)
                records = [r for part in polled.values() for r in part]
                if not records:
                    continue
                batches += 1
                if self.fault == "processor_crash_loop" and batches % 5 == 0:
                    raise RuntimeError("injected consumer crash")
                if self.fault == "processor_slow":
                    time.sleep(3.0)
                rows = [json.loads(r.value) for r in records]
                wrote = time.monotonic()
                with con.cursor() as cur:
                    cur.executemany(
                        "insert into drill_orders values (%(id)s, %(amount)s, %(at)s) "
                        "on conflict (id) do nothing",
                        rows,
                    )
                    inserted = max(cur.rowcount, 0)
                warehouse_ms = 1000 * (time.monotonic() - wrote)
                consumer.commit()
                # one step: a sample between two of these would read a batch without its timings
                with self.lock:
                    for key, value in (
                        ("warehouse_ms", warehouse_ms),
                        ("processed", len(rows)),
                        ("bad", sum(r["amount"] is None for r in rows)),
                        ("duplicates", len(rows) - inserted),
                        ("batch_ms", 1000 * (time.monotonic() - started)),
                        ("batches", 1),
                    ):
                        self.count[key] = self.count.get(key, 0.0) + value
                    self.count["newest"] = max(r["at"] for r in rows)
            except Exception as error:  # restart the consumer, as a supervisor would
                self.add("processor.errors", 1)
                self.add("processor.restarts", 1)
                print(f"consumer restarted: {type(error).__name__}", file=sys.stderr)
                consumer.close(autocommit=False)
                time.sleep(1.0)
                consumer = self.make_consumer(self.topic, **self.consumer_args)
        consumer.close(autocommit=False)
        con.close()

    def sample(self, watcher: Any, monitor: Any, newest: float) -> tuple[np.ndarray, float]:
        """The signals of the last second, in the simulator's order; NaN where not observed."""
        with self.lock:
            c, self.count = self.count, {}
        newest = c.get("newest", newest)
        row = np.full(len(iw.SIGNALS), np.nan)

        def put(name: str, value: float) -> None:
            row[iw.INDEX[name]] = value

        put("source.rate", c.get("produced", 0.0))
        if c.get("produce_batches"):
            put("source.latency_ms", c["produce_ms"] / c["produce_batches"])
        put("source.errors", c.get("source.errors", 0.0))
        try:
            from kafka import TopicPartition

            part = TopicPartition(self.topic, 0)
            end = watcher.end_offsets([part], timeout_ms=700)[part]
            done = watcher.committed(part, timeout_ms=700) or 0
            put("broker.backlog", max(0, end - done))
            put("broker.errors", 0.0)
        except Exception:
            put("broker.errors", 3.0)
        put("processor.rate", c.get("processed", 0.0))
        if c.get("batches"):
            put("processor.latency_ms", c["batch_ms"] / c["batches"])
            put("warehouse.latency_ms", c["warehouse_ms"] / c["batches"])
            put("marts.bad_fraction", c["bad"] / max(c["processed"], 1))
            put("marts.duplicate_fraction", c["duplicates"] / max(c["processed"], 1))
        put("processor.errors", c.get("processor.errors", 0.0))
        put("processor.restarts", c.get("processor.restarts", 0.0))
        waited = monitor.execute(
            "select coalesce(max(extract(epoch from now() - query_start)), 0) * 1000 "
            "from pg_stat_activity where wait_event_type = 'Lock'"
        ).fetchone()[0]
        put("warehouse.lock_wait_ms", float(waited))
        put("warehouse.errors", 0.0)
        put("marts.freshness_s", time.time() - newest)
        return row, newest


def pause(container: str, seconds: float) -> None:
    subprocess.run(["docker", "pause", container], check=True, capture_output=True)
    try:
        time.sleep(seconds)
    finally:
        subprocess.run(["docker", "unpause", container], check=True, capture_output=True)


def drive(pipeline: Pipeline, container: str, schedule: list[dict[str, Any]], began: float) -> None:
    """Inject each fault in turn; the schedule records when, apart from the observations."""
    time.sleep(BASELINE)
    for name, component in FAULTS:
        start = time.monotonic() - began
        if name == "warehouse_lock":
            with pipeline.connect() as con, con.transaction():
                con.execute("lock table drill_orders in exclusive mode")
                time.sleep(ACTIVE)
        elif name == "broker_paused":
            pause(container, ACTIVE)
        else:
            pipeline.fault = name
            time.sleep(ACTIVE)
            pipeline.fault = None
        schedule.append(
            {"fault": name, "component": component, "start": start,
             "end": time.monotonic() - began}
        )  # fmt: skip
        time.sleep(QUIET)


def reference(baseline: np.ndarray) -> dict[str, list[float]]:
    x = idt.transform(baseline)
    with np.errstate(all="ignore"):
        median = np.nan_to_num(np.nanmedian(x, axis=0))
        spread = np.nan_to_num(1.4826 * np.nanmedian(np.abs(x - median), axis=0))
    floors = [FLOORS.get(s[1], 1.0) for s in iw.SIGNALS]
    return {"median": median.tolist(), "spread": np.maximum(spread, floors).tolist()}


def analyse(observed: np.ndarray, schedule: list[dict[str, Any]]) -> dict[str, Any]:
    """Robust z on the live baseline, then the same diagnosis as on simulated periods."""
    ref = reference(observed[10:BASELINE])
    model = {"kind": "robust_z", "reference": ref}
    scores = idt.score(model, observed)
    threshold = float(max(rca.FAR, 1.2 * scores[10:BASELINE].max()))
    raised = idt.alerts(scores > threshold)
    trials = []
    for fault in schedule:
        start, end = int(fault["start"]), int(fault["end"])
        hit = next((a for a, b in raised if a <= end + 10 and b >= start), None)
        trial = {**fault, "detected": hit is not None}
        if hit is not None:
            before = rca.decide(rca.graph_scores(rca.evidence(observed, ref, max(hit, start))))
            seen = rca.evidence(observed, ref, max(hit, start), abstain.ADOPTED["persist"])
            answer = abstain.answer(seen, abstain.ADOPTED, abstain.WEIGHTS)
            trial |= {
                "delay_s": max(hit, start) - start,
                "named": answer["named"],
                "reason": answer["reason"],
                "named_without_rule": before["named"],
                "answer_without_rule": before["order"][:2],
                "answer": answer["order"][:2],
                "moved": sorted(seen["moved"]),
            }
        trials.append(trial)
    false = sum(
        not any(a <= f["end"] + QUIET and b >= f["start"] for f in schedule) for a, b in raised
    )
    return {
        "evidence_class": "failure injection on the live local stack, one trial per fault per run",
        "seconds": len(observed),
        "threshold": threshold,
        "alerts": len(raised),
        "alerts_outside_any_injection": int(false),
        "trials": trials,
    }


def summarise(reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts per fault over independent runs; a name is right when it is the injected component."""
    faults: dict[str, dict[str, Any]] = {}
    for report in reports:
        for trial in report["trials"]:
            row = faults.setdefault(
                trial["fault"],
                {"trials": 0, "detected": 0, "right": 0, "wrong": 0, "abstained": 0,
                 "right_without_rule": 0, "wrong_without_rule": 0, "delays_s": [], "reasons": {}},
            )  # fmt: skip
            row["trials"] += 1
            if not trial["detected"]:
                continue
            row["detected"] += 1
            row["delays_s"].append(round(trial["delay_s"], 1))
            for suffix, named, answer in (
                ("", "named", "answer"),
                ("_without_rule", "named_without_rule", "answer_without_rule"),
            ):
                if trial[named]:
                    good = trial[answer][0] == trial["component"]
                    row[("right" if good else "wrong") + suffix] += 1
            if not trial["named"]:
                row["abstained"] += 1
                reason = trial["reason"]
                row["reasons"][reason] = row["reasons"].get(reason, 0) + 1
    totals = {
        k: sum(r[k] for r in faults.values())
        for k in ("trials", "detected", "right", "wrong", "abstained",
                  "right_without_rule", "wrong_without_rule")
    }  # fmt: skip
    return {
        "evidence_class": "failure injection on the live local stack",
        "runs": len(reports),
        "alerts": sum(r["alerts"] for r in reports),
        "alerts_outside_any_injection": sum(r["alerts_outside_any_injection"] for r in reports),
        "faults": faults,
        "totals": totals,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--broker-container")
    parser.add_argument(
        "--summarise", type=Path, nargs="+", help="drill.json files of several runs"
    )
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.summarise:
        report = summarise([json.loads(p.read_text()) for p in args.summarise])
        text = json.dumps(report, indent=1, sort_keys=True) + "\n"
        (args.out / "drill_summary.json").write_text(text)
        print(json.dumps(report["totals"]))
        return 0
    if not args.broker_container:
        parser.error("--broker-container is required to run a drill")
    pipeline = Pipeline(os.environ["POSTGRES_DSN"], os.environ["KAFKA_BOOTSTRAP"])
    watcher = pipeline.make_consumer(**pipeline.consumer_args)
    monitor = pipeline.connect()
    threads = [threading.Thread(target=f, daemon=True)
               for f in (pipeline.produce, pipeline.consume)]  # fmt: skip
    for thread in threads:
        thread.start()
    schedule: list[dict[str, Any]] = []
    began = time.monotonic()
    injector = threading.Thread(
        target=drive, args=(pipeline, args.broker_container, schedule, began), daemon=True
    )
    injector.start()
    rows, newest, tick = [], time.time(), began
    while injector.is_alive():
        tick += 1.0
        time.sleep(max(0.0, tick - time.monotonic()))
        row, newest = pipeline.sample(watcher, monitor, newest)
        rows.append(row)
    pipeline.stop.set()
    for thread in threads:
        thread.join(timeout=30)
    observed = np.array(rows)
    with (args.out / "drill_observed.jsonl").open("w") as handle:
        for i, row in enumerate(rows):
            values = {
                n: None if np.isnan(v) else round(float(v), 3)
                for n, v in zip(iw.NAMES, row, strict=True)
            }
            handle.write(json.dumps({"second": i, **values}) + "\n")
    (args.out / "drill_schedule.json").write_text(json.dumps(schedule, indent=1) + "\n")
    report = analyse(observed, schedule)
    (args.out / "drill.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(json.dumps(report, indent=1))
    return 0 if len(schedule) == len(FAULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
