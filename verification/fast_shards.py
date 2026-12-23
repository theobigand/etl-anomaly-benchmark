"""Split the FAST test run into shards and refuse to merge an incomplete one.

Shards partition the test *files* below the test roots. Each shard lets pytest
collect from its configured ``testpaths`` and ignores the other shards' files, so
``collect_ignore`` and every other collection rule apply as in the unsharded run
(naming files on the command line would bypass them). ``check`` accepts the set
only when every shard of the plan is present for this commit, ran exactly its
planned files and passed. Only then are the JUnit reports joined; coverage is
combined and gated by ``make verify-fast-merge`` with the same steps as the
unsharded run.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOTS = ("tests", "research/tests", "slides/tests")
WEIGHTS = "verification/fast_shard_weights.json"
DEFAULT_WEIGHT = 1


def test_files(root: Path) -> list[str]:
    """Every file named like a test below the test roots, repository-relative."""
    return sorted(
        {
            path.relative_to(root).as_posix()
            for top in TEST_ROOTS
            for pattern in ("test_*.py", "*_test.py")
            for path in (root / top).rglob(pattern)
        }
    )


def plan(files: list[str], weights: dict[str, int], count: int) -> list[list[str]]:
    """Balance the files over ``count`` shards, placing the longest first.

    Weights are estimated seconds. They only affect balance: every file is placed
    whether or not it has a weight.
    """
    if count < 1:
        raise ValueError("shard count must be a positive integer")

    def weight(name: str) -> int:
        return weights.get(name, DEFAULT_WEIGHT)

    shards: list[list[str]] = [[] for _ in range(count)]
    totals = [0] * count
    for name in sorted(files, key=lambda item: (-weight(item), item)):
        target = totals.index(min(totals))
        shards[target].append(name)
        totals[target] += weight(name)
    return [sorted(shard) for shard in shards]


def planned(root: Path, count: int) -> list[list[str]]:
    return plan(test_files(root), json.loads((root / WEIGHTS).read_text()), count)


def ignored(root: Path, index: int, count: int) -> list[str]:
    """The pytest options that leave one shard's files to be collected."""
    other = [name for i, files in enumerate(planned(root, count)) if i != index for name in files]
    return [f"--ignore={name}" for name in sorted(other)]


def revision(root: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def shard_directory(directory: Path, index: int) -> Path:
    return directory / f"fast-shard-{index}"


def record(directory: Path, index: int, count: int, status: int, root: Path) -> None:
    """Write what this shard ran and how it ended, whether it passed or not."""
    target = shard_directory(directory, index)
    target.mkdir(parents=True, exist_ok=True)
    manifest = {
        "revision": revision(root),
        "index": index,
        "count": count,
        "files": planned(root, count)[index],
        "exit_status": status,
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def check(directory: Path, count: int, root: Path) -> list[str]:
    """Why these shard results do not add up to one complete, passing run."""
    expected, head, problems = planned(root, count), revision(root), []
    wanted_directories = {shard_directory(directory, index) for index in range(count)}
    problems += [
        f"{extra.name}: is not a shard of this plan"
        for extra in sorted(directory.glob("fast-shard-*"))
        if extra not in wanted_directories
    ]
    for index, files in enumerate(expected):
        target, name = shard_directory(directory, index), f"shard {index}"
        try:
            manifest = json.loads((target / "manifest.json").read_text())
        except (OSError, ValueError) as exc:
            problems.append(f"{name}: no readable manifest ({type(exc).__name__})")
            continue
        wanted = {"revision": head, "index": index, "count": count, "files": files}
        problems += [
            f"{name}: {key} does not match this commit and plan"
            for key, value in wanted.items()
            if manifest.get(key) != value
        ]
        if manifest.get("exit_status") != 0:
            problems.append(f"{name}: tests did not pass (exit {manifest.get('exit_status')})")
        problems += [
            f"{name}: {artifact} is missing"
            for artifact in ("junit.xml", "coverage.data")
            if not (target / artifact).is_file()
        ]
    return problems


def merge_junit(directory: Path, count: int, output: Path) -> int:
    """One report holding every shard's suites; returns the number of tests in it."""
    merged = ElementTree.Element("testsuites")
    for index in range(count):
        report = ElementTree.parse(shard_directory(directory, index) / "junit.xml").getroot()
        merged.extend([report] if report.tag == "testsuite" else report.findall("testsuite"))
    output.parent.mkdir(parents=True, exist_ok=True)
    ElementTree.ElementTree(merged).write(output, encoding="utf-8", xml_declaration=True)
    return sum(int(suite.get("tests", "0")) for suite in merged)


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("ignored")
    listing.add_argument("--index", type=int, required=True)
    writing = commands.add_parser("record")
    writing.add_argument("--index", type=int, required=True)
    writing.add_argument("--status", type=int, required=True)
    writing.add_argument("--directory", type=Path, required=True)
    joining = commands.add_parser("check")
    joining.add_argument("--directory", type=Path, required=True)
    joining.add_argument("--junit", type=Path, required=True)
    for command in (listing, writing, joining):
        command.add_argument("--count", type=int, required=True)
    args = parser.parse_args(argv)
    if args.command != "check" and not 0 <= args.index < args.count:
        parser.error("index must lie in [0, count)")
    if args.command == "ignored":
        print(" ".join(ignored(root, args.index, args.count)))
    elif args.command == "record":
        record(args.directory, args.index, args.count, args.status, root)
    else:
        problems = check(args.directory, args.count, root)
        if problems:
            print("INCOMPLETE: no coverage or evidence is produced from a partial run")
            print("\n".join(problems))
            return 1
        total = merge_junit(args.directory, args.count, args.junit)
        print(f"all {args.count} shards passed on this commit: {total} tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
