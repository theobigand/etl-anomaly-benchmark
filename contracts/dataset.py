"""Dataset record: identity, content hash and licence of an acquired source."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class DatasetRecord:
    id: str
    sha256: str
    licence: str
    url: str = ""
    curator: str = ""
    rows: int | None = None
    columns: int | None = None
    time_ordered: bool | None = None

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("a dataset record needs an id")
        if not SHA256.match(self.sha256):
            raise ValueError(f"{self.id}: sha256 must be 64 lower-case hexadecimal digits")
        if not self.licence.strip():
            raise ValueError(f"{self.id}: the licence must be recorded")
        for name in ("rows", "columns"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"{self.id}: {name} cannot be negative")

    @classmethod
    def from_mapping(cls, entry: Mapping[str, Any]) -> DatasetRecord:
        return cls(
            id=str(entry.get("id", "")),
            sha256=str(entry.get("sha256", "")),
            licence=str(entry.get("licence", "")),
            url=str(entry.get("url", "")),
            curator=str(entry.get("curator", "")),
            rows=entry.get("rows"),
            columns=entry.get("columns"),
            time_ordered=entry.get("time_ordered"),
        )
