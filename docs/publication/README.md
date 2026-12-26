# Release candidate (proposed, 2026-12-26)

For #325. **Nothing here grants a licence, creates a release, deposits a file or submits a manuscript.** Each of those
waits for the owner to confirm the rights and the publication decisions listed at the end.

| File | Content |
|---|---|
| `LICENCE_NOTICES_PROPOSED.md` | scoped notices by component |
| `CITATION.proposed.cff` | citation metadata |
| `RELEASE_NOTES_DRAFT.md` | text for a GitHub release |
| `zenodo_deposit.proposed.json` | deposit description |
| `repository_files.sha256` | exact repository files of the deposit |
| `raw_runs_proposed.tsv`, `raw_files_proposed.sha256` | exact raw result files proposed, with the licence record behind each run |
| `VENUES.md` | publication venues |

## What the deposit includes and leaves out

- **Included:** the tracked repository except the items below, and the proposed raw result files.
- **Left out:** `paper/` and `slides/` (rights kept until a venue is chosen; they remain visible in the public
  repository, and a GitHub source archive of a tag contains them); every record and document of the confirmatory
  reserve (`verification/evidence/confirmatory_*`, `verification/confirmatory_*`, `docs/roadmap/*onfirmatory*`,
  `docs/roadmap/CONFIRMATORY_*`); this folder; third-party datasets (never tracked); the local artifact store beyond
  the listed files; the Thesis Explorer and defence notes (local only).
- Tools and tests for the confirmatory design stay, as code. Tests that read the left-out records fail in the
  deposit and pass in the full repository.

## Raw results: how the list was made

A run is proposed only if it is not an aborted attempt, none of its sources is one of the 260 reserved tables (none
of which has ever been run), every source has an explicit open licence record in `verification/` (CC BY, CC0,
public domain or an equivalent open licence without share-alike or non-commercial terms), and its unit identifiers
are plain row numbers. Proposed: **2,614 runs from 75 sources, 10,456 files, about 130 MB**. Held back:

| Runs | Reason |
|---|---|
| 14,360 | no open licence record mapped to every source (not a finding that the source is closed) |
| 123 | unit identifiers carry source column names, case numbers or other values |
| 103 | aborted attempts |

Publishing more needs a per-source licence reading for the remaining sources and, for the second row, a
pseudonymisation that would no longer match the recorded digests. Neither is done. The proposed files hold
configuration, row numbers, scores and injected-fault row numbers, and no cell value of a source table.

The files are in the local store outside the repository. To check them: `cd <store> && shasum -a 256 -c
raw_files_proposed.sha256`.

## Release verification: not certified

`make verify-release` returns **REJECTED (local-unattested)**, run on 2026-12-26. Causes, as reported by the command:

| Profile | Reported cause |
|---|---|
| fast | failed, produced on an earlier revision from a dirty worktree |
| deep | no current risk-tiered mutation campaign (the policy requires Linux) |
| faults, tools, types | produced on earlier revisions; the type profile is incomplete (no pinned mypy and stubs recorded) |
| real, reproduction | produced on an earlier revision; the scientific fingerprint differs from the current source |
| revision | the profiles come from different revisions |
| published figures | the manuscript does not name the certified run |

These are not resolved. Resolving them means rerunning every profile on one clean revision, including a Linux
mutation campaign, with no Linux lock that includes PyTorch. A tag would therefore be a **snapshot, not a certified
release**, and the release notes say so. Independently of this command, the ordinary local checks (`make lint`,
`make test`, `make verify-slides`) pass.

Reproducibility, stated as far as it was established: one registered study was reproduced byte for byte from a clean
clone on the same machine. No second person or machine has run the work. Some early raw runs were lost and rebuilt
by replay. Some neural results repeat exactly only with every generator seeded.

## Before the owner confirms

1. No employer contract or school rule claims rights over the code, documents or results.
2. Licences as proposed, including CC BY 4.0 for the listed raw scores.
3. Third-party excerpts quoted in evidence records (for example the Johns Hopkins correction checks) checked against
   their source terms.
4. Tag and release: yes or no. Zenodo deposit: yes or no, with or without raw results.
5. Venue (see `VENUES.md`), then the manuscript licence.
