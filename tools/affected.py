"""Select the tests a change can affect, from the domain map of docs/architecture/boundaries.json.

A changed module marks its domain and every domain allowed to import it. A test is selected when
it imports a module of a marked domain, or when no project module can be resolved from its
imports. A change to shared configuration, tooling or an unassigned file selects everything, so
the selection is conservative: it can run too much, not too little. The full gate still runs at
milestones; this is a development and hosted-job accelerator, not evidence of coverage.

Usage: python -m tools.affected [--base origin/main] [--head HEAD] [--run] [--list]
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from pathlib import Path

from tools import boundaries

TEST_ROOTS = ("tests", "research/tests", "slides/tests")
EVERYTHING = ("pyproject.toml", "Makefile", "config/", "environment.yml", "tools/", "conftest.py")


def dependents(config: dict, domains: set[str]) -> set[str]:
    """The domains plus every domain whose allowed imports include one of them."""
    allow = config["allow"]
    return set(domains) | {d for d, allowed in allow.items() if set(allowed) & domains}


def imported_domains(path: Path, names: dict[str, set[str]]) -> set[str]:
    """Domains of the project modules a test imports (dotted, bare or string-literal name)."""
    tree = ast.parse(path.read_text())
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            candidates = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            candidates = [node.module, *(f"{node.module}.{a.name}" for a in node.names)]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            candidates = [node.value]  # import_module("package.module") and similar literals
        else:
            continue
        for name in candidates:
            found |= names.get(name, set())
    return found


def name_map(root: Path, config: dict) -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = {}
    for rel in boundaries.modules(root):
        domain = boundaries.domain_of(rel, config)
        if domain is None:
            continue
        for name in {boundaries.dotted(rel), Path(rel).stem}:
            mapping.setdefault(name, set()).add(domain)
    return mapping


def names_file(test: Path, data: list[str]) -> bool:
    """Whether the test text spells a changed data file: its path or its last two components."""
    text = test.read_text()
    return any("/".join(Path(rel).parts[-2:]) in text for rel in data)


def select(root: Path, config: dict, changed: list[str]) -> tuple[bool, list[str], set[str]]:
    """(everything, tests, affected domains) for the changed repository-relative paths."""
    marked: set[str] = set()
    for rel in changed:
        if rel.startswith(EVERYTHING):
            return True, [], set()
        if rel.endswith(".py") and "/tests/" not in f"/{rel}" and not rel.startswith("tests/"):
            domain = boundaries.domain_of(rel, config)
            if domain is None:
                return True, [], set()
            marked.add(domain)
    data = [rel for rel in changed if not rel.endswith(".py")]
    for module in boundaries.modules(root):  # a source module that reads the file is changed too
        domain = boundaries.domain_of(module, config)
        if domain and names_file(root / module, data):
            marked.add(domain)
    affected = dependents(config, marked)
    names = name_map(root, config)
    tests = []
    for top in TEST_ROOTS:
        for path in sorted((root / top).rglob("test_*.py")) if (root / top).is_dir() else []:
            rel = path.relative_to(root).as_posix()
            domains = imported_domains(path, names)
            if rel in changed or not domains or domains & affected or names_file(path, data):
                tests.append(rel)
    return False, tests, affected


def changed_files(root: Path, base: str, head: str = "HEAD") -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        cwd=root, capture_output=True, text=True, check=True,
    )  # fmt: skip
    return [line for line in out.stdout.splitlines() if line]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD", help="revision holding the change")
    parser.add_argument("--run", action="store_true", help="run the selected tests with pytest")
    parser.add_argument("--list", action="store_true", help="print the selected tests")
    args = parser.parse_args(argv)
    root = Path.cwd()
    config = json.loads((root / "docs/architecture/boundaries.json").read_text())
    everything, tests, affected = select(root, config, changed_files(root, args.base, args.head))
    if everything:
        print("affected: everything (shared configuration, tooling or an unassigned file changed)")
        command = [sys.executable, "-m", "pytest", "-q"]
    else:
        print(f"affected domains: {', '.join(sorted(affected)) or 'none'}; {len(tests)} test files")
        command = [sys.executable, "-m", "pytest", "-q", *tests]
    if args.list:
        print("\n".join(tests))
    if args.run and (everything or tests):
        return subprocess.run(command, cwd=root, check=False).returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
