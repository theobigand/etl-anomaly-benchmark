# Thesis deliverables: build, maintenance and storage

Last updated 2026-12-06. This page covers the manuscript, the defence deck and the local Thesis Explorer. Scientific
status and decisions live in `docs/thesis-remediation/` and `docs/roadmap/`; this page does not restate them.

## What is tracked

| Deliverable | Location | Tracked | Built result | Command |
|---|---|---|---|---|
| Manuscript (IEEEtran, 19 pages) | `paper/` | yes: sources, generators, figures, bibliography, `main.pdf` | `paper/main.pdf` | `make paper` (`paper/build.sh`) |
| Defence deck (cobalt, 41 main slides and 8 backups) | `slides/` | yes: sources, engine, QA scripts, `deck.html`, `deck.pdf`, notes, inventory | `slides/deck.html`, `slides/deck.pdf` | `make slides` |
| Thesis Explorer (React, Bun, loopback only) | `private/explorer/` | no: local and git-excluded | `private/explorer/dist/` | `cd private/explorer && bun run build && bun server/index.ts` |
| Historical static site | `site/` | yes, not deployed | `site/dist/` | `make build-site` |

Tracking the manuscript and the deck is a storage decision. It is not a release: nothing is deployed, hosted, given a DOI,
published as a release or uploaded to an external service, and none of it carries analytics. Publishing needs a separate,
explicit owner request. The repository is public, so what is tracked here is visible to anyone who can read it.

`private/` contains only the Explorer. Rendered PNGs, contact sheets, step screenshots and LaTeX build trees are regenerated
outputs and are not tracked.

## Build from a clean checkout

1. Environment: `conda env create -f environment.yml` (or the locked install in `verification/runner/install_locked.sh`), then
   use that interpreter for every Python command. The manuscript needs `latexmk` with TeX Live packages `XCharter`, `tgheros`,
   `zi4`, `newtxmath`, `microtype`, `booktabs`, `multirow`, `supertabular`, `tikz`, `cite`.
2. Manuscript: `PYTHON=<python> paper/build.sh`. It regenerates the macros, tables and figures from the archived evidence,
   then runs `latexmk` (`paper/README.md`).
3. Deck: `python slides/build.py` regenerates `deck.html`, `notes.md`, `inventory.tsv` and `facts.json`; `python slides/render.py pdf`
   writes `deck.pdf`; `python slides/qa.py` runs the layout, motion and axe-core checks (Node, Playwright 1.62, axe-core 4.14.1,
   a Chromium found by `render.py`) (`slides/README.md`).
4. Explorer: `cd private/explorer && bun install && bun run build`, then `bun server/index.ts` and open `http://127.0.0.1:5317`.
   `start.sh --refresh-data` re-exports its data from the repository.

## Where the numbers come from

The manuscript, the deck and the Explorer read the same facts: `research/publication_facts.py`, the dataset-registry ledgers in
`verification/evidence/dataset_registry_v2/`, the coverage matrix `verification/evidence/coverage/group_coverage_matrix_2026-12-05.json`,
the study reports in `verification/studies/` with their analysis JSON, the operational-performance evidence and
`verification/claims.json`. No number is typed into a section when a generated macro exists; a changed fact changes the
deliverables only by regeneration.

After any content change (datasets, protocols, detectors, architecture, results, metrics, limitations):

1. regenerate the manuscript (`make paper`) and the deck (`make slides`);
2. refresh the Explorer data (`private/explorer/start.sh --refresh-data`);
3. run the checks below and look at the rendered pages and slides.

## Checks

| Check | Command |
|---|---|
| Lint and format | `ruff check .` and `ruff format --check .` (the deliverable generators in `paper/gen` and `slides` are excluded and checked by their builds) |
| Manuscript claims, tables, bibliography | `pytest tests/test_manuscript_claims.py tests/test_publication_tables.py tests/test_claims_provenance.py` |
| Deck against its generator, content, rendered QA | `make verify-slides` (also the `slides` CI job) |
| Explorer | `cd private/explorer && bun run typecheck && bun run test && bun run build` |
| Fast profile, faults, types, tools | `make verify-fast`, `make verify-faults`, `make verify-types`, `make verify-tools` |
| Focused mutation of a changed governed module | `make mutation-focus MODULE=research.<module>` on a case-sensitive volume, recorded under `docs/thesis-remediation/evidence/focused-<module>-<date>/` and bound to the source hash (`verification/mutation_risk_policy.json`) |

Re-measure mutation only for modules whose source changed.

## Scientific artifacts, scratch and backup

- Raw experiment outputs, attempt logs, scores and ground truth live in the durable store `Master Thesis Bootcamp/scientific-artifacts/`,
  outside the repository, with `MANIFEST.sha256` (`bash ../scientific-artifacts/make-manifest.sh verify`, expected
  `manifest verified: 17296 files`). A second copy on the same disk (`scientific-artifacts-backup-2026-12-05/`) protects against
  deletion and corruption of the original, not against failure of the disk.
- An independent backup needs a physically separate, explicitly authorized device. Nothing has been copied to one.
- Tests and mutation runs use bounded scratch (`TMPDIR` under the job directory), never copy `experiments/results`,
  `verification/evidence` or datasets, and keep at least 20 GB free before expensive runs.
- Do not remove a worktree, branch or scratch directory before confirming that every gitignored result is in the store.

## Local notes

Personal decision, study and defence-preparation notes are not part of the repository. They are kept in
`Master Thesis Bootcamp/thesis-local-notes/`, outside the repository.
