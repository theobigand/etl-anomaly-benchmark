"""Archive evidence directories to another device and verify every archived byte.

    python tools/backup_evidence.py --root THESIS_DIR --dest DEVICE_DIRECTORY [--only DIR ...]
    python tools/backup_evidence.py --root THESIS_DIR --dest DEVICE_DIRECTORY --verify ARCHIVE

Each directory becomes one new ``tar.zst`` stream, split into parts small enough for FAT32, so
names, symlinks and case survive on any filesystem. Nothing is overwritten or deleted: every run
writes new files. Verification reads the parts back from the destination, hashes every member,
compares it with the source, checks every ``MANIFEST*.sha256`` of the directory against the
archived bytes and exits non-zero on any difference.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
from collections.abc import Iterable
from pathlib import Path

DIRECTORIES = (
    "scientific-artifacts",
    "scientific-archive-2026-12-11",
    "etl-anomaly-benchmark/data",
)
IGNORED = {".DS_Store"}
PART_BYTES = 2 * 1024**3
CHUNK = 4 * 1024 * 1024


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


def write_archive(root: Path, name: str, dest: Path, stamp: str) -> list[Path]:
    """Stream ``root/name`` into numbered parts under ``dest``."""
    stem = f"{name.replace('/', '__')}-{stamp}.tar.zst"
    tar = subprocess.Popen(
        ["tar", "-C", str(root), "-cf", "-", name],
        stdout=subprocess.PIPE,
        env={**os.environ, "COPYFILE_DISABLE": "1"},
    )
    zstd = subprocess.Popen(
        ["zstd", "-q", "-3", "-T0", "-c"], stdin=tar.stdout, stdout=subprocess.PIPE
    )
    parts: list[Path] = []
    room = 0
    handle = None
    while chunk := zstd.stdout.read(CHUNK):
        while chunk:
            if not room:
                if handle:
                    handle.close()
                parts.append(dest / f"{stem}.part{len(parts):03d}")
                handle = parts[-1].open("xb")
                room = PART_BYTES
            handle.write(chunk[:room])
            written = min(room, len(chunk))
            room, chunk = room - written, chunk[written:]
    if handle:
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()
    if tar.wait() or zstd.wait():
        raise RuntimeError(
            f"archiving {name} failed (tar {tar.returncode}, zstd {zstd.returncode})"
        )
    return parts


class _Parts(io.RawIOBase):
    """The parts read back as one stream, with a digest of each."""

    def __init__(self, parts: Iterable[Path]):
        self.queue = list(parts)
        self.digests: dict[str, str] = {}
        self.handle = None

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        while True:
            if self.handle is None:
                if not self.queue:
                    return 0
                self.path = self.queue.pop(0)
                self.handle, self.hash = self.path.open("rb"), hashlib.sha256()
            data = self.handle.read(len(buffer))
            if data:
                self.hash.update(data)
                buffer[: len(data)] = data
                return len(data)
            self.handle.close()
            self.handle = None
            self.digests[self.path.name] = self.hash.hexdigest()


def read_archive(parts: list[Path], name: str) -> tuple[dict[str, str], dict[str, str], dict]:
    """Members of the archive (relative to ``name``), manifest texts and part digests."""
    source = _Parts(parts)
    zstd = subprocess.Popen(["zstd", "-q", "-dc"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def feed() -> None:
        try:
            while chunk := source.read(CHUNK):
                zstd.stdin.write(chunk)
        finally:
            zstd.stdin.close()

    import threading

    feeder = threading.Thread(target=feed)
    feeder.start()
    found: dict[str, str] = {}
    texts: dict[str, str] = {}
    with tarfile.open(fileobj=zstd.stdout, mode="r|") as archive:
        for member in archive:
            key = os.path.relpath(member.name, name)
            if member.issym():
                found[key] = f"link:{member.linkname}"
            elif member.islnk():
                found[key] = found[os.path.relpath(member.linkname, name)]
            elif member.isfile():
                handle = archive.extractfile(member)
                digest = hashlib.sha256()
                keep = [] if "/" not in key and key.startswith("MANIFEST") else None
                while chunk := handle.read(CHUNK):
                    digest.update(chunk)
                    if keep is not None:
                        keep.append(chunk)
                found[key] = "sha256:" + digest.hexdigest()
                if keep is not None:
                    texts[key] = b"".join(keep).decode()
    zstd.stdout.read()
    feeder.join()
    if zstd.wait():
        raise RuntimeError("the archive does not decompress")
    return found, texts, source.digests


def check(want: dict[str, str], found: dict[str, str], texts: dict[str, str]) -> dict:
    manifests = {}
    listed: set[str] = set()
    for manifest, text in sorted(texts.items()):
        if not manifest.endswith(".sha256"):
            continue
        ok = True
        for line in text.splitlines():
            digest, _, path = line.partition("  ")
            path = path.removeprefix("./")
            listed.add(path)
            ok = ok and found.get(path) == f"sha256:{digest}"
        manifests[manifest] = ok
    return {
        "files": sum(v.startswith("sha256:") for v in want.values()),
        "symlinks": sum(v.startswith("link:") for v in want.values()),
        "mismatched": sorted(k for k, v in want.items() if found.get(k) != v),
        "manifests": manifests,
        "files_in_no_manifest": sum(
            v.startswith("sha256:") and k not in listed for k, v in want.items()
        ),
    }


def verify(root: Path, name: str, parts: list[Path]) -> dict:
    found, texts, digests = read_archive(parts, name)
    report = check(entries(root / name), found, texts)
    report["parts"] = {
        p.name: {"bytes": p.stat().st_size, "sha256": digests[p.name]} for p in parts
    }
    report["source_bytes"] = sum(
        p.stat().st_size
        for p in (root / name).rglob("*")
        if p.is_file() and not p.is_symlink() and p.name not in IGNORED
    )
    return report


def failed(report: dict) -> bool:
    return bool(report["mismatched"]) or not all(report["manifests"].values())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--only", nargs="*", default=list(DIRECTORIES))
    parser.add_argument("--verify", help="file name stem of an existing archive: verify only")
    args = parser.parse_args(argv)
    args.dest.mkdir(parents=True, exist_ok=True)
    if args.dest.stat().st_dev == args.root.stat().st_dev:
        print("refused: the destination is on the same volume as the source", file=sys.stderr)
        return 2
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H%M%SZ")
    bad = []
    for name in args.only:
        if args.verify:
            parts = sorted(args.dest.glob(f"{args.verify}.part*"))
        else:
            parts = write_archive(args.root, name, args.dest, stamp)
        os.sync()
        report = verify(args.root, name, parts)
        record = args.dest / f"RECORD-{name.replace('/', '__')}-{stamp}.json"
        record.write_text(json.dumps({"directory": name, "verified_at": stamp, **report}, indent=1))
        print(
            f"{name}: {report['files']} files, {report['symlinks']} links, "
            f"{report['source_bytes']} bytes in {len(report['parts'])} parts of "
            f"{sum(p['bytes'] for p in report['parts'].values())} bytes, "
            f"{len(report['mismatched'])} mismatched, manifests "
            f"{sum(report['manifests'].values())}/{len(report['manifests'])}, "
            f"{report['files_in_no_manifest']} files in no manifest",
            flush=True,
        )
        if failed(report):
            bad.append(name)
    print("FAILED: " + ", ".join(bad) if bad else "VERIFIED")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
