# Publication Design System: Swiss Systems and Distill Monograph

Status: visual and editorial system of 2026-11-30 (#259, #260). Superseded for the manuscript ("Ledger" direction) and the defence deck (cobalt identity) by the version-controlled `paper/` and `slides/` of 2026-12-06 (`docs/maintenance/THESIS_DELIVERABLES.md`); the earlier site is not deployed. The text below is kept as the record of that design system. Supersedes and
completely discards the earlier "Scientific Monograph & Systems Atlas" system (dark-slate
headers, terracotta highlights, repeated colored `.badge` status pills, and repetitive 3-card
boxed grids).

## 1. Editorial thesis and visual reset

All three public-facing deliverables share one coherent visual grammar while respecting their
native media:

1. **Academic paper (`paper/main.tex`, `paper/main.pdf`)**: IEEEtran two-column research paper
   with Nature/Tufte vector figures (`pdf.fonttype = 42`), clean `booktabs` tables, and `T427`
   evidence-qualified wording.
2. **Oral defense presentation (`slides/thesis_progress.html`, `slides/thesis_progress.pdf`)**:
   32-slide Swiss Systems Monograph deck (`26 main + 6 backup`), zero colored `.badge` pills,
   zero repetitive 3-card box templates, asymmetric 12-column grid variety, genuine Grafana
   13.3.2 screenshots, and oral speaker notes.
3. **Interactive thesis explorer website (`site/`, local only)**: Distill/Swiss reading and
   exploration shell in React 19 + TypeScript + Vite with canonical light and dark modes, 10
   routes covering all 12 functional areas plus an 11-step guided walkthrough, and WCAG 2.2 AA
   conformance.

Every surface presents the current thesis as one integrated research and engineering project,
never as a chronological repository log. Engineering readiness (`235/235` provenance groups
technically executable, `245/246` structural dry runs passing, `37/37` relational views
verified) is stated cleanly apart from scientific authorization (`0/235` scientifically approved, `47/235` pass the `temporal_batch`
dry run, `0/235` executed under the active freeze) without status-badge clutter.

## 2. Rendered design comparison and selection rationale

Two genuinely distinct directions were rendered side by side across paper, slide, and website
surfaces and evaluated against the 15 visual and functional quality gates:

| Criterion | Direction A: Swiss Systems and Distill Monograph (Selected) | Direction B: Drafting Blueprint and Dense Ledger (Rejected) |
| --- | --- | --- |
| Primary light ground | Warm mineral paper `#FBFBF9` (slides) / `#F7F6F2` (web) | Cool blueprint `#F1F5F9` |
| Deep / dark ground | Editorial ink `#111315` (5 divider/cover/close slides) / `#121518` (web dark) | Deep navy `#0F172A` with 2px cyan borders |
| Accent discipline | Prussian blue `#1D4ED8` / `#1B4D7E` (structure) + Vermilion `#C2410C` (faults) | High-chroma cyan `#0369A1` / `#38BDF8` |
| Typography | Serif display (`Instrument Serif` / `Georgia`) + Grotesk (`IBM Plex Sans` / `Avenir Next`) + Mono (`IBM Plex Mono`) | Uppercase monospace headers + monospace body |
| Data-ink ratio | High: despined axes, direct labels, hairline rules, generous whitespace | Low: 2px cell boxes and dashed dividers compete with data |
| Projection & mobile fit | High contrast in lit rooms and clean single-column reflow at 390px | Heavy borders crowd 390px viewports and telemetry frames |

**Decision:** Direction A (**Swiss Systems and Distill Monograph**) is adopted across paper,
slides, and website.

## 3. Reference provenance

- **Distill.pub** editorial layout, interactive essay ergonomics, margin explanations, and clear
  figure captions.
- **Nature Portfolio** figure preparation rules: vector PDFs with TrueType fonts, despined
  top/right axes, color-blind-safe Okabe-Ito and `Cividis` encodings, direct curve labels.
- **Josef Muller-Brockmann** Swiss typographic grid: asymmetric column rhythm, crisp hairline
  dividers, disciplined whitespace.
- **Edward Tufte** data-ink discipline: eliminate chartjunk, decorative boxes, and redundant
  status pills so empirical evidence carries visual dominance.

## 4. Canonical design tokens

| Token | Light mode (Paper / Slides / Web) | Dark mode (Web / Dark dividers) | Semantic role |
| --- | --- | --- | --- |
| `--bg-canvas` | `#FBFBF9` (slides) / `#F7F6F2` (web) | `#111315` (slides) / `#121518` (web) | Primary reading canvas |
| `--bg-surface` | `#F2F0EA` | `#1A1F26` | Subtle inset bands, table headers |
| `--ink-primary` | `#111315` | `#ECEAE4` | Headings and primary prose |
| `--ink-muted` | `#4B5563` | `#9CA3AF` | Running kickers, captions, axis ticks |
| `--rule-hair` | `#D8D5CE` | `#28303B` | 1px structural rules and table dividers |
| `--accent-primary` | `#1D4ED8` (slides) / `#1B4D7E` (web) | `#6BA3D6` | Structural highlight, active state, primary series |
| `--accent-fault` | `#C2410C` | `#EA580C` | Fault signal, alert, negative finding, freeze gate |
| `--accent-verified` | `#0F766E` | `#2DD4BF` | Verified pass, healthy operational state |

Perceptual matrix scale: `Cividis` with WCAG AA (`>= 4.5:1`) computed foreground text color on
every cell. Categorical multi-detector plots: Okabe-Ito palette (`#000000`, `#E69F00`,
`#56B4E9`, `#009E73`, `#D55E00`, `#0072B2`, `#CC79A7`, `#6B7280`) paired with distinct line
styles (`-`, `--`, `:`).

## 5. Single source of truth and synchronization

All numeric claims across paper, slides, case study, and website derive from committed evidence
through:

- `research/publication_facts.py` (consolidated facts loader)
- `research/paper_tables.py` (exact archived benchmark LaTeX tables)
- `research/site_export.py` (public-safe sanitized JSON and media exporter for `site/public/`)
- `paper/make_figures.py` (deterministic TrueType vector PDF figures)
- `slides/build_deck.py` (deterministic 32-slide HTML + composition inventory builder)

No raw dataset views, held-out outcomes, local paths, or secrets enter any publication or web
export.
