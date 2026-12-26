# Remaining obligations and priorities (2026-12-24)

> **Update 2026-12-26.** The author supplied the funding, competing-interest, integrity, authorship, AI-use and availability declarations on 2026-12-26; they are in `paper/sections/05_closing.tex`. The only institutional manuscript requirement communicated by ESILV is that the thesis is written in English. The format, template, page-limit and cover-page questions below are no longer blockers; they are kept as dated history. Declarations and the author's own reading stay with #315. Local thesis checks (`make paper`, the document tests) are separate from the publication-only verification tracked in #325.

Read from the open issues, the task matrix and the current manuscript. A ticked box was not taken as
proof. Issues stay open where a criterion is unmet.

## Updated by the finalisation milestone

All 437 tasks now have a status checked against content: 362 completed, 17 superseded, 40 closed as
documented limitations, 9 deferred, 9 waiting for the owner, none unverified. The injection diagram,
the technical deck, the reproduction and the encrypted-backup procedure are done. The dated
sections below replace the earlier list.

## Before submission (owner)

| Item | Issue |
|---|---|
| Read the manuscript against the claim map | #315 |
| Obtain the ESILV rules and answer the questions in the readiness document | #315 |
| Funding, competing-interest, integrity and authorship declarations | #315 |

## Before the defence (owner)

| Item | Issue |
|---|---|
| Timed rehearsals; Safari, VoiceOver and projector checks; packaging | #272 |

## Scientific preservation (owner)

| Item | Where |
|---|---|
| Run the encrypted backup with a passphrase, then decide about the unencrypted copy | [SEALED_BACKUP_2026-12-24.md](SEALED_BACKUP_2026-12-24.md) |
| Second physical device kept elsewhere | same |

## Only if a confirmatory study is wanted

#331: family representation, effect of interest, origin and licence reading, freeze record,
authorisation. Deferred.

## Platform and optional work (not needed for the thesis)

| Item | Issue |
|---|---|
| Incident layer follow-ups | #491, #492, #493 |
| Package migration, generated references, public and private separation, BI tool evaluation | #327, #323, #319, #350 |
| design system, generation pipeline | #313, #306, #307 |
| Publication release, DOI and venue | #325 |
| Incompatible structures and ineligible tables | #329 |
| Optional agentic studies and agents | #104, #334, #362 |

## Documented limitations

No independently annotated ETL data; no human-cost study; five iterative fits expose no convergence
diagnostic; median and MAD scoring not run as a registered study; no controlled dimensionality
sweep; ten chronological datasets not reached; legacy pool archives not replayed on the current
code; reserve groups not evaluated; one cited work (Holm 1979) not verified at source.

Recommended next bounded milestone: **owner review and submission**, with no new experiment.

## Issue reconciliation

63 issues were open at the start and 18 remain. 45 were closed: 12 with their criteria met, 22 as
documented limitations (closed as "not planned"; the missing work was not performed) and 11
consolidated into another issue or a document, with what remained carried over. No new issue was
opened. The open count is not a measure of completion.

| Issue | Remaining work | Priority | Depends on | Blocks submission | Blocks defence |
|---|---|---|---|---|---|
| #315 | author reading, school format and declarations, appendix completeness | p1 | owner, school rules | yes | yes |
| #272 | rehearsals, browser, screen reader, projector, packaging | before defence | owner, #315 | no | yes |
| #325 | venue, anonymised copy, release and DOI decision, rerun of release profiles | p2 | owner | no (publication only) | no |
| #331 | confirmatory programme | p0, deferred | owner decisions | no | no |
| #329 | ineligible tables and incompatible structures | p2 | new protocols | no | no |
| #313 | reading tools criteria not yet verified | p1 | reading tools work | no | no |
| #306 | shared design tokens and accessibility check | p1 | #313 | no | no |
| #307 | one-command generation of all deliverables from facts | p1 | none | no | no |
| #323 | generated architecture and API references | p1 | none | no | no |
| #327 | package migration | p1 | replay check | no | no |
| #319 | public and private separation plan | p2 | owner | no | no |
| #350 | BI tool evaluation | p2 | none | no | no |
| #491, #492 | alert detector and diagnosis follow-ups (simulated incidents) | p2 | none | no | no |
| #493 | independent evidence before any operational claim | p2 | authorisation | no | no |
| #104, #334, #362 | optional agentic studies and agents | p2 | owner | no | no |
