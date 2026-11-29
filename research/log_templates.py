"""Template extraction for unstructured logs; structured events are parsed natively (#171).

A structured event (a JSON line with an ``event`` name, the platform's own format) is read by
``parse_structured`` and is never mined: its fields are the template. Only lines that are not
structured go to ``Miner``, a small fixed-depth prefix-tree miner in the manner of Drain (He et
al., 2017): tokens that look like numbers, hex identifiers, paths or quoted text are masked first,
lines are grouped by length and first token, and a line joins the most similar template of its
group when at least ``similarity`` of the positions agree (the others become the wildcard
``<*>``), else it starts a new template.

Train-only: ``fit`` learns templates and ``match`` never does. ``match`` returns the template or
``None`` for an unknown line and counts it, so the rate of unknown templates is tracked;
``freeze`` makes any later ``fit`` an error, which is how an evaluation enforces that test lines
were never fitted. No third-party miner is added: Drain3 (MIT) was checked on PyPI on 2026-11-29
and its last release is 0.9.11 of 2022-07-17, so a maintained, dependency-free miner of this size
is preferable. Operational logs only; no benchmark view; outside the scientific fingerprint
(ADR-0001).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

WILDCARD = "<*>"
MASKS = (
    (re.compile(r'"[^"]*"|\'[^\']*\''), "<STR>"),
    (re.compile(r"(?:[A-Za-z]:)?(?:/[\w.\-]+){2,}"), "<PATH>"),
    (re.compile(r"\b[0-9a-fA-F]{8,}\b"), "<HEX>"),
    (re.compile(r"\b\d+(?:[.:,]\d+)*[A-Za-z]{0,3}\b"), "<NUM>"),
)


def mask(line: str) -> list[str]:
    for pattern, token in MASKS:
        line = pattern.sub(token, line)
    return line.split()


def parse_structured(line: str) -> dict[str, Any] | None:
    """The fields of a structured event line, or None when the line is not one."""
    try:
        body = json.loads(line)
    except ValueError:
        return None
    if isinstance(body, dict) and isinstance(body.get("event"), str):
        return body
    return None


class FrozenError(RuntimeError):
    """``fit`` was called after ``freeze``: a template miner must not learn from test lines."""


class Miner:
    def __init__(self, similarity: float = 0.5) -> None:
        if not 0 < similarity <= 1:
            raise ValueError("similarity must be in (0, 1]")
        self.similarity = similarity
        self.groups: dict[tuple[int, str], list[list[str]]] = {}
        self.frozen = False
        self.matched = 0
        self.unknown = 0

    def freeze(self) -> None:
        self.frozen = True

    def fit(self, lines: Sequence[str]) -> Miner:
        if self.frozen:
            raise FrozenError("the miner is frozen; fit only on the training lines")
        for line in lines:
            if parse_structured(line) is not None:
                continue  # structured events are never mined
            tokens = mask(line)
            if not tokens:
                continue
            group = self.groups.setdefault((len(tokens), tokens[0]), [])
            best = self._best(group, tokens)
            if best is None:
                group.append(list(tokens))
            else:
                best[:] = [a if a == b else WILDCARD for a, b in zip(best, tokens, strict=True)]
        return self

    def _best(self, group: list[list[str]], tokens: list[str]) -> list[str] | None:
        scored = [(self._similarity(t, tokens), i) for i, t in enumerate(group)]
        if not scored:
            return None
        score, index = max(scored, key=lambda s: (s[0], -s[1]))
        return group[index] if score >= self.similarity else None

    @staticmethod
    def _similarity(template: Sequence[str], tokens: Sequence[str]) -> float:
        return sum(1 for a, b in zip(template, tokens, strict=True) if a in (b, WILDCARD)) / len(
            tokens
        )

    def templates(self) -> list[str]:
        return sorted(" ".join(t) for group in self.groups.values() for t in group)

    def match(self, line: str) -> str | None:
        """The template of a line, or None when it is unknown; never learns."""
        tokens = mask(line)
        group = self.groups.get((len(tokens), tokens[0])) if tokens else None
        best = self._best(group, tokens) if group else None
        if best is None:
            self.unknown += 1
            return None
        self.matched += 1
        return " ".join(best)

    def unknown_rate(self) -> float | None:
        seen = self.matched + self.unknown
        return self.unknown / seen if seen else None


def grouping_accuracy(truth: Sequence[str], found: Sequence[str | None]) -> float | None:
    """Share of line pairs on which truth and result agree about being the same template."""
    pairs = agree = 0
    for i in range(len(truth)):
        for j in range(i + 1, len(truth)):
            pairs += 1
            agree += (truth[i] == truth[j]) == (found[i] is not None and found[i] == found[j])
    return agree / pairs if pairs else None


def evaluate_unlabelled(lines: Sequence[str], train_fraction: float = 0.7) -> Mapping[str, Any]:
    """Fit on the first part, match the rest in order: templates, matched lines and unknown rate."""
    cut = int(len(lines) * train_fraction)
    miner = Miner().fit(lines[:cut])
    miner.freeze()
    test = lines[cut:]
    for line in test:
        if parse_structured(line) is None:
            miner.match(line)
    return {
        "train_lines": cut,
        "test_lines": len(test),
        "templates": len(miner.templates()),
        "matched": miner.matched,
        "unknown": miner.unknown,
        "unknown_rate": miner.unknown_rate(),
    }


def evaluate_files(paths: Sequence[Path], train_fraction: float = 0.7) -> dict[str, Any]:
    """Per file: the input digest, its non-blank line count and ``evaluate_unlabelled``."""
    report = {}
    for path in paths:
        raw = Path(path).read_bytes()
        lines = [x for x in raw.decode(errors="replace").splitlines() if x.strip()]
        report[str(path)] = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "lines": len(lines),
            **evaluate_unlabelled(lines, train_fraction),
        }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--train-fraction", type=float, default=0.7)
    args = parser.parse_args(argv)
    print(json.dumps(evaluate_files(args.files, args.train_fraction), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
