"""The manuscript as text with its generated macros expanded, for tests that check what it says.

``paper/main.tex`` pulls its figures and numbers from macros written by ``paper/gen`` from the
archived evidence. A test that quotes the manuscript therefore needs those macros resolved. The
generators run once per session into a temporary directory (``PAPER_BUILD``), so no tracked or
ignored file is touched.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
_NEW = re.compile(r"\\newcommand\{\\(\w+)\}\{(.*?)\}\n", re.S)


def _generator_env(build: str) -> dict[str, str]:
    """Environment of the generators. They are not the unit under test: under the mutation
    engine's statistics run the trampolines of the imported modules would look for the engine
    configuration in the generators' working directory, which has none."""
    env = {**os.environ, "PAPER_BUILD": build, "PYTHONHASHSEED": "0"}
    env.pop("MUTANT_UNDER_TEST", None)
    return env


@lru_cache(maxsize=1)
def _generated() -> dict[str, str]:
    with tempfile.TemporaryDirectory() as build:
        env = _generator_env(build)
        for script in ("facts.py", "tables.py"):
            subprocess.run(
                [sys.executable, script], cwd=PAPER / "gen", env=env, check=True,
                capture_output=True,
            )  # fmt: skip
        macros: dict[str, str] = {}
        for name in ("facts.tex", "tables.tex"):
            text = (Path(build) / name).read_text()
            for key, value in _NEW.findall(text + "\n"):
                macros[key] = value.removesuffix("%").removesuffix("\\xspace")
        return macros


def _expand(text: str, macros: dict[str, str]) -> str:
    for _ in range(3):  # macros may contain macros
        text = re.sub(
            r"\\([A-Za-z]+)(?:\{\})?",
            lambda m: macros.get(m.group(1), m.group(0)),
            text,
        )
    return text


@lru_cache(maxsize=1)
def manuscript() -> str:
    """main.tex with every \\input resolved and every generated macro expanded."""
    text = (PAPER / "main.tex").read_text()
    for _ in range(3):
        text = re.sub(
            r"\\input\{([^}]+)\}",
            lambda m: (
                (PAPER / (m.group(1) + ("" if m.group(1).endswith(".tex") else ".tex"))).read_text()
                if (PAPER / m.group(1)).with_suffix(".tex").exists()
                and not m.group(1).startswith("build/")
                else ""
            ),
            text,
        )
    text = re.sub(r"(?<!\\)%[^\n]*", "", text)  # LaTeX comments are not part of the manuscript
    return _expand(text, _generated())
