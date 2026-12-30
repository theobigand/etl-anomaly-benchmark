# Defence deck

The thesis defence deck (cobalt identity, main slides followed by backups numbered `B1` onwards). It is a version-controlled
deliverable of this repository. Tracking it is not a release: nothing here is deployed, hosted, given a DOI or published
elsewhere, and the deck adds no analytics. No runtime network access: one HTML file, inline CSS and JS, one local PNG,
system fonts.

## Commands

```bash
python3 slides/build.py            # deck.html, notes.md, inventory.tsv, facts.json
python3 slides/build.py --check    # fail when the committed files differ from the generator
python3 slides/render.py pdf       # deck.pdf (final state of every slide plus sequence frames)
python3 slides/render.py all       # also png/ (one 1600x900 PNG per slide) and contact-N.png (ImageMagick montage)
python3 slides/qa.py               # layout, motion and axe-core QA (Node, Playwright, axe-core)
make slides                        # build and render the PDF
make verify-slides                 # --check, content tests, then the QA in Chromium (never skipped)
```

`build.py` needs numpy through `research/publication_facts.py`; run it from the project environment (`make env`, then `source .venv/bin/activate`). Chromium is the Playwright headless shell, found by `render.py find_chrome()` (`CHROME` overrides it). The QA needs Node with the global npm packages `playwright` (1.62) and `axe-core` (4.14.1). Rendered PNGs, contact sheets and step screenshots are regenerated outputs and are not tracked.

## Sources

| File | Role |
|---|---|
| `build.py` | assembles the deck, writes notes and inventory |
| `data.py` | all numbers, derived from `research/publication_facts.py`, the ledger and the KPI catalog (nothing mutable is typed in slides); writes `facts.json` |
| `kit.py` | authoring helpers (steps, shapes, pills, tracks) and the page template |
| `slides_a.py` | slides 1 to 18: problem, questions, corpus, design, detectors, evaluation |
| `slides_b.py` | slides 19 to 36: platform, evidence, executor, status, limitations, conclusion |
| `slides_c.py` | backup slides B1 to B8 |
| `slides_d.py` | injection protocol, generator sensitivity and isolated cost, each placed after a named slide |
| `engine/engine.css`, `engine/engine.js` | theme tokens and the presenter engine (no library) |
| `qa.py`, `qa_layout.mjs`, `qa_motion.mjs`, `qa_axe.mjs` | rendered QA: geometry probe, navigation and motion, accessibility |
| `art/` | recall-matrix and precision-recall data read by the historical `site/` export (`research/site_export.py`); not used by the deck |

## Controls

| Key | Action |
|---|---|
| Right, Down, Space, Enter | next step, or next slide at the last step |
| Left, Up, Backspace | previous step, or previous slide at its final state |
| PageDown, PageUp | next slide, previous slide |
| Home, End | first slide, last slide |
| R | replay the slide from step 0 (steps advance by themselves) |
| X | reset the slide to its first group |
| G | go to a slide number (`12`, or `b3` for a backup slide) |
| O | overview grid (click or Enter opens a slide, Escape closes) |
| N | speaker notes panel |
| F | fullscreen |
| ? | help |
| URL `#12` or `#12.3` | open slide 12 (at step 3) |

The ten-minute presentation (`presentations/presentation-10min`) is the thesis progress report, built from
`slides_progress.py`; the 20- and 30-minute versions are still the defence talk. Shorter oral paths: open `deck.html?path=brief` (10 slides, about 10 minutes), `?path=core` (19, 15 to 20 minutes) or `?path=standard`
(30, about 30 minutes); minutes are estimated from the speaker notes at 130 to 150 words a minute, not rehearsed. Next and previous
stay on the path; `G`, Home, End and the overview still reach every slide, so the rest serves as reference for questions.
The lists are in `build.py`.

A toolbar with the same functions appears on mouse movement and on keyboard focus.

Behaviour. State is a pure function of (slide, step), so backward navigation, replay and hash links are deterministic. A slide with steps opens at step 1 (its first group enters on arrival); steps 2 and up are presenter-controlled. Going back at step 1 leaves the slide. `prefers-reduced-motion: reduce` (or `?static`) shows every slide in its final state with no transitions and moves slide to slide.

## Step vocabulary (authoring)

`data-s=k` appears at step k, `data-u=k` disappears at step k (transient layer, absent from the final state), `data-tr="k:x,y;..."` moves an element between positions, `data-hl`, `data-txt`. Entrance kinds: rise, left, right, pop, gy, gx, draw, fade. Durations 300 to 600 ms, ease-out, nothing moves without a presenter step except the entrance of step 1.

## PDF

`?print` shows the final state of every slide (no hidden initial state, transient layers removed, hidden elements `visibility:hidden` so they are absent from the text layer) and appends supplementary frames for sequences that one state cannot convey (`frames` argument in the slide source), labelled "Sequence frame: step k of n" at the bottom. the 57 slides produce 76 pages. Fonts are embedded.

## Limits

Fonts (Futura, Avenir Next, Menlo) are macOS system fonts: the PDF embeds them and is portable, the HTML is not. The stylesheet lists Liberation Sans, DejaVu Sans and DejaVu Sans Mono as fallbacks, so the HTML builds and renders on Linux, but with different metrics: the committed `deck.pdf` is the macOS rendering, and the layout, motion and axe QA has only been run on macOS. A Linux run of `make verify-slides` is the open portability check. The Grafana screenshot (`assets/`) is the only raster. Mutable facts are read at build time; rebuild after any evidence change.
