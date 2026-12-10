"""The pre-run resource guard (tools/resource_guard.py): refuse to start below the budget."""

from __future__ import annotations

import pytest

from tools import resource_guard as rg

GIB = 1024**3


def test_enough_disk_and_memory_passes():
    verdict = rg.evaluate(free_disk=50 * GIB, available_ram=8 * GIB, min_free_gb=20, min_ram_gb=4)
    assert verdict.ok and verdict.reasons == []


def test_low_disk_refuses_with_the_numbers():
    verdict = rg.evaluate(free_disk=12 * GIB, available_ram=8 * GIB, min_free_gb=20, min_ram_gb=4)
    assert not verdict.ok
    assert verdict.reasons == ["free disk 12.0 GiB is below the 20.0 GiB budget"]


def test_low_memory_refuses_and_both_reasons_are_listed():
    verdict = rg.evaluate(free_disk=1 * GIB, available_ram=1 * GIB, min_free_gb=20, min_ram_gb=4)
    assert [r.split(" ")[0] for r in verdict.reasons] == ["free", "available"]


def test_an_unknown_memory_reading_does_not_block_but_is_reported():
    verdict = rg.evaluate(free_disk=50 * GIB, available_ram=None, min_free_gb=20, min_ram_gb=4)
    assert verdict.ok and verdict.notes == [
        "available memory could not be read; memory budget not enforced"
    ]


def test_the_budget_must_be_positive():
    with pytest.raises(ValueError, match="positive"):
        rg.evaluate(free_disk=GIB, available_ram=GIB, min_free_gb=0, min_ram_gb=1)


def test_vm_stat_output_is_parsed_into_available_bytes():
    sample = (
        "Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
        "Pages free:                               1000.\n"
        "Pages inactive:                           2000.\n"
        "Pages speculative:                         500.\n"
        "Pages active:                             9999.\n"
    )
    assert rg.parse_vm_stat(sample) == (1000 + 2000 + 500) * 16384


def test_meminfo_is_parsed_into_available_bytes():
    assert rg.parse_meminfo("MemTotal: 100 kB\nMemAvailable:   2048 kB\n") == 2048 * 1024
    assert rg.parse_meminfo("MemTotal: 100 kB\n") is None


def test_main_returns_nonzero_when_the_budget_is_not_met(tmp_path, capsys):
    code = rg.main(["--path", str(tmp_path), "--min-free-gb", "100000000"])
    assert code == 1 and "refuse" in capsys.readouterr().out
