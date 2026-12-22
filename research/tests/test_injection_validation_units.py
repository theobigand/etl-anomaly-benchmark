"""Every non-tabular operator: its real output passes; unchanged, extra and wrong edits fail."""

import copy

import injection_validation_units as uv
import numpy as np
import pandas as pd
import pipeline_batch as pb
import pipeline_faults as pf
import protocol_engine as pe
import pytest
import unit_runner as ur

W = ur.WINDOW


def _inputs(protocol):
    rng = np.random.default_rng(5)
    if protocol == "P-TS":
        return pd.DataFrame(rng.normal(size=(40 * W, 2)), columns=["u", "v"])
    if protocol == "P-SEQ":
        return {f"s{i:02d}": [f"e{(i + j) % 7}" for j in range(6)] for i in range(30)}
    if protocol == "P-NEST":
        return [{"meta": {"id": f"r{i}", "kind": "k"}, "n": i} for i in range(30)]
    parent = pd.DataFrame({"parent_id": np.arange(10)})
    child = pd.DataFrame({"parent_id": rng.integers(0, 10, 40), "x": rng.normal(size=40)})
    return {"parent": parent, "child": child}


CASES = [
    ("P-TS", "level_shift", 0.0),
    ("P-TS", "spike", 5.0),
    ("P-TS", "registered", 0.0),
    ("P-SEQ", "drop_event", 2.0),
    ("P-SEQ", "registered", 0.0),
    ("P-NEST", "registered", 0.0),
    ("P-NEST", "type_change", 1.0),
    ("P-REL", "registered", 0.0),
]


def _run(protocol, operator, severity):
    data = _inputs(protocol)
    out, truth = pe._inject_test(protocol, data, 4, 9, "meta.id", operator, severity)
    check = lambda a, t=truth, k=4: uv.validate_units(  # noqa: E731
        protocol, operator, data, a, t, severity, k, W
    )
    return data, out, truth, check


@pytest.mark.parametrize(("protocol", "operator", "severity"), CASES)
def test_the_real_operator_passes_and_an_unchanged_input_is_rejected(protocol, operator, severity):
    data, out, truth, check = _run(protocol, operator, severity)
    assert check(out).failed == []
    same = data.rename(columns=str) if protocol == "P-TS" else copy.deepcopy(data)
    assert not check(same).passed
    assert "requested_count" in check(out, truth, 5).failed
    assert not check(out, truth[:-1], 3).passed  # an unlabelled change


def test_a_wrong_magnitude_and_a_wrong_edit_are_rejected():
    data, out, truth, check = _run("P-TS", "spike", 5.0)
    bigger = data.rename(columns=str) + (out - data.rename(columns=str)) * 2
    assert check(bigger).failed == ["offset_has_the_requested_size"]
    _, seqs, names, check = _run("P-SEQ", "registered", 0.0)
    seqs[names[0]] = seqs[names[0]][:-1]
    assert "one_adjacent_pair_exchanged" in check(seqs).failed
    _, records, _, check = _run("P-NEST", "type_change", 1.0)
    for record in records:
        record["n"] = -1
    assert not check(records).passed
    data, tables, _, check = _run("P-REL", "registered", 0.0)
    tables["child"] = tables["child"].assign(x=0.0)
    assert "only_the_reference_changed" in check(tables).failed


def _batches():
    rng = np.random.default_rng(1)
    out = []
    for i in range(6):
        frame = pd.DataFrame(rng.normal(size=(30, 3)), columns=["a", "b", "c"])
        frame[pb.TIME] = pd.date_range("2026-01-01", periods=30, freq="min") + pd.Timedelta(days=i)
        out.append(frame)
    return out


@pytest.mark.parametrize("mechanism", pb.MECHANISMS)
@pytest.mark.parametrize("level", pb.LEVELS)
def test_each_batch_mechanism_passes_its_validator_and_a_clean_batch_does_not(mechanism, level):
    clean = _batches()
    batch, history = clean[-1], clean[:-1]
    sd = pd.concat(history)[["a", "b", "c"]].std()
    value = pb.SEVERITY[mechanism][level]
    out = pb.apply_fault(batch, mechanism, level, np.random.default_rng(2), history=history, sd=sd)
    found = uv.validate_batch(mechanism, value, batch, out, history, sd, pb.TIME)
    assert found.failed == []
    same = uv.validate_batch(mechanism, value, batch, batch.copy(), history, sd, pb.TIME)
    assert not same.passed


def test_a_rejected_batch_is_reported_and_still_delivered(monkeypatch):
    clean = _batches()
    monkeypatch.setattr(pb, "apply_fault", lambda batch, *a, **k: batch.copy())
    rejected = []
    sd = clean[0][["a", "b", "c"]].std()
    out = pb.checked_fault(
        clean[1], "unit_change", 0, np.random.default_rng(0), clean[:1], sd, rejected
    )
    assert len(out) == 30
    assert rejected[0]["mechanism"] == "unit_change" and "batch_changed" in rejected[0]["failed"]


@pytest.mark.parametrize("mechanism", list(pf.MECHANISMS))
def test_each_pipeline_mechanism_passes_its_validator_and_wrong_labels_do_not(mechanism):
    frame = pd.DataFrame({"order_id": range(20), "amount": np.linspace(1, 20, 20)})
    changed, rows = pf._apply(frame, mechanism, 3, 4, 10.0)
    assert uv.validate_pipeline(mechanism, frame, changed, rows, 10.0).failed == []
    assert not uv.validate_pipeline(mechanism, frame, frame.copy(), rows, 10.0).passed
    assert not uv.validate_pipeline(mechanism, frame, changed, rows[:-1], 10.0).passed
