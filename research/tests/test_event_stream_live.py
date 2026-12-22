"""The event arrangement against a real Kafka broker (#348); needs KAFKA_BOOTSTRAP."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

pytest.importorskip("duckdb")
pytest.importorskip("kafka")

import event_stream as es  # noqa: E402

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP")
if not BOOTSTRAP:
    pytest.skip("KAFKA_BOOTSTRAP is not set", allow_module_level=True)


def test_replay_duplicates_late_events_and_a_killed_member_leave_the_oracle(tmp_path):
    report = es.run(BOOTSTRAP, tmp_path, 1, 600)
    assert es.passed(report), report
    assert report["backlog_after_crash"] > 0 and report["late"] > 0
    assert report["redelivered_or_repeated"] > 0
