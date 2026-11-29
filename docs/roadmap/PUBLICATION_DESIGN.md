# Publication Visual & Editorial Identity (`paper/` and `slides/`)

Date: 2026-11-29. Applies to both the reconstructed academic manuscript (`paper/main.tex`, `paper/make_figures.py`, `paper/main.pdf`) and the reconstructed oral defense presentation (`slides/deck_*.py`, `slides/deck.css`, `slides/thesis_progress.html`, `slides/thesis_progress.pdf`).

## 1. Two Candidate Directions Evaluated

| Criterion | Direction 1: Dark Telemetry Console | Direction 2 (Selected): Scientific Monograph & Systems Atlas |
|---|---|---|
| Ground & contrast | Deep obsidian `#0F172A` with neon cyan/amber accents | Warm archival ivory `#FAF8F5` slide canvas, crisp white `#FFFFFF` IEEE print ground, deep charcoal ink `#18181B` (`> 14:1` WCAG AAA contrast) |
| Accent strategy | Multi-hue neon highlights | Single restrained focal accent: muted terracotta `#B45309` (warm focal callouts) paired with mineral slate `#334155` structural chrome and Okabe-Ito/Cividis colorblind-safe data series |
| Academic fit | Feels like a vendor monitoring pitch deck; clashes with IEEE two-column print manuscript | Bridges IEEE monograph rigor with modern systems architecture diagrams; prints cleanly on paper and projects legibly in bright rooms |
| Cognitive load | High visual contrast fatigue across 30+ slides | Calm editorial whitespace (`>= 30%` breathing room), clear typographic hierarchy, scannable tabular numerals |

**Decision:** Adopt **Direction 2 (Scientific Monograph & Systems Atlas)** across both the academic paper and the oral defense presentation.

## 2. Shared Visual System

* **Color tokens:**
  - Slide canvas: `#FAF8F5` (warm ivory); quiet structural card tint: `#F2EFE9`; crisp hairline rule: `#D6D3CD`; deep ink: `#18181B`; secondary ink: `#475569`; mineral slate structural accent: `#334155`; focal terracotta accent: `#B45309`.
  - Deep contrast section dividers (used sparingly for act breaks): `#1C2430` midnight slate with `#FAF8F5` ink and `#E89B4C` warm ochre rule.
  - Data series: Okabe-Ito qualitative palette (`#0072B2`, `#D55E00`, `#009E73`, `#CC79A7`, `#E69F00`, `#56B4E9`, `#000000`, `#8C8C8C`) and `Cividis` perceptual heatmap ramp (WCAG `>= 4.5:1` verified on every cell).
* **Typography & hierarchy:**
  - Paper (`paper/main.tex`): IEEEtran two-column (`10pt` Times/serif body, `booktabs` tables, TrueType embedded vector PDFs with `pdf.fonttype = 42`, zero bitmapped charts).
  - Presentation (`slides/deck.css`): Clean neo-grotesque display headings (`38-46px` slide headlines, `20-22px` body, `15-16px` captions/metadata/badges, tabular numerals `font-variant-numeric: tabular-nums`, strict `>= 14px` word floor and `>= 13px` numeral floor enforced across all 7 Chromium font-fallback configurations).
* **Honest Evidence-Status Badges (mandatory across slides & paper tables):**
  Every empirical claim, figure, and slide carries an explicit evidence-tier label so historical scientific results, frozen readiness counts, live local engineering demonstrations, and synthetic AIOps evaluations are never conflated:
  1. `Historical Benchmark` (archived pre-freeze detector experiments on the 3 worked datasets, 152-table pool, and controlled synthetic studies)
  2. `Frozen Readiness` (Dataset Registry v2 counts, 235 groups, 0 executed, owner/review gates)
  3. `Live Synthetic Stack` (11-step Docker observability scenario, genuine Grafana 13.3.2 screenshots, DuckDB/Spark timings)
  4. `Exploratory Synthetic AIOps` (v1 14-incident baseline & v2 960-episode Corpus v2 NLP and multimodal fusion evaluations)
  5. `Software Governance` (FAST/FAULTS/DEEP/L1-L4 mutation evidence; bounded software verification, never proof of scientific validity)

## 3. Shared Single Source of Truth

All shared quantitative counts across the paper, slides, and portfolio case study are computed from committed evidence JSONs via `research/publication_facts.py` and `research/kpi_catalog.py`. Continuous maintenance rules are codified in `docs/thesis-remediation/GOVERNANCE_DOR_DOD.md` Section 6.
