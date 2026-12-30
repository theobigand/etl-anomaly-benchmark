#!/usr/bin/env python3
"""Authoritative build of the defence deck: python3 slides/build.py  ->  slides/deck.html (+ notes.md, inventory.tsv).

``--check`` builds into a temporary directory and fails when the committed deck, notes or inventory differ.

Facts come from research/publication_facts.py via data.py. That module needs numpy; when the interpreter lacks it the
build re-runs itself with the project uv environment (.venv). No network, no external assets."""
import os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
try:
    import numpy  # noqa: F401
except ModuleNotFoundError:
    py = ROOT / ".venv/bin/python"
    if py.exists() and os.environ.get("DECK_REEXEC") != "1":
        sys.exit(subprocess.call([str(py), __file__, *sys.argv[1:]], env={**os.environ, "DECK_REEXEC": "1"}))
    sys.exit("numpy missing and no project environment found")

CHECK = "--check" in sys.argv
OUT = pathlib.Path(tempfile.mkdtemp(prefix="deck-check-")) if CHECK else HERE
os.environ["DECK_OUT"] = str(OUT)

sys.path.insert(0, str(HERE))
import data as d  # noqa: E402
import kit  # noqa: E402
import slides_a, slides_b, slides_c, slides_d, slides_x, slides_progress  # noqa: E402
import standalone  # noqa: E402

deck = kit.Deck()
slides_a.build(deck, d)
slides_b.build(deck, d)
slides_c.build(deck, d)
# exploratory programme slides are authored last, then placed right after the unit executor slide
n_before = len(deck.slides)
slides_x.build(deck, d)
new = deck.slides[n_before:]
del deck.slides[n_before:]
at = next(i for i, s in enumerate(deck.slides) if s["key"] == "executor") + 1
deck.slides[at:at] = new
n_before = len(deck.slides)
places = slides_d.build(deck, d)
new = deck.slides[n_before:]
del deck.slides[n_before:]
for slide in new:
    at = next(i for i, s in enumerate(deck.slides) if s["key"] == places[slide["key"]]) + 1
    deck.slides.insert(at, slide)
# Shorter oral paths: open deck.html?path=<name>; next and previous stay on these slides, G still reaches every slide.
BRIEF = ["title", "silent", "rq", "design", "generator", "ranking", "etl-faults", "rqanswers", "limits", "conclusion"]
CORE = BRIEF + ["protocols", "hybrid", "arch", "gap", "fitscore", "inference", "status", "reference", "detectability"]
STANDARD = CORE + ["faults", "contrib", "detectors", "visibility", "dataflow", "executor",
                   "program", "fusion1", "recalibration", "isolated-cost", "natural"]
by_key = {s["key"]: s for s in deck.slides}
for name, keys in (("brief", BRIEF), ("core", CORE), ("standard", STANDARD)):
    for key in keys:
        by_key[key].setdefault("paths", []).append(name)
css = ((HERE / "engine/tokens.css").read_text() + (HERE / "engine/engine.css").read_text())
js = (HERE / "engine/engine.js").read_text()
label = "ESILV M2 Data and AI · Thesis defence"
(OUT / "deck.html").write_text(deck.render(css, js, label), encoding="utf-8")
tsv = ["num\tkey\ttheme\tlayout\tsteps\tframes\tsection\ttitle"]
for s in deck.slides:
    tsv.append("\t".join(map(str, [s["num"], s["key"], s["theme"], s["layout"], s["steps"], ",".join(map(str, s["frames"])), s["section"], s["title"] or ""])))
(OUT / "notes.md").write_text(standalone.notes_md(deck.slides), encoding="utf-8")
(OUT / "inventory.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
# The same slides as separate presentations; the short ones keep their slide budgets (10, 19, 30).
# The ten-minute version is the progress report, with its own slides and notes.
standalone.write(OUT / "presentations", "10min", "Thesis progress report, 10 minutes", slides_progress.build(by_key, d),
                 css, js, "ESILV M2 Data and AI · Thesis progress")
for name, title, keys in (("20min", "Thesis defence, 20 minutes", CORE),
                          ("30min", "Thesis defence, 30 minutes", STANDARD), ("full", "Thesis defence, full", list(by_key))):
    chosen = [s for s in deck.slides if s["key"] in keys]
    standalone.write(OUT / "presentations", name, title, chosen, css, js, label)
print(f"deck.html: {len(deck.slides)} slides ({sum(1 for s in deck.slides if not s['backup'])} main, {sum(1 for s in deck.slides if s['backup'])} backup); animated: {sum(1 for s in deck.slides if s['steps'])}")
if CHECK:
    stale = [n for n in ("deck.html", "notes.md", "inventory.tsv", "facts.json") if (OUT / n).read_bytes() != (HERE / n).read_bytes()]
    if stale:
        sys.exit(f"stale committed files (run python3 slides/build.py): {', '.join(stale)}")
    print("committed deck, notes, inventory and facts match the generator")
