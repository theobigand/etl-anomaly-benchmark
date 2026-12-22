"""Reference order scenario: seeded data, interfaces, contracts and expected results (#467).

Engineering workload on synthetic data only: it reads no benchmark view, fits no detector and its
numbers are never pooled with benchmark results. Standard library only; the engines that process it
are in ``scenario_pipeline``. Workloads and their consumers: ``docs/roadmap/SCENARIO.md``.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import random
from collections.abc import Iterable, Iterator, Mapping
from datetime import datetime, timedelta
from typing import Any

EVIDENCE_CLASS = "synthetic operational scenario"
#: orders per size tier; a run climbs until a stop criterion, the list is not a target
TIERS = (1_000, 10_000, 100_000, 1_000_000)
LIMITS = {"free_disk_gb": 20.0, "seconds": 600.0, "peak_rss_gb": 6.0}
CUSTOMER_TIERS = ("basic", "plus", "premium")
CARRIERS = ("north", "south")
START = datetime(2026, 1, 1)
#: table name -> column names, the logical model shared by every source and sink
COLUMNS = {
    "customers": ("customer_id", "tier"),
    "products": ("sku", "price_cents"),
    "orders": ("order_id", "customer_id", "ordered_at"),
    "order_lines": ("order_id", "line_no", "sku", "qty", "unit_price_cents"),
    "order_status": ("order_id", "status"),
    "shipments": ("order_id", "carrier", "shipped_at"),
}

Rows = list[tuple[Any, ...]]
Tables = dict[str, Rows]


def generate(seed: int, orders: int) -> dict[str, Any]:
    """Reference data, the order change events in arrival order, and the partner shipments."""
    if orders < 1:
        raise ValueError("orders must be at least 1")
    rng = random.Random(seed)
    customers = [(i, rng.choice(CUSTOMER_TIERS)) for i in range(1, max(2, orders // 10) + 1)]
    products = [(f"sku-{i:03d}", rng.randrange(100, 20_000)) for i in range(1, 51)]
    events: list[dict[str, Any]] = []
    shipments: Rows = []
    for order_id in range(1, orders + 1):
        placed = START + timedelta(seconds=order_id * 37 + rng.randrange(30))
        lines = [
            {"line_no": n, "sku": sku, "qty": rng.randrange(1, 6), "unit_price_cents": price}
            for n, (sku, price) in enumerate(rng.sample(products, rng.randrange(1, 4)), 1)
        ]
        order = {"customer_id": rng.choice(customers)[0], "lines": lines}
        events.append(_event("order_placed", order_id, placed, order))
        outcome = rng.random()
        later = placed + timedelta(minutes=rng.randrange(1, 600))
        if outcome < 0.8:
            events.append(_event("order_paid", order_id, later, {}))
            # one paid order in twenty is never shipped: the exception the operator looks for
            if rng.random() < 0.95:
                shipped = (later + timedelta(hours=rng.randrange(1, 48))).isoformat()
                shipments.append((order_id, rng.choice(CARRIERS), shipped))
        elif outcome < 0.9:
            events.append(_event("order_cancelled", order_id, later, {}))
    events.sort(key=lambda e: (e["event_time"], e["event_id"]))
    return {"customers": customers, "products": products, "events": events, "shipments": shipments}


def _event(kind: str, order_id: int, at: datetime, payload: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "event_id": f"{kind}:{order_id}",
        "type": kind,
        "order_id": order_id,
        "event_time": at.isoformat(),
        **payload,
    }


def digest(value: Any) -> str:
    """SHA-256 of the canonical JSON form: equal content gives an equal digest."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def rows_of(events: Iterable[Mapping[str, Any]]) -> Tables:
    """The rows a batch of events adds. Order and repetition of events do not matter to a sink
    that keeps the first row of each key."""
    out: Tables = {"orders": [], "order_lines": [], "order_status": []}
    for event in events:
        order_id = event["order_id"]
        if event["type"] == "order_placed":
            out["orders"].append((order_id, event["customer_id"], event["event_time"]))
            out["order_lines"] += [
                (order_id, *(line[c] for c in COLUMNS["order_lines"][1:]))
                for line in event["lines"]
            ]
        elif event["type"] in ("order_paid", "order_cancelled"):
            out["order_status"].append((order_id, event["type"].removeprefix("order_")))
        else:
            raise ValueError(f"unknown event type: {event['type']!r}")
    return out


def violations(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The operational contract: events that must be quarantined instead of loaded, with reasons."""
    customers = {row[0] for row in data["customers"]}
    skus = {row[0] for row in data["products"]}
    bad = []
    for event in data["events"]:
        if event["type"] != "order_placed":
            continue
        reasons = []
        if event["customer_id"] not in customers:
            reasons.append("unknown_customer")
        if any(line["sku"] not in skus for line in event["lines"]):
            reasons.append("unknown_product")
        if any(line["qty"] <= 0 or line["unit_price_cents"] < 0 for line in event["lines"]):
            reasons.append("invalid_amount")
        if reasons:
            bad.append({"event_id": event["event_id"], "reasons": reasons})
    return bad


def expected(data: Mapping[str, Any]) -> dict[str, list[list[Any]]]:
    """The logical result, computed without any engine: the oracle every arrangement must match."""
    quarantined = {v["event_id"] for v in violations(data)}
    tables = rows_of(e for e in data["events"] if e["event_id"] not in quarantined)
    tier = dict(data["customers"])
    orders: dict[int, tuple[Any, ...]] = {}
    for row in tables["orders"]:
        orders.setdefault(row[0], row)
    lines = {(row[0], row[1]): row for row in tables["order_lines"]}
    status = set(tables["order_status"])
    paid = [i for i in sorted(orders) if (i, "paid") in status and (i, "cancelled") not in status]
    revenue: dict[tuple[str, str], list[int]] = {}
    amounts: dict[int, int] = {}
    for (order_id, _), row in lines.items():
        amounts[order_id] = amounts.get(order_id, 0) + row[3] * row[4]
    for order_id in paid:
        _, customer, ordered_at = orders[order_id]
        total = revenue.setdefault((ordered_at[:10], tier[customer]), [0, 0])
        total[0] += 1
        total[1] += amounts[order_id]
    shipped = {row[0] for row in data["shipments"]}
    return {
        "daily_revenue": [[day, t, *revenue[day, t]] for day, t in sorted(revenue)],
        "unshipped_paid_orders": [[i] for i in paid if i not in shipped],
    }


def shipments_csv(shipments: Rows) -> str:
    """The partner file."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS["shipments"])
    writer.writerows(shipments)
    return out.getvalue()


def read_shipments(text: str) -> Rows:
    """Rows of a partner file; a changed header or a short row is an error, never a silent load."""
    reader = csv.reader(io.StringIO(text))
    header = next(reader, [])
    if tuple(header) != COLUMNS["shipments"]:
        raise ValueError(f"partner file schema changed: {header}")
    rows = []
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f"partner file row has {len(row)} fields: {row}")
        rows.append((int(row[0]), row[1], row[2]))
    return rows


def event_lines(events: Iterable[Mapping[str, Any]]) -> Iterator[str]:
    """The event stream as JSON lines, in arrival order."""
    for event in events:
        yield json.dumps(event, sort_keys=True)


def stop_reason(measured: Mapping[str, float], limits: Mapping[str, float] = LIMITS) -> str | None:
    """Why the next size tier must not run, or ``None`` to continue."""
    if measured["free_disk_gb"] < limits["free_disk_gb"]:
        return "free disk below the guard"
    if measured["seconds"] > limits["seconds"]:
        return "run time over the budget"
    if measured["peak_rss_gb"] > limits["peak_rss_gb"]:
        return "memory headroom exhausted"
    return None
