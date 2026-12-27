# Do known natural faults and other revisions fall on the same records? (#521, 2026-12-27)

Protocol `docs/roadmap/FAULT_REVISION_CO_OCCURRENCE_PROTOCOL_2026-12-27.md`, committed before the count. Descriptive,
retrospective, one producer. Output: `verification/evidence/fault_revision_cooccurrence_2026-12-27/report.json`.

| Incident | Faulty records | Other measured columns | Also revised elsewhere: faulty | others |
|---|---:|---:|---:|---:|
| record linkage nulled identifiers | 122 | 75 | 93% | 2% |
| owner replaced by operator | 171,438 | 10 | 0.01% | 0% |
| metering column map | 22,608 | 1 | 0% | 0% |
| cash-flow row metadata | 12,750 | 1 | 0% | 0% |
| swapped balances | 37,494 | 2 | 0% | 0% |
| allocation to retired generators | 323,419 | 0 | not measurable | |

**Reading.** The one co-occurrence is the fault itself: in the linkage incident the attributes joined through the
nulled identifier change with it (identifiers, plant name, ownership and generation columns), so they are
consequences and not independent revisions. In the four other measurable incidents there is almost no other revision
to coincide with.

**This does not estimate whether ETL faults and legitimate revisions are associated.** Six incidents of one producer,
selected because a fix changed many cells, cannot do that. Two things follow by definition and not from the count: a
fault's correction reaches a consumer as a revision, so a check that compares releases cannot tell the two apart
without a record of why a value changed; and any assumed association can be read from the
[replay study](clustered_revisions_results_2026-12-27.md), which reports recall separately on loads with and without
revisions.
