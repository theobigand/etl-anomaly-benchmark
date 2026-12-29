"""Standalone presentations: each version is its own deck built from the shared slide sources.

One HTML file per version holds only that version's slides, numbered on their own, with images
inlined so that it opens offline from any folder. render.py ``standalone`` prints each one to PDF,
one page per slide."""

import base64
import pathlib
import re

import kit

ASSETS = pathlib.Path(__file__).resolve().parent / "assets"


def notes_md(slides, heading="Speaker notes"):
    md = [f"# {heading}\n", "Generated from the slide sources; do not edit by hand.\n"]
    for s in slides:
        head = s["title"] or s["kicker"] or s["key"]
        md.append(f"## {s['num']}  {head}  ({s['layout']}, {s['theme']}, {s['steps']} steps)\n")
        md += [p + "\n" for p in s["notes"]]
    return "\n".join(md)


def _inline(match):
    data = base64.b64encode((ASSETS / match[1]).read_bytes()).decode()
    return f'src="data:image/png;base64,{data}"'


def write(out, name, title, slides, css, js, label):
    deck = kit.Deck()
    deck.slides = [dict(s, frames=[], paths=[]) for s in slides]
    page = deck.render(css, js, label)
    page = page.replace("<title>Thesis defence</title>", f"<title>{title}</title>")
    page = re.sub(
        r'src="assets/([^"]+\.png)"',
        _inline,
        page,
    )
    out.mkdir(exist_ok=True)
    (out / f"presentation-{name}.html").write_text(page, encoding="utf-8")
    notes = notes_md(deck.slides, f"{title}: speaker notes")
    (out / f"presentation-{name}-notes.md").write_text(notes, encoding="utf-8")
