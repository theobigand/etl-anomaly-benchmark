# Visual review, defence deck v2 (Signal Poster)

> Dated record of the visual review of 2026-12-02 (the 44-slide deck of that date). The deck has since changed to 41 main slides and 8 backups; the current checks are `slides/qa.py` and `make verify-slides`.

Date 2026-12-02. Build: `python3 slides/build.py`, render: `python3 slides/render.py all`. Headless Chromium (Playwright shell 1228), viewport 1600 x 900, device scale 1.

## What was inspected

| Evidence | Count |
|---|---|
| Slides rendered and checked by the layout probe in final state | 44 of 44 (36 main, 8 backup) |
| Final-state PNGs opened one by one with the image viewer, first round (before fixes) | 32 slides (1 to 6, 8 to 14, 16 to 18, 20 to 31, 33 to 36), plus B1 to B8 through contact sheet |
| Final-state PNGs opened one by one after fixes | 18 slides that had been changed (5, 9, 10, 11, 12, 17, 18, 21, 25, 28, 30, 34, 35, 7, B1, B3, B4, B8), all 44 again through contact sheets |
| Intermediate animation states captured (step 0 or first group, middle, final) | 98 screenshots over 33 animated slides, 6 contact sheets (`steps-sheet-1..6.png`), 5 opened in full, the sixth (slides 13, 35, 36) as a thumbnail |
| PDF pages | 63 (44 final-state pages plus 19 sequence frames), thumbnail contact sheet inspected for duplicates and hidden states |
| axe-core 4.14.1 (wcag2a, wcag2aa, wcag21aa, wcag22aa, best-practice) | 44 slides plus the toolbar: 0 violations after two fixes |
| Console errors, failed requests, missing assets | 0 in live, reduced-motion and print loads |

## Defects found and fixed (about 45 individual findings)

First automated probe: 17 of 44 slides with findings; second probe after the first fix round: 5; third: 0. The fixes by class:

- Titles wrapping to two lines and colliding with the content below (about 15): titles shortened or content moved down.
- Text clipped at the right margin or running beyond the stage (8): wrapped with a character-count helper, anchors changed.
- Content running into the footer (9): diagrams recompressed to the 236 to 840 px band.
- Filled pills with dark text on dark blue on paper slides (every filled pill on the paper theme): text colour now comes from the theme (`--onfill`).
- SVG hatch fills not rendering where the CSS `.k{fill:none}` rule overrode the attribute (3 slides): inline style.
- Labels overlapping marks or each other (about 10): cohort labels, early-warning label, cluster label, gate caption, dot-field labels.
- Operator names overflowing their columns (slide 13): wrapped per name.
- Grafana crop showing the wrong region (slide 25): re-computed from the source pixel coordinates.
- Toolbar landmark and accessible-name issues from axe: fixed.
- Slides opened empty at step 0: a slide with steps now opens at step 1.
- PDF text layer carrying hidden steps of sequence frames: hidden elements are `visibility:hidden` in print.

## Composition inventory (sequence review)

Themes in main order: blue, blue, ink, paper, paper, blue, sun, paper, blue, paper, ink, blue, paper, ink, sun, paper, blue, paper, sun, ink, blue, ink, blue, paper, paper, ink, paper, blue, ink, paper, ink, paper, blue, ink, paper, sun. Longest same-surface run is 2. Layout families (see `inventory.tsv`) include venn, stage diagram, ruled rows, two-plane diagram, grid with readouts, dot field, glyph columns, stacked bar, partition animation, columns of chips, lens, matrix, two-panel chart, hierarchy, layer bands, flow animation, signal flow, incident animation, step grid, screenshot, three timelines, cluster animation, timeline animation, bubble matrix, bars with waffle, grouped lists, readout bars, lifecycle, statement with chain. Section dividers (sun) mark the three parts; backup is a fourth sun divider.

## Interaction tests (qa_motion.mjs)

Next, back, replay, reset, revisit: the visibility signature after forward, back, forward equals the forward signature; going back from slide n+1 lands on the final state of slide n; X resets to the first group; R replays from step 0 and advances by itself; Home, End, PageUp, PageDown; hash `#12.3` and `hashchange`; `G 7` and `G b3`; N opens notes with text; O opens an overview of 44 items and a click opens the slide; the toolbar Next and Reset buttons; fullscreen request returned true in headless Chromium; reduced-motion emulation shows the final state with zero-duration transitions; print mode leaves no hidden initial state and no transient layer on final pages. Frame times during a replay of the heaviest slide: 16.7 ms average, 18 ms maximum, no frame above 50 ms.

## Remaining weaknesses

1. Step 1 of every animated slide plays on arrival, so there is no way to show a slide empty. This is deliberate; the title and the first group enter together.
2. Futura, Avenir Next and Menlo are macOS system fonts. The PDF embeds them; the HTML needs them installed.
3. The palette fails the dataviz lightness-band check (light hues on dark); contrast and colour-vision separation pass, shapes and labels carry identity (DECISION-2.md).
4. The Grafana dashboard is only legible through the enlarged crop beside it; the full render is shown for provenance.
5. Slide 13 (42 mechanisms) is dense at 20 px; it is a reference slide and could move to backup if time is short.
6. Not done: VoiceOver pass, 200 percent browser zoom, pa11y, a run in Safari or desktop Chrome (only the headless shell was used), a real projector test, a timed rehearsal with the notes panel.
7. The sequence frames in the PDF follow the final page of their slide rather than preceding it.
