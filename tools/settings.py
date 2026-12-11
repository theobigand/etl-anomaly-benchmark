"""Layered platform and tooling settings (config/): defaults, environment file, environment.

Scientific protocol parameters are not settings; see config/README.md.

Usage: python -m tools.settings [--env NAME] [--root .]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from contracts.resources import ResourceBudget

SECRET_NAME = re.compile(r"pass(word)?|secret|token|api_?key|credential", re.IGNORECASE)
SCHEMA: dict[str, dict[str, type]] = {
    "resources": {
        "min_free_disk_gb": float,
        "min_available_ram_gb": float,
        "max_workers": int,
        "worker_memory_gb": float,
        "scratch_budget_gb": float,
    },
    "scratch": {"dir": str, "keep_on_success": bool, "keep_on_failure": bool},
    "platform": {"compose_profiles": list},
    "logging": {"level": str},
}


@dataclass(frozen=True)
class Settings:
    environment: str
    resources: ResourceBudget
    scratch_dir: str
    keep_scratch_on_success: bool
    keep_scratch_on_failure: bool
    compose_profiles: tuple[str, ...]
    log_level: str


def _merge(base: dict[str, Any], layer: dict[str, Any], origin: str) -> None:
    for section, values in layer.items():
        if section not in SCHEMA:
            raise ValueError(f"{origin}: unknown section {section!r}")
        for key, value in values.items():
            if SECRET_NAME.search(key):
                raise ValueError(
                    f"{origin}: {section}.{key} looks like a secret; use the environment"
                )
            if key not in SCHEMA[section]:
                raise ValueError(f"{origin}: unknown key {section}.{key}")
            base.setdefault(section, {})[key] = value


def _coerce(section: str, key: str, value: Any) -> Any:
    kind = SCHEMA[section][key]
    if kind is bool and isinstance(value, str):
        if value.lower() not in {"true", "false", "1", "0"}:
            raise ValueError(f"{section}.{key}: {value!r} is not a boolean")
        return value.lower() in {"true", "1"}
    if kind is list and isinstance(value, str):
        return [part for part in value.split(",") if part]
    try:
        return kind(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{section}.{key}: {value!r} is not {kind.__name__}") from error


def load(root: Path, environment: str | None = None, env: dict[str, str] | None = None) -> Settings:
    env = dict(os.environ) if env is None else env
    name = environment or env.get("ETLB_ENV", "local")
    merged: dict[str, Any] = {}
    for path in (root / "config/defaults.toml", root / f"config/environments/{name}.toml"):
        if not path.is_file():
            raise FileNotFoundError(f"missing configuration file {path}")
        _merge(merged, tomllib.loads(path.read_text()), path.as_posix())
    overrides: dict[str, Any] = {}
    for var, value in env.items():
        if var.startswith("ETLB_") and "__" in var:
            section, _, key = var[5:].lower().partition("__")
            overrides.setdefault(section, {})[key] = value
    _merge(merged, overrides, "environment")
    flat = {s: {k: _coerce(s, k, v) for k, v in values.items()} for s, values in merged.items()}
    res, scratch = flat["resources"], flat["scratch"]
    return Settings(
        environment=name,
        resources=ResourceBudget(**res),
        scratch_dir=scratch["dir"],
        keep_scratch_on_success=scratch["keep_on_success"],
        keep_scratch_on_failure=scratch["keep_on_failure"],
        compose_profiles=tuple(flat["platform"]["compose_profiles"]),
        log_level=flat["logging"]["level"],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env")
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    print(json.dumps(asdict(load(args.root, args.env)), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
