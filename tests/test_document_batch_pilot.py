"""Mechanics of the document-batch pilot."""

import numpy as np

from tools import document_batch_pilot as db


def batches(n=6, extra=0):
    rng = np.random.default_rng(0)
    return [db.simulate_batch(rng, extra, 100) for _ in range(n)], rng


def test_optional_fields_are_present_at_their_probability_and_extra_fields_are_added():
    b, _ = batches(extra=2)
    assert {"coupon", "note", "gift.message", "opt0", "opt1"} <= set(b[0])
    big = db.simulate_batch(np.random.default_rng(1), 0, 20000)
    assert abs(big["coupon"].notna().mean() - 0.3) < 0.02


def test_each_fault_changes_the_batch_as_defined():
    b, rng = batches()
    assert len(db.inject(b[3], "partial_load", 1, rng, b[:3])) == 40
    assert len(db.inject(b[3], "duplicate_load", 2, rng, b[:3])) == 200
    assert db.inject(b[3], "stale_batch", 1, rng, b[:3]).equals(b[0])
    spiked = db.inject(b[3], "null_spike", 2, rng, b[:3])
    assert sum(spiked[f].map(lambda v: v is None).all() for f in db.FIELDS) == 1
    assert not any(c.startswith("user.") for c in db.inject(b[3], "schema_drop", 2, rng, b[:3]))
    assert len(db.inject(b[3], "schema_drop", 0, rng, b[:3]).columns) == len(b[3].columns) - 1


def test_profile_separates_absent_from_null():
    b, rng = batches()
    spiked = db.profile(db.inject(b[0], "null_spike", 2, rng, []), list(db.FIELDS))
    dropped = db.profile(db.inject(b[0], "schema_drop", 2, rng, []), list(db.FIELDS))
    assert max(spiked[f"null_{f}"] for f in db.FIELDS) == 1.0
    assert dropped["absent_user.name"] == 1.0 and dropped["null_user.name"] == 0.0


def test_run_is_deterministic():
    first = db.run_one(0, 0)
    assert first == db.run_one(0, 0) and set(first) == set(db.DETECTORS)
