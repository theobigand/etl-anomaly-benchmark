"""One batch reaches the drill's counters in one step, so a sample never sees half of it."""

import importlib.util
import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
spec = importlib.util.spec_from_file_location("incident_drill", ROOT / "platform/incident_drill.py")
drill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drill)


class Cursor:
    rowcount = 1

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def executemany(self, *_):
        pass


def test_a_sample_taken_during_the_commit_sees_no_part_of_the_batch():
    pipeline = object.__new__(drill.Pipeline)
    pipeline.lock, pipeline.stop, pipeline.count = threading.Lock(), threading.Event(), {}
    pipeline.fault, pipeline.topic, pipeline.consumer_args = None, "t", {}
    during_commit = []

    class Consumer:
        def __init__(self, *_, **__):
            pass

        def poll(self, **_):
            pipeline.stop.set()
            record = SimpleNamespace(value=json.dumps({"id": 1, "amount": 1.0, "at": 2.0}))
            return {0: [record]}

        def commit(self):
            during_commit.append(dict(pipeline.count))

        def close(self, **_):
            pass

    pipeline.make_consumer = Consumer
    pipeline.connect = lambda: SimpleNamespace(cursor=Cursor, close=lambda: None)
    pipeline.consume()
    assert during_commit == [{}]
    assert {"warehouse_ms", "batch_ms", "batches", "processed"} <= set(pipeline.count)
