# Accessibility audit record: local defence deck and Explorer route (2026-12-04)

Scope: the local interactive deck (28 slides), its display inside the local Explorer Publications route, and the 12 Explorer pages (default light theme, 1440x900). Images and renders are kept privately and are not part of this record.

## Performed (automated, Chromium headless 1228, 1920x1080)
| Check | Method | Result |
|---|---|---|
| WCAG 2 A/AA and 2.2 AA rules | axe-core on each of the 28 slides, state with all steps visible | 0 violations on the final build (three runs of the final build were stable after two contrast fixes) |
| Text contrast | axe plus computed ratios of the palette | teal and rust text colours darkened where a 22 px label fell under 4.5:1 |
| Keyboard | real key presses: every one of 128 slide/step states reached with ArrowRight, overview with O and Escape | pass, with and without reduced motion |
| Focus and announcements | active element is the current slide after navigation; polite live region announces "Slide n of 28: title" | pass after a timing fix (focus was lost under reduced motion) |
| Reduced motion | `prefers-reduced-motion: reduce` | transitions disabled, all steps shown, content complete |
| Static export | PDF of 28 pages, every step visible | pass (page count equals slide count) |
| Minimum text size | computed font size over all text nodes | 18 px on a 1920 px canvas (source lines and tags) |
| Explorer pages | axe-core (WCAG 2 A/AA, 2.2 AA) on the 12 navigable routes: overview, learn, architecture, technologies, datasets, pipeline, experiments, three labs, results, publications | 0 violations |
| Explorer route | deck opened through `/publications` in the sandboxed frame; fonts load under the strict CSP; keyboard steps advance; resizing keeps the whole slide visible | pass, no console errors |

## Not performed
- Explorer dark theme and narrow (mobile) widths: not audited.
- Safari, Firefox and any other browser: not tested (no WebKit build available to the automation).
- VoiceOver and any screen-reader session: not performed; only semantic checks by axe and the live region.
- Physical projector test: not performed. Only a 1920x1080 render was inspected.
- Human accessibility review: not performed.
- Colour-vision simulation: status is carried by label, texture and position, but no simulation was run.
- Charts are SVG with a text label and role="img"; their alternative text is a one-line summary, not a data table.

## Consequence for #260
The automated audit criterion has an evidence record. The issue stays open for browser, screen-reader and projector verification by a person.

## Addendum (2026-12-04, later): the audited deck was replaced

The owner preferred the previous 44-slide deck (36 main slides, 8 backup slides). It was restored and rebuilt from current registry facts, so the rows above that mention 28 slides, 128 slide/step states and a 28-page PDF describe the superseded alternative direction, not the active deck.

Checks run on the active deck (Chromium headless 1228, 1600x900):

| Check | Result |
|---|---|
| axe-core 4.14.1, WCAG 2.x A/AA plus best practice, all 44 slides | 0 violations |
| Layout script (overlap, clipping, text under 16 px, text outside margins, missing images, console errors) | 0 findings on 44 slides |
| Motion and keyboard script (navigation, overview, go-to, notes, reduced motion, print, frame time) | all checks pass; reduced motion shows the final state at once with no transitions; print gives 63 pages with every final page showing all steps; frame time averages 16.7 ms |
| Explorer route | loads in the sandboxed frame; six ArrowRight presses advance from slide 1 to slide 3 step 2; no console errors or failed requests |

Not performed for the active deck: an exhaustive enumeration of every slide/step state by key press, Safari, VoiceOver, a physical projector and human review. #260 stays open for these.
