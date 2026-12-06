# Manuscript

The thesis manuscript (IEEEtran conference class, Letter paper, 19 pages) is a version-controlled deliverable of this
repository. Tracking it is not a release: nothing here is deployed, given a DOI or submitted anywhere.

## Build

```bash
PYTHON=~/miniconda3/envs/etl-benchmark/bin/python paper/build.sh    # or: make paper
```

`build.sh` regenerates `build/facts.tex` (about 290 macros), `build/tables.tex` and the vector figures in `figures/` from the
archived evidence, then runs `latexmk -pdf` and copies `main.pdf` next to the sources. `PAPER_BUILD` redirects the generated
facts and tables (the tests use it to read the manuscript without touching tracked files).

Dependencies: the project environment (`environment.yml`: numpy, pandas, matplotlib, scikit-learn), `latexmk` with a TeX Live
that provides `XCharter`, `tgheros`, `zi4` (Inconsolata), `newtxmath`, `microtype`, `booktabs`, `multirow`, `supertabular`,
`tikz` and `cite`. The generators read `research/publication_facts.py`, `verification/evidence/` and the checked-in
remediation evidence; they need no network.

## Layout

| Path | Role |
|---|---|
| `main.tex`, `preamble.tex`, `sections/*.tex`, `IEEEtran.cls` | manuscript sources |
| `refs.bib` | bibliography (every entry is cited and has a verification record in `verification/references.md`) |
| `gen/facts.py` | writes the macros (`\nGroups`, `\bSources`, ...) from `research/publication_facts.py`, the dataset-registry ledgers and the study evidence |
| `gen/tables.py`, `gen/figs.py` | table bodies and figures, drawn from the same evidence |
| `figures/` | generated vector figures, `arch.tex` and `partition.tex` (TikZ), one archived PNG |
| `build/` | generated facts, tables and the LaTeX build tree (not hand-edited) |
| `main.pdf` | the built manuscript |
| `make_e1_e3_figure.py`, `measure_neural_times.py` | helper scripts of earlier figures and measurements |

Numbers in the text are macros, so a number can change only by changing its source. Tests (`tests/test_manuscript_claims.py`,
`tests/test_publication_tables.py`, `tests/test_claims_provenance.py`) read the manuscript with the macros expanded
(`tests/manuscript_text.py`).

## Editorial decisions

- ESILV imposes no template in the repository, so IEEEtran is kept. Design direction "Ledger": XCharter text, TeX Gyre Heros
  labels, Inconsolata identifiers, one oxblood accent (`#8c2f24`), hatch plus the word "pending" for open items.
- Seven registry categories (C1, C2a, C2b, C3, C4, C5, C6) carry 246 participations; three C4 participations are registered under P-TAB.
- The repository registers contrast families F1 to F5 and batch hypotheses B1 to B4 without directions; the manuscript reports them in that form.
- The batch plumbing pilot has 6 result files; the manuscript reports 6, from the data.
- Archived development results (synthetic generators, 152-table pool, typed injection) are scope-labelled in prose and captions.
- Holm's 1979 paper is named but not cited: Crossref has no DOI and the publisher page could not be fetched.
- matplotlib figures use `pdf.fonttype 3` because the TeX Gyre Heros OTF files make Type 42 invalid.

## Not verified

- Statements taken from repository prose that no generator checks (for example the qualitative operating-point wording).
- References were reused from the checked bibliography; no DOI was re-fetched in the last pass.
- Figure text is TeX Gyre Heros; IEEE PDF eXpress compliance was not rechecked.

## Archived hand-written manuscript

`paper/legacy/` holds the earlier hand-written manuscript, its bibliography and the figures that the evidence manifest hash-pins. It is not built and is not the authoritative manuscript; it stays so that `verification/evidence/manifest.json`, `research/paper_tables.py` and their tests keep verifying the exact archived bytes.
