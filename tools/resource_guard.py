"""Pre-run resource guard: refuse an expensive run when free disk or memory is below the budget.

Budgets default to config/ (python -m tools.settings); flags override them.

Usage: python -m tools.resource_guard [--path .] [--env NAME] [--min-free-gb N] [--min-ram-gb N]
Exit status 0 when the budget is met, 1 when the run should not start.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from tools.settings import load

GIB = 1024**3


@dataclass
class Verdict:
    ok: bool
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def evaluate(
    free_disk: int, available_ram: int | None, min_free_gb: float, min_ram_gb: float
) -> Verdict:
    if min_free_gb <= 0 or min_ram_gb <= 0:
        raise ValueError("budgets must be positive")
    reasons, notes = [], []
    if free_disk < min_free_gb * GIB:
        reasons.append(
            f"free disk {free_disk / GIB:.1f} GiB is below the {min_free_gb:.1f} GiB budget"
        )
    if available_ram is None:
        notes.append("available memory could not be read; memory budget not enforced")
    elif available_ram < min_ram_gb * GIB:
        reasons.append(
            f"available memory {available_ram / GIB:.1f} GiB is below "
            f"the {min_ram_gb:.1f} GiB budget"
        )
    return Verdict(not reasons, reasons, notes)


def parse_vm_stat(text: str) -> int | None:
    page = re.search(r"page size of (\d+) bytes", text)
    if not page:
        return None
    pages = 0
    for name in ("free", "inactive", "speculative"):
        match = re.search(rf"Pages {name}:\s+(\d+)\.", text)
        pages += int(match.group(1)) if match else 0
    return pages * int(page.group(1))


def parse_meminfo(text: str) -> int | None:
    match = re.search(r"MemAvailable:\s+(\d+) kB", text)
    return int(match.group(1)) * 1024 if match else None


def available_ram() -> int | None:
    try:
        if sys.platform == "darwin":
            return parse_vm_stat(subprocess.run(["vm_stat"], capture_output=True, text=True).stdout)
        return parse_meminfo(Path("/proc/meminfo").read_text())
    except OSError:
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=Path("."))
    parser.add_argument("--env", help="settings environment (config/environments)")
    parser.add_argument("--min-free-gb", type=float, help="default: the settings value")
    parser.add_argument("--min-ram-gb", type=float, help="default: the settings value")
    args = parser.parse_args(argv)
    budget = load(Path(__file__).resolve().parents[1], args.env).resources
    verdict = evaluate(
        shutil.disk_usage(args.path).free,
        available_ram(),
        args.min_free_gb or budget.min_free_disk_gb,
        args.min_ram_gb or budget.min_available_ram_gb,
    )
    for note in verdict.notes:
        print(f"note: {note}")
    for reason in verdict.reasons:
        print(f"refuse: {reason}")
    if verdict.ok:
        print("resource guard: ok")
    return 0 if verdict.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
