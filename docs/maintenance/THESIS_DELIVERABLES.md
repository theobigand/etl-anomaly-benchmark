# Thesis deliverables: build, maintenance and storage

How to build the manuscript and the presentation decks. Both are working versions that change with the research
(`../roadmap/RESEARCH_ROADMAP.md`).

## What is tracked

| Deliverable | Location | Tracked | Built result | Command |
|---|---|---|---|---|
| Manuscript (IEEEtran) | `paper/` | yes: sources, generators, figures, bibliography, `main.pdf` | `paper/main.pdf` | `make paper` (`paper/build.sh`) |
| Defence deck (main slides and backups) | `slides/` | yes: sources, engine, QA scripts, `deck.html`, `deck.pdf`, notes, inventory | `slides/deck.html`, `slides/deck.pdf` | `make slides` |

Rendered images and contact sheets are regenerated outputs and are not tracked.

## Build from a clean checkout

1. Environment: `make env` and `source .venv/bin/activate` (or the locked install in `verification/runner/install_locked.sh`), then
   use that interpreter for every Python command. The manuscript needs `latexmk` with TeX Live packages `XCharter`, `tgheros`,
   `zi4`, `newtxmath`, `microtype`, `booktabs`, `multirow`, `supertabular`, `tikz`, `cite`.
2. Manuscript: `PYTHON=<python> paper/build.sh`. It regenerates the macros, tables and figures from the archived evidence,
   then runs `latexmk` (`paper/README.md`).
3. Deck: `python slides/build.py` regenerates `deck.html`, `notes.md`, `inventory.tsv` and `facts.json`; `python slides/render.py pdf`
   writes `deck.pdf`; `python slides/qa.py` runs the layout, motion and axe-core checks (Node, Playwright 1.62, axe-core 4.14.1,
   a Chromium found by `render.py`) (`slides/README.md`).

## Where the numbers come from

The manuscript and the deck read the same facts: `research/publication_facts.py`, the dataset-registry ledgers in
`verification/evidence/dataset_registry_v2/`, the coverage matrix `verification/evidence/coverage/group_coverage_matrix_2026-12-06.json`,
the study reports in `verification/studies/` with their analysis JSON, the operational-performance evidence and
`verification/claims.json`. No number is typed into a section when a generated macro exists; a changed fact changes the
deliverables only by regeneration.

After any content change (datasets, protocols, detectors, architecture, results, metrics, limitations):

1. regenerate the manuscript (`make paper`) and the deck (`make slides`);
2. run the checks below and look at the rendered pages and slides.

## Checks

| Check | Command |
|---|---|
| Lint and format | `ruff check .` and `ruff format --check .` (the deliverable generators in `paper/gen` and `slides` are excluded and checked by their builds) |
| Manuscript claims, tables, bibliography | `pytest tests/test_manuscript_claims.py tests/test_publication_tables.py tests/test_claims_provenance.py` |
| Deck against its generator, content, rendered QA | `make verify-slides` (also the `slides` CI job) |
| Fast profile, faults, types, tools | `make verify-fast`, `make verify-faults`, `make verify-types`, `make verify-tools` |
| Focused mutation of a changed governed module | `make mutation-focus MODULE=research.<module>` on a case-sensitive volume, recorded under `docs/thesis-remediation/evidence/focused-<module>-<date>/` and bound to the source hash (`verification/mutation_risk_policy.json`) |

Re-measure mutation only for modules whose source changed.

## Scientific artifacts and scratch

- Raw experiment outputs, attempt logs, scores and ground truth live in the durable store `Master Thesis Bootcamp/scientific-artifacts/`,
  outside the repository, with `MANIFEST.sha256` (`bash ../scientific-artifacts/make-manifest.sh verify`, expected
  `manifest verified: 17296 files`) and, for the exploratory study E4, `MANIFEST-e4.sha256` (`bash ../scientific-artifacts/make-manifest-e4.sh verify`,
  expected `e4 manifest verified:    34202 files`). `make-manifest.sh` and its manifest must stay unchanged: the manifest hashes the script.
- Tests and mutation runs use bounded scratch (`TMPDIR` under the job directory), never copy `experiments/results`,
  `verification/evidence` or datasets, and keep at least 20 GB free before expensive runs.
- Do not remove a worktree, branch or scratch directory before confirming that every gitignored result is in the store.
