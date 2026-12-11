"""Import-boundary ratchet: assign every module to a domain and fail on a new forbidden import.

The configuration (docs/architecture/boundaries.json) lists domains as ordered regex patterns on
repository-relative paths, the domains each domain may import, and a baseline of tolerated existing
violations. The check fails on a violation outside the baseline, a module without a domain, a
module with two domains, a baseline entry that no longer occurs, and an entry without a reason and a
ticket. An entry names one importer and one imported module, so replacing a violation by another one
is a new violation. Resolved: absolute, relative and package imports, literal dynamic imports, and
bare imports across folders when the importer inserts a folder in sys.path.

Usage: python -m tools.boundaries [--root .] [--config docs/architecture/boundaries.json]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

SCAN = ("src", "contracts", "research", "verification", "experiments", "platform", "slides")
SKIP_PARTS = {"__pycache__", "tests", "node_modules"}
PATH_TRICK = re.compile(r"sys\.path\.(insert|append)")


@dataclass
class Result:
    violations: list[tuple[str, str, str, str]] = field(default_factory=list)
    unassigned: list[str] = field(default_factory=list)
    stale: list[tuple[str, str]] = field(default_factory=list)
    unjustified: list[tuple[str, str]] = field(default_factory=list)
    dynamic: list[str] = field(default_factory=list)


def modules(root: Path) -> list[str]:
    found = []
    for top in SCAN:
        for path in sorted((root / top).rglob("*.py")) if (root / top).is_dir() else []:
            rel = path.relative_to(root)
            if not SKIP_PARTS & set(rel.parts):
                found.append(rel.as_posix())
    return found


def dotted(rel: str) -> str:
    """Importable name of a module; a package's ``__init__`` is the package itself."""
    path = Path(rel).with_suffix("")
    parts = path.parts[1:] if path.parts[0] == "src" else path.parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def domain_of(rel: str, config: dict) -> str | None:
    hits = [d["name"] for d in config["domains"] if any(re.search(p, rel) for p in d["patterns"])]
    if len(hits) > 1:
        raise ValueError(f"{rel} matches several domains: {hits}")
    return hits[0] if hits else None


def _absolute(rel: str, node: ast.ImportFrom) -> str | None:
    """Dotted base of a relative ``from`` import, or None when it climbs out of the tree."""
    package = dotted(rel).split(".")
    if Path(rel).stem != "__init__":
        package = package[:-1]
    keep = len(package) - (node.level - 1)
    if keep < 0:
        return None
    return ".".join([*package[:keep], *([node.module] if node.module else [])])


def _targets(
    rel: str, tree: ast.AST, source: str, index: dict[str, str], bare: dict[str, str]
) -> tuple[set[str], int]:
    """Modules imported by ``rel`` and the number of dynamic imports that cannot be resolved."""
    found: set[str] = set()
    unresolved = 0
    path_trick = bool(PATH_TRICK.search(source))

    def add(name: str) -> bool:
        if name in index:
            found.add(index[name])
            return True
        return False

    def add_bare(name: str) -> None:
        head = name.split(".")[0]
        if head in bare:
            found.add(bare[head])

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            base = node.module if node.level == 0 else _absolute(rel, node)
            if base is None:
                continue
            for alias in node.names:
                if not (add(f"{base}.{alias.name}") or add(base)) and (
                    node.level == 0 or path_trick
                ):
                    add_bare(base)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if not add(alias.name):
                    add_bare(alias.name)
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name in {"import_module", "__import__"} and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    add(arg.value) or add_bare(arg.value)
                else:
                    unresolved += 1
    found.discard(rel)
    return found, unresolved


def _bare_names(mods: list[str], rel: str, source: str) -> dict[str, str]:
    """Names a bare ``import x`` can reach: modules of the same folder, and with a ``sys.path``
    insertion any module whose file name is unique among the scanned folders."""
    names = {Path(o).stem: o for o in mods if Path(o).parent == Path(rel).parent}
    if PATH_TRICK.search(source):
        stems: dict[str, list[str]] = {}
        for o in mods:
            if Path(o).stem != "__init__":
                stems.setdefault(Path(o).stem, []).append(o)
        names |= {k: v[0] for k, v in stems.items() if len(v) == 1 and k not in names}
    return names


def _entries(config: dict) -> dict[tuple[str, str], dict]:
    out = {}
    for item in config.get("baseline", []):
        out[(item["from"], item["to"])] = item
    return out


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
    entries = _entries(config)
    result.unjustified = sorted(
        pair for pair, e in entries.items() if not e.get("reason") or not e.get("ticket")
    )
    seen: set[tuple[str, str]] = set()
    for m in mods:
        if domains[m] is None:
            continue
        source = (root / m).read_text()
        targets, dynamic = _targets(
            m, ast.parse(source), source, index, _bare_names(mods, m, source)
        )
        if dynamic:
            result.dynamic.append(f"{m}: {dynamic}")
        for target in sorted(targets):
            a, b = domains[m], domains[target]
            if b is None or a == b or b in config["allow"][a]:
                continue
            seen.add((m, target))
            if (m, target) not in entries:
                result.violations.append((m, target, a, b))
    result.stale = sorted(set(entries) - seen)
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
    for src, dst in result.unjustified:
        print(f"baseline entry without reason or ticket: {src} -> {dst}")
    for line in result.dynamic:
        print(f"note: dynamic import not resolved: {line}")
    bad = result.violations or result.unassigned or result.stale or result.unjustified
    print("boundaries: FAIL" if bad else "boundaries: ok")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
