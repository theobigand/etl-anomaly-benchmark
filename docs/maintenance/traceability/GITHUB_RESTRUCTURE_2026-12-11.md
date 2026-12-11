# GitHub restructuring applied on 2026-12-11

Applied with `python -m tools.github_plan {milestones,new,existing} --apply` from the plans in this directory. `issue_map.json` maps each plan key to its issue number.

| Change | Result |
|---|---|
| Milestones | 18 created (M01 to M18, numbers 19 to 36); old milestones 2 to 9 and 13 to 18 closed because no open issue remained; nothing deleted |
| New issues | 64 created (#301 to #364) with objective, scope, non-goals, origin, dependencies, priority, acceptance criteria, Definition of Done, required evidence and authorization status; labels `program:2026-12`, priority, area and status |
| Existing open issues | 31 moved to M01 to M18; each received a `program-status` block above its old text (old text, comments and history untouched) |
| Reopened | #259 (none of its four criteria was ticked; closed before the owner decisions of 2026-12-02 and 2026-12-04 changed its deliverables) |
| Retitled | #260: the GitHub Pages wording is removed to match the local-only distribution rule |
| Not changed | Closed issues #2 to #54 keep their closing evidence (reconciled on 2026-12-06); #171 and #164 stay closed because their written criteria were met, their follow-ups are OB-03 and OB-01 |
| Not consolidated | #140, #266 and #269 overlap; consolidation waits for a criterion-by-criterion map (issue D-02) |

The status blocks state only counts from the task matrix and the milestone. They record no approval, attestation or human check.

Rollback: a read-only snapshot of every issue body, comment and milestone taken before the change is kept outside the repository (`thesis-local-notes/github-snapshot-2026-12-11/`).

Note: GitHub's milestone counters lag for several minutes after bulk moves; `gh issue list --milestone` is authoritative.
