# Public and private parts of one project (#319)

Status: plan only, 2026-12-25. No visibility change, release or publication is made or implied.

| Part | Where today | Proposed | Why |
|---|---|---|---|
| Engineering code, contracts, tests, platform | this public repository | public | reproducible on synthetic data |
| Manuscript and decks | tracked here | owner decision | unpublished work; already public in history |
| Committed evidence summaries and protocols | `verification/`, `docs/` | public | needed to check the claims |
| Raw scores, ground truth, attempt logs | durable store outside the repository, with manifests | private | may reveal labels and reserve members |
| Datasets | `data/`, gitignored | private, fetched by script where the licence allows | licences differ by source |
| Confirmatory reserve | registered, unopened | private until any study ends | validity |
| Local operational data, secrets | `build/`, gitignored | private | per-machine |
| Unpublished reading tool and defence preparation | local directory outside tracking | private | personal study material |
| Portfolio material | `docs/portfolio/` | public after the owner's review | |

## Conventions if a split is ever made

Public code never imports private material; it reads it from a path given at run time, and tests use synthetic
fixtures. Private records refer to public commits by hash. Fingerprinted files keep their paths, so a split does
not restamp sealed results. History is not rewritten: what was published stays published.

## Owner decisions, none taken

1. Whether the manuscript and decks stay tracked here before submission.
2. Whether raw scores are ever released, and under which licence.
3. The repository licence (the README still says it is to be added).
4. An immutable release and DOI matching the final manuscript.
5. Venue anonymity, if a paper is submitted to a venue that requires it.
