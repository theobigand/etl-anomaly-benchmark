# Publication materials (2026-12-26)

For #325. The release candidate that follows it is in `docs/publication/`. Prepared material only: nothing is published, released or licensed by this file. It updates
`SUBMISSION_AND_PUBLICATION_READINESS_2026-12-24.md`, which keeps the venue checklist and the release
gate detail.

## Release scope

The repository is already public. A "release" here would mean a tagged, immutable snapshot that
matches the final paper, optionally deposited for a DOI.

| Component | Location | In a release? |
|---|---|---|
| Source, protocols, configurations, tests | `src/`, `research/`, `experiments/`, `contracts/`, `tools/`, `platform/`, `config/` | yes |
| Aggregate results, evidence records, study protocols | `verification/`, `docs/` | yes, after the third-party excerpt check below |
| Manuscript and decks | `paper/`, `slides/` | owner choice (see manuscript rights) |
| Third-party datasets | not tracked (`data/` holds a README only) | no |
| Raw runs, scores, injected ground truth | local artifact store | owner choice |
| Thesis Explorer, defence notes | local only | no |

## Licensing options

No licence file exists. Without one, others may read the public repository but have no right to reuse
it. The README says "MIT (to add before any publication)", which is a proposal, not a grant.

| Component | Options | Consequence | Suggested |
|---|---|---|---|
| Code written for the thesis | MIT; Apache-2.0; no licence | MIT is shortest; Apache-2.0 adds an express patent grant; no licence blocks reuse | MIT, as the README already proposes |
| Documentation and aggregate results | same as code; CC BY 4.0 | CC BY 4.0 asks for attribution and suits non-code | CC BY 4.0 |
| Manuscript and slides | all rights reserved; CC BY 4.0 | a venue or the school may restrict an earlier open licence | keep all rights reserved until any venue is decided |
| Third-party data and excerpts | their own licences | cannot be relicensed | state the exclusion in the licence notice |

Checks before choosing:

- **Employer and school rights.** The declarations state that the work was done independently of the
  author's employment. Confirm that no contract or school rule claims rights over it.
- **Dependencies.** Among the installed Python packages, a metadata scan found no GPL or AGPL licence;
  `certifi`, `hypothesis` and `tqdm` are MPL-2.0 (file-level terms, nothing of theirs is copied into the
  repository). Metadata can be incomplete and container services such as Grafana (AGPL) are run, not
  redistributed.
- **Third-party excerpts.** Some evidence records quote cell values or identifiers from sources, for
  example the Johns Hopkins correction checks (CC BY 4.0, attribution needed). Review these against each
  source licence recorded in the registry before a release or deposit.

A notice could read: "Code under the MIT licence. Documentation and aggregate results under CC BY 4.0.
The manuscript and slides are not licensed for reuse. Third-party data and excerpts remain under their
own terms."

## Data availability and access

| Material | Public now | How to obtain or rebuild |
|---|---|---|
| Datasets | no | acquisition records and SHA-256 manifests; each user downloads under the source's terms |
| Aggregate results and study reports | yes | repository |
| Split definitions and seeds | yes, as code and study specifications | regenerate from the pinned views |
| Raw scores, rankings and injected labels | no | rebuild by rerunning, or on reasonable request subject to licences and protocol restrictions, as the declaration says |
| Sealed confirmatory reserve | never | not released |

The availability statement in the manuscript already says this. Publishing raw scores is optional: they
allow others to recompute the contrasts without rerunning, but row identifiers must be checked against
source licences first.

## Reproducibility limits to state with any release

- One registered study was reproduced byte for byte from a clean clone, on the same machine.
- No second person or machine has run the work; there is no independent attestation.
- Some early raw runs were lost and rebuilt by replay; analysis quantities match, bytes cannot be compared.
- Some neural results need every random generator seeded to repeat exactly.
- Reproduction needs the datasets to remain downloadable in the recorded version.
- Timings come from one laptop.
- No Linux lock with PyTorch exists.
- `make verify-release` fails: its profiles come from earlier revisions.

## Submission requirements

- **School:** the only communicated manuscript requirement is that it is written in English.
- **Venue:** none chosen. Choose it before licensing the manuscript.

## Anonymised copy, only if a blind venue is chosen

Remove or replace: the author block in `paper/main.tex`; the authorship and competing-interest
declarations; the repository address in the availability statement; the commit identifier in the closing
section; PDF metadata; repository links in footnotes to the author's own material. Then search the built
PDF for the name, the school and the repository owner.

## Owner decisions, in order

1. Licence by component (table above), after the employer and school check.
2. Whether to tag a release and deposit it for a DOI, and whether raw scores are included. A certified
   release first needs all verification profiles rerun on one clean revision.
3. Whether to submit anywhere, and where.
