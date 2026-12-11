"""Resource budget of a run host (disk, memory, concurrency, scratch)."""

from __future__ import annotations

from dataclasses import dataclass

GIB = 1024**3


@dataclass(frozen=True)
class ResourceBudget:
    """Limits an expensive run must respect; the scheduler and the guard read the same values."""

    min_free_disk_gb: float = 20.0
    min_available_ram_gb: float = 2.0
    max_workers: int = 2
    worker_memory_gb: float = 2.0
    scratch_budget_gb: float = 10.0

    def __post_init__(self) -> None:
        for name in ("min_free_disk_gb", "min_available_ram_gb", "worker_memory_gb"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        if self.max_workers < 1:
            raise ValueError("max_workers must be at least 1")
        if self.scratch_budget_gb < 0:
            raise ValueError("scratch_budget_gb must not be negative")

    def workers_for(self, available_ram_bytes: int | None, cpu_count: int) -> int:
        """Workers that fit: bounded by the cap, by cores minus one, and by memory above the floor.

        Returns 0 when not even one worker fits, so the caller refuses to start. An unknown memory
        reading limits the run to one worker.
        """
        by_cpu = max(1, cpu_count - 1)
        if available_ram_bytes is None:
            by_ram = 1
        else:
            spare = available_ram_bytes / GIB - self.min_available_ram_gb
            by_ram = int(spare // self.worker_memory_gb)
        return max(0, min(self.max_workers, by_cpu, by_ram))
