"""Copy the evidence directories to another volume and verify every copied byte.

    python tools/backup_evidence.py --root THESIS_DIR --dest MOUNTED_VOLUME [--verify-only]

Additive: nothing is deleted at the destination, and a file that changed at the source keeps its
earlier copy under ``superseded/<time>``. The check reads source and copy in full, compares the
symlink targets, runs every ``MANIFEST*.sha256`` found in the copy, and exits non-zero on any
difference. ``BACKUP_RECORD.json`` at the destination records the result.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

DIRECTORIES = (
    "scientific-artifacts",
    "scientific-archive-2026-12-11",
    "etl-anomaly-benchmark/data",
)
IGNORED = {".DS_Store"}


def entries(root: Path) -> dict[str, str]:
    """Relative path -> ``sha256:<digest>`` for a file, ``link:<target>`` for a symlink."""
    out = {}
    for base, folders, files in os.walk(root):
        for name in [*folders, *files]:
            path = Path(base) / name
            key = str(path.relative_to(root))
            if path.is_symlink():
                out[key] = f"link:{os.readlink(path)}"
            elif path.is_file() and name not in IGNORED:
                with path.open("rb") as handle:
                    out[key] = "sha256:" + hashlib.file_digest(handle, "sha256").hexdigest()
    return out


def manifests(copy: Path) -> dict[str, bool]:
    """Every manifest at the top of a copied directory, checked against the copied files."""
    return {
        path.name: subprocess.run(
            ["shasum", "-a", "256", "-c", "--quiet", path.name],
            cwd=copy,
            capture_output=True,
            check=False,
        ).returncode
        == 0
        for path in sorted(copy.glob("MANIFEST*.sha256"))
    }


def covered(copy: Path) -> set[str]:
    names = set()
    for manifest in copy.glob("MANIFEST*.sha256"):
        for line in manifest.read_text().splitlines():
            if "  " in line:
                names.add(line.split("  ", 1)[1].removeprefix("./"))
    return names


def verify(source: Path, copy: Path) -> dict:
    """Compare one directory; files present only in the copy are kept and not a failure."""
    want, got = entries(source), entries(copy)
    wrong = sorted(k for k, v in want.items() if got.get(k) != v)
    files = [k for k, v in want.items() if v.startswith("sha256:")]
    listed = covered(copy)
    return {
        "files": len(files),
        "symlinks": len(want) - len(files),
        "bytes": sum((source / k).stat().st_size for k in files),
        "mismatched": wrong,
        "manifests": manifests(copy),
        "files_in_no_manifest": sum(k not in listed for k in files),
    }


def copy_tree(source: Path, copy: Path, superseded: Path) -> None:
    copy.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["rsync", "-a", "--backup", f"--backup-dir={superseded}", f"{source}/", f"{copy}/"],
        check=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--only", nargs="*", default=list(DIRECTORIES))
    args = parser.parse_args(argv)
    if args.dest.stat().st_dev == args.root.stat().st_dev:
        print("refused: the destination is on the same volume as the source", file=sys.stderr)
        return 2
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H%M%SZ")
    report = {"verified_at": stamp, "directories": {}}
    for name in args.only:
        source, copy = args.root / name, args.dest / name
        if not args.verify_only:
            copy_tree(source, copy, args.dest / "superseded" / stamp / name)
        report["directories"][name] = verify(source, copy)
    failed = [
        name
        for name, found in report["directories"].items()
        if found["mismatched"] or not all(found["manifests"].values())
    ]
    report["failed"] = failed
    (args.dest / "BACKUP_RECORD.json").write_text(json.dumps(report, indent=1) + "\n")
    for name, found in report["directories"].items():
        print(
            f"{name}: {found['files']} files, {found['symlinks']} links, {found['bytes']} bytes, "
            f"{len(found['mismatched'])} mismatched, manifests "
            f"{sum(found['manifests'].values())}/{len(found['manifests'])}, "
            f"{found['files_in_no_manifest']} files in no manifest"
        )
    print("FAILED: " + ", ".join(failed) if failed else "VERIFIED")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
