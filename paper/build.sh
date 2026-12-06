#!/usr/bin/env bash
# Rebuild the manuscript from the archived evidence. Fail fast; nothing here touches git or the network.
# PYTHON selects the interpreter (default: python3 on PATH). Requires latexmk and the fonts named in preamble.tex.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
mkdir -p build
(cd gen && "$PY" facts.py && "$PY" tables.py && "$PY" figs.py)
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
cp build/main.pdf main.pdf
