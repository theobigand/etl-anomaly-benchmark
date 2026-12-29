#!/usr/bin/env python3
"""Render deck.html with headless Chrome (local only).  python3 slides/render.py [png|pdf|sheet|standalone|all] [slide numbers]
png: one 1600x900 PNG per slide (final state) in png/ ; pdf: deck.pdf with the final state of every slide plus selected
sequence frames ; sheet: contact sheets (ImageMagick montage) ;
standalone: presentations/presentation-*.pdf from the files build.py and build_tech.py write ; all: png + sheet + pdf."""
import pathlib, subprocess, sys, shutil

HERE = pathlib.Path(__file__).resolve().parent
import os, shutil

CHROME_NAMES = ["chrome-headless-shell", "chromium", "chromium-browser", "google-chrome", "chrome"]
PLAYWRIGHT_CACHES = ["~/Library/Caches/ms-playwright", "~/.cache/ms-playwright"]


def find_chrome():
    """CHROME, then a Playwright headless shell, then a Chromium on PATH."""
    explicit = os.environ.get("CHROME") or os.environ.get("CH")
    if explicit and pathlib.Path(explicit).expanduser().exists():
        return str(pathlib.Path(explicit).expanduser())
    for cache in PLAYWRIGHT_CACHES:
        base = pathlib.Path(cache).expanduser()
        hits = sorted(base.glob("chromium_headless_shell-*/*/chrome-headless-shell")) if base.exists() else []
        if hits:
            return str(hits[-1])
    return next((found for found in map(shutil.which, CHROME_NAMES) if found), None)


CH = find_chrome()
assert CH, "no chrome"
DECK = pathlib.Path(os.environ.get("DECK_DIR", HERE)).resolve()  # DECK_DIR=slides/tech renders the companion
URI = (DECK / "deck.html").as_uri()
PNG = DECK / "png"


def chrome(*args):
    subprocess.run([CH, "--headless", "--disable-gpu", "--hide-scrollbars", "--no-sandbox", *args], check=True, capture_output=True, timeout=180)


def n_slides():
    return sum(1 for _ in open(DECK / "inventory.tsv")) - 1


def label(i):
    for k, line in enumerate(open(DECK / "inventory.tsv")):
        if k == i:
            return line.split("\t")[0]


def png(which):
    PNG.mkdir(exist_ok=True)
    for f in PNG.glob("slide-*.png"):
        if not which or True:
            pass
    for i in which:
        chrome("--window-size=1600,900", "--force-device-scale-factor=1", "--virtual-time-budget=1500", f"--screenshot={PNG / f'slide-{i:02d}.png'}", f"{URI}?s={i}&static")


def pdf():
    chrome("--virtual-time-budget=6000", "--no-pdf-header-footer", f"--print-to-pdf={DECK / 'deck.pdf'}", f"{URI}?print")


def standalone():
    """One PDF per standalone presentation, one page per slide."""
    for page in sorted((HERE / "presentations").glob("presentation-*.html")):
        chrome("--virtual-time-budget=6000", "--no-pdf-header-footer", f"--print-to-pdf={page.with_suffix('.pdf')}", f"{page.as_uri()}?print")


def sheet():
    files = sorted(PNG.glob("slide-*.png"))
    for part, chunk in enumerate([files[i:i + 12] for i in range(0, len(files), 12)], 1):
        subprocess.run(["montage", *map(str, chunk), "-tile", "4x", "-geometry", "480x270+6+6", "-background", "#222", str(DECK / f"contact-{part}.png")], check=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    which = [int(a) for a in sys.argv[2:]] or list(range(1, n_slides() + 1))
    if mode in ("png", "all"):
        png(which)
    if mode in ("sheet", "all"):
        sheet()
    if mode in ("pdf", "all"):
        pdf()
    if mode == "standalone":
        standalone()
