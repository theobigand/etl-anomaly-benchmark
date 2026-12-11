"""Import-boundary ratchet: assign every module to a domain and fail on a new forbidden import.

The configuration (docs/architecture/boundaries.json) lists domains as ordered regex patterns on
repository-relative paths, the domains each domain may import, and a baseline of tolerated existing
violations. A violation outside the baseline, a module without a domain, a module with two domains
or a baseline entry that no longer occurs makes the check fail, so the baseline can only shrink.

Usage: python -m tools.boundaries [--root .] [--config docs/architecture/boundaries.json]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

SCAN = ("src", "contracts", "research", "verification", "experiments")
SKIP_PARTS = {"__pycache__", "tests", "node_modules"}


@dataclass
class Result:
    violations: list[tuple[str, str, str, str]] = field(default_factory=list)
    unassigned: list[str] = field(default_factory=list)
    stale: list[tuple[str, str]] = field(default_factory=list)


def modules(root: Path) -> list[str]:
    found = []
    for top in SCAN:
        for path in sorted((root / top).rglob("*.py")) if (root / top).is_dir() else []:
            rel = path.relative_to(root)
            if SKIP_PARTS & set(rel.parts) or path.name == "__init__.py":
                continue
            found.append(rel.as_posix())
    return found


def dotted(rel: str) -> str:
    parts = Path(rel).with_suffix("").parts
    return ".".join(parts[1:] if parts[0] == "src" else parts)


def domain_of(rel: str, config: dict) -> str | None:
    hits = [d["name"] for d in config["domains"] if any(re.search(p, rel) for p in d["patterns"])]
    if len(hits) > 1:
        raise ValueError(f"{rel} matches several domains: {hits}")
    return hits[0] if hits else None


def _targets(rel: str, tree: ast.AST, index: dict[str, str], siblings: dict[str, str]) -> set[str]:
    found: set[str] = set()

    def add(name: str) -> bool:
        if name in index:
            found.add(index[name])
            return True
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for alias in node.names:
                resolved = add(f"{node.module}.{alias.name}") or add(node.module)
                if not resolved and node.module in siblings:
                    found.add(siblings[node.module])
        elif isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                if not add(name) and name in siblings:
                    found.add(siblings[name])
    found.discard(rel)
    return found


def check(root: Path, config: dict) -> Result:
    mods = modules(root)
    index = {dotted(m): m for m in mods}
    result = Result()
    domains = {}
    for m in mods:
        d = domain_of(m, config)
        if d is None:
            result.unassigned.append(m)
        domains[m] = d
    baseline = {tuple(pair) for pair in config.get("baseline", [])}
    seen: set[tuple[str, str]] = set()
    for m in mods:
        if domains[m] is None:
            continue
        folder = str(Path(m).parent)
        siblings = {Path(o).stem: o for o in mods if str(Path(o).parent) == folder}
        tree = ast.parse((root / m).read_text())
        for target in sorted(_targets(m, tree, index, siblings)):
            a, b = domains[m], domains[target]
            if b is None or a == b or b in config["allow"][a]:
                continue
            seen.add((m, target))
            if (m, target) not in baseline:
                result.violations.append((m, target, a, b))
    result.stale = sorted(baseline - seen)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--config", type=Path, default=Path("docs/architecture/boundaries.json"))
    args = parser.parse_args(argv)
    result = check(args.root, json.loads((args.root / args.config).read_text()))
    for src, dst, a, b in result.violations:
        print(f"violation: {src} ({a}) imports {dst} ({b})")
    for m in result.unassigned:
        print(f"unassigned: {m}")
    for src, dst in result.stale:
        print(f"stale baseline entry: {src} -> {dst}")
    bad = result.violations or result.unassigned or result.stale
    print("boundaries: FAIL" if bad else "boundaries: ok")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
