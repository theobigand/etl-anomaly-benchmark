# Federal Reserve processing incidents read as issued (#521, 2026-12-29)

Protocol `docs/roadmap/FED_INCIDENTS_PROTOCOL_2026-12-29.md`, committed before the eligibility queries and checks.
Tool `tools/fed_incident_study.py`; output `verification/evidence/fed_incidents_2026-12-29/report.json`; archived
versions in the local store. Retrospective and exploratory.

## Eligibility: the panel rule is met by notice count, for the first time at a second producer

| Incident | Primary cells | Wrong value and attribution |
|---|---:|---|
| exchange rates and dollar indexes, 3 August 2026 | 25 | "technical issue" in the release; all series on one date |
| financial accounts, corporate memo items, June 2021 | 15 | "incorrect values were published" |
| state and local bond rate, June and July 2016 | 5 | the notice quotes the wrong value, 3.18, which the archive holds; no cause given |
| financial accounts, house-price input, March 2021 | 2 | "a data error"; it may lie in the supplier's input |
| monthly bolivar rate, December 2018 | 1 | "calculation error" |

5 incidents, 48 primary cells, the largest 52%: **passes** the unchanged rule (merging notices changes nothing).
**With only the three incidents whose notice plainly places a fault in the Board's processing (a reading made after the
results), it fails.** As registered, no detector-family comparison follows. The other candidates were not recovered: at
the one pair of dates tried per notice the archive holds no such difference, or does not hold the series. That is not
proof that no archived date holds them.

Confound: the March and June 2021 corrections are compared with versions that also carry ordinary revisions. The memo
items differ by 20 to 56% (one series by under 1%, which could be revision).

## Registered checks

| Incident | jump | repeat | across series | previous version |
|---|---|---|---|---|
| bond rate, 5 cells | 0 | 0 | none | 0 |
| 3 August, 25 cells | 3 | 0 | 0 of 3 index cells | 0 (first publication) |
| memo items, 15 cells | 0 | 0 | none | 12, and 12 on corrected values |
| house prices, 2 cells | 0 | 0 | none | 0 |
| bolivar, 1 cell | 0 | 0 | none | 0 |

- **A stale value that advances with each release defeats the history it enters.** Each weekly release added one more
  repetition of 3.18 and the release before it already held the rest, so nothing differed from the previous version.
  The longest earlier run in the series was at least as long, so the repeat check did not flag five identical weeks.
- **A fault common to inputs and to what is computed from them stays consistent.** On 3 August every currency moved
  the same way and the dollar indexes moved with them: the comparison of an index with its currencies flagged nothing.
- **Event, not state.** On 3 August the jump check flagged 3 of 25 wrong cells, and flagged 4 series on the next day,
  when the values returned (localisation: 3 of 7 flags in the window on wrong cells). Background rate 79 of 6,250.
  Nothing on the corrected version.
- The previous-version flags on the memo items are not specific: corrected values differ from a year earlier as much.

The cut-off, the largest of 250 earlier values, is strict and was not revised. No result says these faults cannot be
detected; an outside source for the same quantity was not tried.
