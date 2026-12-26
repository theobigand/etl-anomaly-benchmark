# Submission and publication readiness (2026-12-24)

> **Update 2026-12-26.** The author supplied the funding, competing-interest, integrity, authorship, AI-use and availability declarations on 2026-12-26; they are in `paper/sections/05_closing.tex`. The only institutional manuscript requirement communicated by ESILV is that the thesis is written in English. The format, template, page-limit and cover-page questions below are no longer blockers; they are kept as dated history. Declarations and the author's own reading stay with #315. Local thesis checks (`make paper`, the document tests) are separate from the publication-only verification tracked in #325.

Nothing has been submitted or published. This lists what is known, what is not, and what only the
owner can answer.

## Institutional requirements (ESILV)

No ESILV thesis instruction was found in the project or school folders, and a public web search
returned only other institutions' guides. **Every item below is unknown**; do not assume the current
IEEEtran layout satisfies it. Questions for the school:

1. Required format, template and cover page; page limit; is a two-column article accepted?
2. Language of the report and of the defence.
3. Required identification (names, supervisor, company tutor, programme, year) and confidentiality
   marking.
4. Citation style.
5. Submission channel and deadline; files expected (report, code, data statement).
6. Defence length, question time, expected presentation format, live demonstration allowed?
7. Rules on declarations and any signed statement of academic integrity.
8. Approvals needed before the report or code may be public.

## Declarations still to supply (owner)

Funding, competing interests, academic integrity, and confirmation of authorship and accountability.


## Venue checklist (no venue chosen)

| Item | State |
|---|---|
| Venue, scope, page limit, template | not chosen |
| Anonymity | the manuscript names the author, school and repository; a blind venue needs an anonymised copy without the URL, commit hashes and acknowledgments |
| Novelty | no claim of a new algorithm; the closest benchmark is stated; the literature scan was not systematic |
| Citations | 33 works; Holm (1979) not verified at source |
| Fonts | figures use Type 3 fonts; a venue that forbids them needs a TrueType figure face |
| Data redistribution | raw third-party data are not redistributed; licences are recorded per source |
| Reproducibility | one study reproduced from a clean checkout on the same machine; no independent attestation |
| Release and DOI | not created; publication actions need a separate decision |
| Release gate | `make verify-release` fails: the verification profiles were produced on earlier revisions and must all be rerun at one revision before any release |

## Literature and natural data

- The manuscript cites 33 works, 32 of them read in full or in part. Holm (1979) is cited for
  attribution only and says so. The earlier count of 34 included Khatri and Brown (2010), which the
  manuscript no longer cites.
- The four classic data-error taxonomies were not read at source; no claim rests on them. Only the
  Catalog of Data Errors supports the taxonomy mapping.
- The natural-data search is logged (`verification/literature/`, `docs/research/incident_validation/`)
  and negative: no eligible, independently annotated ETL data. Some candidates were not reviewed at
  source and are listed there.

## What a release would have to refresh

`make verify-release` rejects the current revision. It is not needed for the thesis submission. All
profiles must be produced again, on one clean revision:

| Profile or check | Why it is rejected (2026-12-24) | Needed |
|---|---|---|
| fast | record from an older revision and a dirty tree, with a failure since fixed | rerun on a clean tree |
| deep | no risk-tiered mutation campaign evidence | a mutation campaign under the current tiers |
| faults | older revision, dirty tree | rerun |
| real | older revision, different scientific fingerprint | rerun on the real data |
| reproduction | older revision, different scientific fingerprint | rerun |
| types | mypy 2.4.0 and pandas-stubs 3.0.5.260914 not installed locally | install the pinned versions and rerun |
| published figures | the manuscript must say "commit f2c64411 (local run, not independently attested)" exactly, and the profiles must share one revision | align after the reruns |
