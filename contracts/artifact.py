"""Artifact record: what a run produced, identified by content."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ArtifactRecord:
    """One produced file: relative path, SHA-256, size in bytes and kind (score, log, manifest)."""

    path: str
    sha256: str
    bytes: int
    kind: str = "file"

    def verify(self, root: Path) -> bool:
        target = root / self.path
        return target.is_file() and describe(target, root, self.kind) == self


def describe(path: Path, root: Path, kind: str = "file") -> ArtifactRecord:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return ArtifactRecord(
        path.relative_to(root).as_posix(), digest.hexdigest(), path.stat().st_size, kind
    )
