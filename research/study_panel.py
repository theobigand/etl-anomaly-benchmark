"""Freeze the group panel and exposure ledger of a scoped study (never confirmatory)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import protocol_engine as pe


def freeze(
    directory: Path, *, study: str, purpose: str, groups: list[str], rule: str, seed: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Write ``panel.json`` and ``exposure_ledger.json``; the registry binds them by digest."""
    if purpose not in pe.SCOPABLE_PURPOSES:
        raise ValueError(
            f"purpose {purpose!r} cannot be frozen here (confirmatory is never scoped)"
        )
    if not groups:
        raise ValueError("no groups to freeze")
    body = {
        "study": study,
        "purpose": purpose,
        "groups": sorted(set(groups)),
        "selection_rule": rule,
        "seed": seed,
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    panel = {**body, "panel_sha256": digest}
    ledger = {
        "study": study,
        "purpose": purpose,
        "panel_sha256": digest,
        "exposed_groups": body["groups"],
        "rule": "exposed at launch regardless of run outcome (D-02, D-08)",
    }
    directory.mkdir(parents=True, exist_ok=True)
    targets = {"panel.json": panel, "exposure_ledger.json": ledger}
    for name in targets:
        if (directory / name).exists():
            raise FileExistsError(directory / name)
    for name, record in targets.items():
        (directory / name).write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return panel, ledger
