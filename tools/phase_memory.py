"""Per-phase peak memory of this process on macOS, from the kernel's own counters.

``reset_peak`` restarts the interval peak of the physical footprint and ``read`` returns the current
footprint and that peak, in MiB. No sampling. Elsewhere both report nothing.
"""

from __future__ import annotations

import ctypes
import os
import sys

_MIB = 2**20
# rusage_info_v4: a 16-byte uuid, then 64-bit counters; these are their positions.
_FOOTPRINT, _LIFETIME_PEAK, _INTERVAL_PEAK, _COUNTERS = 7, 28, 33, 35


class _Usage(ctypes.Structure):
    _fields_ = [("uuid", ctypes.c_uint8 * 16), ("counters", ctypes.c_uint64 * _COUNTERS)]


_LIB = ctypes.CDLL("/usr/lib/libproc.dylib") if sys.platform == "darwin" else None


def read() -> dict[str, float] | None:
    """Current footprint, peak since the last reset and peak of the process life."""
    if _LIB is None:
        return None
    usage = _Usage()
    if _LIB.proc_pid_rusage(os.getpid(), 4, ctypes.byref(usage)):
        raise OSError("proc_pid_rusage failed")
    at = usage.counters
    return {
        "now": round(at[_FOOTPRINT] / _MIB, 2),
        "peak": round(at[_INTERVAL_PEAK] / _MIB, 2),
        "lifetime_peak": round(at[_LIFETIME_PEAK] / _MIB, 2),
    }


def reset_peak() -> None:
    if _LIB is not None and _LIB.proc_reset_footprint_interval(os.getpid()):
        raise OSError("proc_reset_footprint_interval failed")


class Phases:
    """Footprint at the start and end of named phases and the peak inside each."""

    def __init__(self) -> None:
        self.found: dict[str, dict[str, float]] = {}

    def run(self, name: str, work):
        before = read()
        reset_peak()
        result = work()
        after = read()
        if before and after:
            self.found[name] = {
                "start": before["now"],
                "peak": after["peak"],
                "end": after["now"],
                "peak_above_start": round(after["peak"] - before["now"], 2),
            }
        return result
