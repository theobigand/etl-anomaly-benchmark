"""End a run sealed: a SHA-256 manifest of every file plus a status record, verifiable later.

A run directory is sealed once, as ``ok`` or ``failed``; a failed run keeps all its files so the
diagnostics stay available. ``verify`` reports changed, missing and extra files against the
manifest. Nothing is moved or deleted.

Usage: python -m tools.run_seal seal RUN_DIR --status ok|failed [--reason TEXT]
       python -m tools.run_seal verify RUN_DIR
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

MANIFEST = "MANIFEST.sha256"
STATUS = "STATUS.json"
STATUSES = ("ok", "failed")


class SealError(Exception):
    pass


def _digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def _files(run: Path) -> dict[str, str]:
    """Relative path to digest for every file except the seal files themselves."""
    return {
        path.relative_to(run).as_posix(): _digest(path)
        for path in sorted(run.rglob("*"))
        if path.is_file() and path.name not in (MANIFEST, STATUS)
    }


def seal(run: Path, status: str, reason: str = "") -> None:
    if not run.is_dir():
        raise SealError(f"not a directory: {run}")
    if status not in STATUSES:
        raise SealError(f"status must be one of {STATUSES}, got {status!r}")
    if (run / MANIFEST).exists():
        raise SealError(f"already sealed: {run}")
    record = {"status": status, **({"reason": reason} if reason else {})}
    (run / STATUS).write_text(json.dumps(record, sort_keys=True) + "\n")
    lines = [f"{digest}  {name}\n" for name, digest in _files(run).items()]
    (run / MANIFEST).write_text("".join(lines))


def verify(run: Path) -> list[str]:
    """Problems found against the manifest; an empty list means the run is intact."""
    manifest = run / MANIFEST
    if not manifest.is_file():
        return ["not sealed: no manifest"]
    expected = dict(line.split("  ", 1)[::-1] for line in manifest.read_text().splitlines())
    actual = _files(run)
    problems = [f"missing: {name}" for name in expected if name not in actual]
    problems += [
        f"changed: {name}" for name in expected if name in actual and actual[name] != expected[name]
    ]
    problems += [f"extra: {name}" for name in actual if name not in expected]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    seal_cmd = sub.add_parser("seal")
    seal_cmd.add_argument("run", type=Path)
    seal_cmd.add_argument("--status", required=True)
    seal_cmd.add_argument("--reason", default="")
    sub.add_parser("verify").add_argument("run", type=Path)
    args = parser.parse_args(argv)
    if args.command == "seal":
        try:
            seal(args.run, args.status, args.reason)
        except SealError as error:
            print(error, file=sys.stderr)
            return 2
        return 0
    problems = verify(args.run)
    print("\n".join(problems) if problems else "intact")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
