"""Fault operator contract: inject faults into protocol data and return the ground truth."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class FaultInjector(Protocol):
    """``(data, seed, count)`` to ``(changed data, truth unit identifiers)``.

    The input is never modified, only the units named in the truth may differ, and the same seed
    gives the same result.
    """

    def __call__(self, data: Any, seed: int, count: int) -> tuple[Any, list[Any]]: ...
