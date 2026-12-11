"""The contracts are met by the real fault runners and by a persisted synthetic run."""

from __future__ import annotations

import inspect
import json

import unit_executor as ex
import unit_runner as ur

from contracts.operator import FaultInjector
from contracts.run import validate_result


def test_every_protocol_runner_injector_takes_data_seed_and_count():
    assert ur.RUNNERS
    for runner in ur.RUNNERS.values():
        assert isinstance(runner.inject, FaultInjector)
        assert len(inspect.signature(runner.inject).parameters) == 3


def test_a_persisted_synthetic_run_satisfies_the_result_contract(tmp_path):
    config = ex.ExecutionConfig(protocol="P-TAB", detector="zscore", seed=1)
    ex.execute(config, output=tmp_path)
    results = list(tmp_path.rglob("result.json"))
    assert len(results) == 1
    assert validate_result(json.loads(results[0].read_text())) == []
