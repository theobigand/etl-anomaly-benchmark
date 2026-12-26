# Replication under a fault generator written by others: protocol (#538)

Registered before any corrupted table was produced for this study and before any detector read one.
Exploratory, injected faults on exposed tables; no confirmatory claim. The owner approved the design on
2026-12-27.

## Question

Every result of the thesis uses fault injectors written in this project. Do the main contrasts between rules and
learned detectors hold when an independently written library produces the faults?

## Selection criteria, fixed before evaluation

1. Written by people unconnected to this project, with a documented method.
2. A licence that allows local use, and a released version that can be pinned.
3. Runs without modification in its supported environment and is reproducible from a seed.
4. Returns which cells it changed, so that the labels do not come from a detector or from this project.
5. Does not need constraints written by us to decide what to corrupt.
6. Its mechanisms apply to rows of mixed numeric and text tables, the unit evaluated here.

## Candidates, judged on their source code and documentation

| Library | Read at | Criteria | Decision |
|---|---|---|---|
| [tab_err](https://github.com/calgo-lab/tab_err) (BHT Berlin; Jung et al., "Towards Realistic Error Models for Tabular Data") | release 0.2.1, Apache-2.0 | all six | **selected** |
| [error-generator](https://github.com/BigDaMa/error-generator) (the library REIN uses) | `7d8949f`, Apache-2.0 file, "TU-Berlin" in its package metadata | fails 2 and 3: no release, last change 2019, imports `chainer`, which is no longer developed; returns no change mask | not selected |
| [REIN](https://github.com/mohamedyd/rein-benchmark) | `b8a0727`, no licence file seen | a benchmark framework; its injection is the library above and BART | not a generator of its own |
| [BART](https://github.com/dbunibas/BART) | `354f503`, MIT | fails 5 for its main purpose: it injects violations of denial constraints that its user writes, so the faults would be shaped by constraints we chose, and the domain rules would be tested on their own language; needs a database server and a Java build | not selected |
| [Jenga](https://github.com/schelterlabs/jenga) | `a8bd74a`, GPL-3.0 | meets most; last change 2022, built to stress model predictions, no cell-level mask | held in reserve |

One library was selected. A result under it speaks for that library, not for external generators in general.

## Mechanisms

The library's own default set of error types, not a choice made here: `AddDelta`, `CategorySwap`,
`Extraneous`, `Mojibake`, `Outlier`, `Replace`, `Typo`, `WrongUnit`, `MissingValue`. Library defaults for every
parameter. Cells chosen completely at random (its `ECAR` mechanism). One column per run: for each table and
type, three columns are drawn with the run seed from the columns the library reports as valid for that type.

Grouped by kind for the comparison: numeric (`AddDelta`, `Outlier`, `WrongUnit`), text (`CategorySwap`,
`Extraneous`, `Mojibake`, `Replace`, `Typo`), missing (`MissingValue`).

## Adaptations, and what stays the library's

The library decides which cells change and what they become. Around it, three adaptations are made here:

1. It requires pandas below 2.4 and the project runs pandas 3, so it runs in its own pinned environment
   (`tools/external_generator/requirements.txt`) and returns one column of values and its mask.
2. Only the cells in its mask are taken. Cells it rewrites outside the mask keep their original value.
3. Text columns with 2 to 50 levels are typed as categorical before `CategorySwap`, as its error message asks.

A masked cell whose value did not change is not labelled. A run that changes no cell, or for which the table has
no valid column, is not applicable for every arm alike. Any other failure counts with recall 0.

## Matched design

Same six tables, partitions, per-table seeds of both owner seeds, 1% alert budget and requested number of faulty
rows as the four-condition comparison of 2026-12-21. Arms: generic rules; training-row constraint rules; domain
rules read from the clean table and from the training rows; isolation forest, nearest neighbours and autoencoder,
each on numeric columns only and on the encoded representation, fitted on at most 5,000 rows.

Severity cannot be matched: the library's defaults (factor 10 for a wrong unit, a shift drawn in standard
units, an interquartile outlier) are not the project's (factor 30, four standard deviations). This is reported
and nothing is tuned to close the gap.

**Reproduction gate.** Before the study, the code path reproduces the stored `scale` runs of the 2026-12-21
study on all six tables: rules exactly; learned detectors exactly, or the differences are listed and no contrast
that depends on them is reported.

## Contrasts and reading rules, fixed in advance

Per table the mean recall within each kind, then the unweighted mean of the three kinds; then the mean over the
six tables with a 90% cluster-bootstrap interval. The stored internal runs are aggregated the same way from
scale and shift (numeric), invalid category and malformed format (text) and disguised missing (missing).

| Claim from the internal generator | Contrast |
|---|---|
| The encoded representation helps learned detectors | encoded minus numeric-only |
| Encoded learned detectors beat generic rules | encoded minus generic |
| Domain rules beat generic rules | domain (clean table) minus generic |
| Training-row domain rules keep a lead over encoded detectors | domain (training rows) minus encoded |

A claim **holds** under the external generator if the contrast has the same sign with an interval excluding zero
in both seeds; it is **reversed** if the opposite sign excludes zero in both seeds; otherwise it is **not
resolved**. The difference external minus internal is reported for each contrast with its interval. Secondary,
descriptive: recall per error type and the equal-weight mean over all nine types.

## Limits stated in advance

One external library, six exposed tables, single-column cell faults, no dependence on other columns, no
semantic or relational faults. An independently written generator is not evidence about natural faults and is
not an independent confirmation.
