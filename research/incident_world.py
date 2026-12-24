"""Simulated operation of the reference platform with faults and independent ground truth (#356).

One run is one minute; one period is ``RUNS`` runs. Events flow source -> broker -> processor ->
warehouse -> marts on one shared host, as queues with capacities, so a symptom can appear upstream
of its cause (backpressure), downstream (starvation) or in several places (shared host). The ground
truth of an incident is the difference between a period and its twin generated with the same random
numbers without that fault; no diagnostic reads it. See ``docs/roadmap/AIOPS_PROTOCOL.md``.

Simulated data only. No benchmark view is read.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

RUNS = 240
#: component, signal, telemetry kind, materiality of a difference from the twin
SIGNALS: tuple[tuple[str, str, str, float], ...] = (
    ("source", "rate", "metrics", 25.0),
    ("source", "latency_ms", "traces", 25.0),
    ("source", "errors", "logs", 0.5),
    ("broker", "backlog", "metrics", 150.0),
    ("broker", "errors", "logs", 0.5),
    ("processor", "latency_ms", "traces", 20.0),
    ("processor", "rate", "metrics", 25.0),
    ("processor", "errors", "logs", 0.5),
    ("processor", "restarts", "jobs", 0.5),
    ("warehouse", "latency_ms", "traces", 20.0),
    ("warehouse", "errors", "logs", 0.5),
    ("warehouse", "lock_wait_ms", "infrastructure", 50.0),
    ("marts", "freshness_s", "quality", 45.0),
    ("marts", "bad_fraction", "quality", 0.02),
    ("marts", "duplicate_fraction", "quality", 0.02),
    ("host", "cpu_pct", "infrastructure", 12.0),
    ("host", "mem_pct", "infrastructure", 12.0),
)
NAMES = tuple(f"{c}.{n}" for c, n, _, _ in SIGNALS)
INDEX = {name: i for i, name in enumerate(NAMES)}
COMPONENTS = ("host", "source", "broker", "processor", "warehouse", "marts")
#: data flows along these; a fault can act against the flow (backpressure) as well as with it
EDGES = (
    ("source", "broker"),
    ("broker", "processor"),
    ("processor", "warehouse"),
    ("warehouse", "marts"),
    ("host", "broker"),
    ("host", "processor"),
    ("host", "warehouse"),
)
SERVICE = ("marts.freshness_s", "marts.bad_fraction", "marts.duplicate_fraction")

DEVELOPMENT = (
    "source_outage",
    "source_slowdown",
    "bad_data",
    "broker_outage",
    "processor_degradation",
    "processor_crash_loop",
    "warehouse_lock",
    "host_contention",
    "concurrent",
    "recurrence",
    "blind_spot",
)
TRANSFER = (
    "silent_stall",
    "duplicate_redelivery",
    "warehouse_slow_growth",
    "broker_slowdown",
    "cascade",
)
RESERVED = (
    "marts_build_fault",
    "clock_skew",
    "partial_source_outage",
    "host_memory_leak",
    "bad_data_and_backpressure",
)
CONDITIONS = ("normal", "sudden", "gradual", "temporary", "recurring")


@dataclass(frozen=True)
class Fault:
    """One cause acting on one component from ``start`` for ``length`` runs."""

    mode: str
    component: str
    start: int
    length: int
    size: float  # 0..1, how severe
    ramp: int = 0  # runs to reach full severity

    def intensity(self, t: int) -> float:
        if not self.start <= t < self.start + self.length:
            return 0.0
        return 1.0 if not self.ramp else min(1.0, (t - self.start + 1) / self.ramp)


@dataclass
class Period:
    pid: str
    family: str  # "healthy" or a fault family; evaluation only
    observed: np.ndarray  # (RUNS, signals), NaN where nothing arrived
    incidents: list[dict[str, Any]] = field(default_factory=list)


def _effects(faults: Sequence[Fault], t: int) -> dict[str, float]:
    e = dict.fromkeys(
        (
            "src_rate",
            "src_latency",
            "broker_cap",
            "proc_cap",
            "wh_cap",
        ),
        1.0,
    )
    e |= dict.fromkeys(
        ("src_errors", "broker_errors", "proc_errors", "wh_errors", "restarts", "lock", "bad",
         "dup", "cpu", "mem"),
        0.0,
    )  # fmt: skip
    for f in faults:
        x = f.intensity(t) * f.size
        if not x:
            continue
        mode = f.mode
        if mode == "outage" and f.component == "source":
            e["src_rate"] *= 1.0 - 0.95 * min(1.0, x + 0.3)
            e["src_errors"] += 3.0 * x
        elif mode == "slow" and f.component == "source":
            e["src_rate"] *= 1.0 - 0.6 * x
            e["src_latency"] *= 1.0 + 6.0 * x
        elif mode == "bad":
            e["bad"] += 0.35 * x
        elif mode == "duplicates":
            e["dup"] += 0.3 * x
            e["src_rate"] *= 1.0 + 0.4 * x
        elif mode == "outage" and f.component == "broker":
            e["broker_cap"] *= 1.0 - 0.95 * min(1.0, x + 0.2)
            e["broker_errors"] += 3.0 * x
        elif mode == "slow" and f.component == "broker":
            e["broker_cap"] *= 1.0 - 0.75 * x
        elif mode == "slow" and f.component == "processor":
            e["proc_cap"] *= 1.0 - 0.65 * x
        elif mode == "crash":
            if (t - f.start) % 6 < 3:  # intermittent
                e["proc_cap"] *= 1.0 - 0.9 * x
                e["restarts"] += 1.0
                e["proc_errors"] += 2.0 * x
        elif mode == "lock":
            e["wh_cap"] *= 1.0 - 0.75 * x
            e["lock"] += 600.0 * x
            e["wh_errors"] += 0.4 * x
        elif mode == "slow" and f.component == "warehouse":
            e["wh_cap"] *= 1.0 - 0.65 * x
        elif mode == "contention":
            e["cpu"] += 55.0 * x
            e["mem"] += 40.0 * x
        else:
            raise ValueError(f"unknown fault: {mode} on {f.component}")
    return e


def _poisson(u: float, lam: float) -> int:
    """Inverse distribution function, so a period and its twin share the same draw."""
    k, p = 0, float(np.exp(-lam))
    total = p
    while u > total and k < 50:
        k += 1
        p *= lam / k
        total += p
    return k


def simulate(faults: Sequence[Fault], noise: dict[str, np.ndarray]) -> np.ndarray:
    """Signal values of one period, before anything is lost or delayed."""
    out = np.zeros((RUNS, len(SIGNALS)))
    backlog, fresh, bad_line, dup_line = 0.0, 5.0, [0.0, 0.0], [0.0, 0.0]
    for t in range(RUNS):
        e = _effects(faults, t)
        n = noise["gauss"][t]
        u = noise["uniform"][t]
        load, speed = noise["load"][t], noise["speed"][t]
        cpu = min(100.0, (32.0 + 8.0 * load / 100.0 + e["cpu"]) * n[15])
        mem = min(100.0, (46.0 + e["mem"]) * n[16])
        host = speed * (1.0 + 2.5 * max(0.0, cpu - 70.0) / 30.0)
        arrivals = load * e["src_rate"]
        accepted = min(arrivals, 260.0 * e["broker_cap"] / host)
        available = backlog + accepted
        processed = min(available, 190.0 * e["proc_cap"] / host, 210.0 * e["wh_cap"] / host)
        backlog = available - processed
        busy = (max(processed, 1.0) / 100.0) ** 0.3
        wh_latency = 30.0 * host * busy / e["wh_cap"] + e["lock"]
        proc_latency = 45.0 * host * busy / e["proc_cap"] + 0.3 * (wh_latency - 30.0 * host * busy)
        if processed < 0.2 * load:
            fresh += 60.0
        else:
            fresh = 5.0 + 60.0 * backlog / processed
        bad_line.append(e["bad"])
        dup_line.append(e["dup"])
        values = (
            arrivals * n[0],
            20.0 * e["src_latency"] * n[1],
            _poisson(u[2], 0.04 + e["src_errors"] + noise["burst"][t, 2]),
            backlog * n[3],
            _poisson(u[4], 0.04 + e["broker_errors"] + noise["burst"][t, 4]),
            proc_latency * n[5],
            processed * n[6],
            _poisson(u[7], 0.06 + e["proc_errors"] + noise["burst"][t, 7]),
            e["restarts"],
            wh_latency * n[9],
            _poisson(u[10], 0.04 + e["wh_errors"] + noise["burst"][t, 10]),
            (5.0 + e["lock"]) * n[11],
            fresh * n[12],
            0.006 * n[13] + bad_line[-3],
            0.004 * n[14] + dup_line[-3],
            cpu,
            mem,
        )
        out[t] = values
    return out


def _noise(rng: np.random.Generator, condition: str, healthy_extras: bool) -> dict[str, np.ndarray]:
    t = np.arange(RUNS)
    phase = rng.uniform(0, 2 * np.pi)
    load = 100.0 * (1.0 + 0.12 * np.sin(2 * np.pi * t / RUNS + phase)) * rng.uniform(0.85, 1.15)
    load *= np.exp(rng.normal(0, 0.05, RUNS))
    burst = np.zeros((RUNS, len(SIGNALS)))
    if healthy_extras:
        for _ in range(int(rng.integers(0, 3))):  # a traffic surge is unusual, not a fault
            at, length = int(rng.integers(RUNS - 20)), int(rng.integers(5, 20))
            load[at : at + length] *= rng.uniform(1.4, 2.0)
        for _ in range(int(rng.integers(0, 4))):  # errors that have no effect
            at, length = int(rng.integers(RUNS - 4)), int(rng.integers(1, 4))
            burst[at : at + length, rng.choice([2, 4, 7, 10])] += rng.uniform(1.0, 3.0)
    shift = {
        "normal": np.zeros(RUNS),
        "sudden": np.ones(RUNS),
        "gradual": t / RUNS,
        "temporary": ((t >= 60) & (t < 150)).astype(float),
        "recurring": ((t // 40) % 2).astype(float),
    }[condition]
    gauss = np.exp(rng.normal(0, 0.07, (RUNS, len(SIGNALS))))
    if healthy_extras:  # an isolated spike of one signal with nothing behind it
        for _ in range(int(rng.integers(0, 4))):
            gauss[int(rng.integers(RUNS)), int(rng.choice([1, 5, 9]))] *= rng.uniform(2.0, 4.0)
    return {
        "load": load * (1.0 + 0.5 * shift),
        "speed": 1.0 + 0.6 * shift,  # a slower platform
        "gauss": gauss,
        "uniform": rng.random((RUNS, len(SIGNALS))),
        "burst": burst,
    }


def _faults(family: str, rng: np.random.Generator) -> list[list[Fault]]:
    """The incidents of one period: each is the list of causes injected together."""
    start = int(rng.integers(30, 150))
    length = int(rng.integers(20, 50))
    size = float(rng.uniform(0.4, 1.0))

    def one(mode: str, component: str, at: int = start, n: int = length, ramp: int = 0) -> Fault:
        return Fault(mode, component, at, n, size, ramp)

    simple = {
        "source_outage": ("outage", "source", 0),
        "source_slowdown": ("slow", "source", 0),
        "bad_data": ("bad", "source", 0),
        "broker_outage": ("outage", "broker", 0),
        "processor_degradation": ("slow", "processor", 30),
        "processor_crash_loop": ("crash", "processor", 0),
        "warehouse_lock": ("lock", "warehouse", 0),
        "host_contention": ("contention", "host", 8),
        "silent_stall": ("slow", "processor", 0),
        "duplicate_redelivery": ("duplicates", "source", 0),
        "warehouse_slow_growth": ("slow", "warehouse", 40),
        "broker_slowdown": ("slow", "broker", 0),
    }
    if family in simple:
        mode, component, ramp = simple[family]
        return [[one(mode, component, ramp=ramp)]]
    if family == "concurrent":
        first, second = rng.choice(
            ["bad_data", "source_outage", "warehouse_lock", "processor_crash_loop"], 2, False
        )
        a = _faults(str(first), rng)[0][0]
        b = _faults(str(second), rng)[0][0]
        at = a.start + int(rng.integers(0, 12))
        return [[a], [Fault(b.mode, b.component, at, b.length, b.size, b.ramp)]]
    if family == "recurrence":
        mode, component = [("lock", "warehouse"), ("crash", "processor")][int(rng.integers(2))]
        early = int(rng.integers(20, 60))
        return [[one(mode, component, early, 18)], [one(mode, component, early + 80, 18)]]
    if family == "blind_spot":
        mode, component = [("slow", "processor"), ("slow", "warehouse")][int(rng.integers(2))]
        return [[one(mode, component)]]
    if family == "cascade":
        return [
            [
                one("lock", "warehouse"),
                one("crash", "processor", start + 10, max(12, length - 10)),
            ]
        ]
    if family in RESERVED:
        raise PermissionError(f"{family} is reserved for an authorized campaign (AIOps protocol)")
    raise ValueError(f"unknown family: {family}")


def _truth(
    full: np.ndarray, twin: np.ndarray, causes: list[Fault], identifiable: bool
) -> dict[str, Any] | None:
    """What this set of causes changed, from the difference with the run without it."""
    limits = np.array([m for *_, m in SIGNALS])
    material = np.abs(full - twin) > limits
    if not material.any():
        return None  # the fault was absorbed: there is no incident to find
    first = {}
    for i, (component, *_) in enumerate(SIGNALS):
        if material[:, i].any():
            at = int(np.argmax(material[:, i]))
            first[component] = min(at, first.get(component, at))
    roots = sorted({c.component for c in causes})
    start = min(c.start for c in causes)
    end = int(RUNS - 1 - np.argmax(material.any(axis=1)[::-1]))
    service = material[:, [INDEX[s] for s in SERVICE]].any(axis=1)
    reached = [r for r in roots]
    edges = []
    for component, _ in sorted(first.items(), key=lambda p: (p[1], COMPONENTS.index(p[0]))):
        if component in reached:
            continue
        for a, b in EDGES:
            other = a if b == component else b if a == component else None
            if other in reached:
                edges.append((other, component))
                reached.append(component)
                break
    return {
        "start": start,
        "end": max(start, end),
        "breach": int(np.argmax(service)) if service.any() else None,
        "modes": sorted({f"{c.mode}:{c.component}" for c in causes}),
        "roots": roots,
        "affected": sorted(set(first) | set(roots)),
        "first_affected": first,
        "edges": sorted(edges),
        "identifiable": identifiable,
    }


def _observe(
    values: np.ndarray, rng: np.random.Generator, blind: Sequence[tuple[str, int, int]]
) -> np.ndarray:
    """What the monitoring receives: late, partly missing."""
    seen = values.copy()
    for i, (_, _, kind, _) in enumerate(SIGNALS):
        late = 2 if kind == "quality" else int(rng.random() < 0.3 and kind == "logs")
        if late:
            seen[late:, i] = values[:-late, i]
            seen[:late, i] = np.nan
    seen[rng.random(seen.shape) < 0.02] = np.nan
    lost = list(blind)
    if rng.random() < 0.3:  # a monitoring agent drops out for a while
        at = int(rng.integers(RUNS - 10))
        lost.append((str(rng.choice(COMPONENTS)), at, at + int(rng.integers(2, 9))))
    for component, a, b in lost:
        columns = [i for i, s in enumerate(SIGNALS) if s[0] == component]
        seen[a:b, columns] = np.nan
    return seen


def period(pid: str, family: str, seed: int, condition: str = "normal") -> Period:
    rng = np.random.default_rng(seed)
    noise = _noise(rng, condition, healthy_extras=True)
    groups = [] if family == "healthy" else _faults(family, rng)
    every = [f for g in groups for f in g]
    full = simulate(every, noise)
    blind = []
    if family == "blind_spot":
        start = every[0].start - 2
        blind = [(c, start, RUNS) for c in ("processor", "warehouse")]
    incidents = []
    for group in groups:
        twin = simulate([f for f in every if f not in group], noise)
        found = _truth(full, twin, group, family != "blind_spot")
        if found:
            incidents.append(found)
    return Period(pid, family, _observe(full, rng, blind), incidents)


def generate(
    pool: str, seed: int, periods: int, condition: str = "normal", healthy_share: float = 0.3
) -> list[Period]:
    """``periods`` independent periods of one pool, shuffled; identifiers say nothing."""
    families = {"development": DEVELOPMENT, "transfer": TRANSFER}
    if pool not in families:
        raise PermissionError(f"the {pool} pool needs an authorization record (AIOps protocol)")
    rng = np.random.default_rng(seed)
    faulty = periods - round(periods * healthy_share)
    wanted = [families[pool][i % len(families[pool])] for i in range(faulty)]
    wanted += ["healthy"] * (periods - faulty)
    rng.shuffle(wanted)
    seeds = rng.integers(2**62, size=periods)
    return [
        period(f"p{seed}-{i:04d}", family, int(seeds[i]), condition)
        for i, family in enumerate(wanted)
    ]
