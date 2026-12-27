# Italian Civil Protection repository: no-go (issue #521, 2026-12-27)

Protocol `docs/roadmap/DPC_ELIGIBILITY_PROTOCOL_2026-12-27.md`, registered before the count. Retrospective and
exploratory. Output: `verification/evidence/dpc_eligibility_2026-12-27/eligibility.json`. No detector was run.

| Stop rule | Required | Found |
|---|---|---|
| Incidents with a primary mark | at least 5 | 14 |
| Primary cells | at least 30 | **23** |
| Share of the largest incident | at most 60% | 17% |

**No-go.** The thresholds are unchanged.

- Source: repository commit `fc82987b`; 1,782 daily regional files, 374 changed after first publication; 242
  note segments name a processing fault for one region. One published version used semicolons; the reader was
  corrected for that and nothing else.
- 5 marks come from a note that gives the corrected number. Their size is 1 to 4 cases in totals near 30,000,
  so no detector could be expected to see them.
- 18 marks are restated values. Eight of these (25 June 2020) look like rows of two regions exchanged in the first
  version, and the notes linked to them by date are about duplicates: the link is probably coincidental, which
  only inflates the count. The no-go does not depend on it.
- Many of the 374 changed files have no fault note. The registered rule cannot attribute them, and they are not
  counted.

## Where the search stands

Two producers have now been counted under the same thresholds and neither passed: Johns Hopkins (one incident
held 71% of the cells) and Italy (too few cells). There is still no comparative panel.

## Screened, not yet counted

| Source | What it offers | What is missing |
|---|---|---|
| [nytimes/covid-19-data](https://github.com/nytimes/covid-19-data) | independent collection; full history; some commit messages state the publisher's own handling errors; free for non-commercial use | incidents must be coded from commit messages, separating its own processing errors from source revisions; a registered coding rule and count |

## Proposals for review (nothing has been sent)

Each needs the author's explicit go-ahead. The minimum data requested and the draft message are in
`docs/roadmap/NATURAL_INCIDENT_ASSESSMENT_2026-12-26.md`.

| Order | Whom | Ask for | Why them | Cost if refused |
|---|---|---|---|---|
| 1 | Italian Civil Protection (repository issue tracker or published contact) | which published regional values were wrong through processing, with affected dates | history and notes are public already; only the link is missing | none; the count stands |
| 2 | Wikimedia Data Platform | the affected periods of its data-issues register in first-published and repaired form | register states mechanisms; pipelines are true ETL, not health reporting | none |
| 3 | Catalyst Cooperative (public utility data pipelines) | releases before and after a documented processing fix | open ETL code and versioned releases | none |

Proposals 2 and 3 would add a domain other than COVID-19 reporting, which both counted sources share.
