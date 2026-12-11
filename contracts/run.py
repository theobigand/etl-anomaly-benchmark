"""Run result contract: the fields every persisted run result carries."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

SHA256 = re.compile(r"^[0-9a-f]{64}$")
REQUIRED = ("status", "scientific", "evidence_class", "config", "config_sha256")


def validate_result(result: Mapping[str, Any]) -> list[str]:
    """Problems of a run result; an empty list means it satisfies the contract."""
    problems = [f"missing field {key!r}" for key in REQUIRED if key not in result]
    if "scientific" in result and not isinstance(result["scientific"], bool):
        problems.append("scientific must be a boolean")
    if "config" in result and not isinstance(result["config"], Mapping):
        problems.append("config must be a mapping")
    digest = result.get("config_sha256")
    if digest is not None and not (isinstance(digest, str) and SHA256.match(digest)):
        problems.append("config_sha256 must be 64 lower-case hexadecimal digits")
    if (
        result.get("scientific") is False
        and result.get("evidence_class") != "synthetic_software_validation"
    ):
        problems.append(
            "a non-scientific result must carry the synthetic_software_validation class"
        )
    return problems
