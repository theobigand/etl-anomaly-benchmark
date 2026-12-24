# Strategic reconciliation, 2026-12-11

Evidence class: model-assisted repository audit under the owner brief of 2026-12-11. It is not independent human review and not scientific
attestation. No experiment was run, no protected evidence was opened and the confirmatory lock is unchanged.

## Verified baseline

| Item | Result | How verified |
|---|---|---|
| `main` | `9daa58e3`, equal to `origin/main` | `git rev-parse HEAD origin/main` |
| Hosted CI on `9daa58e3` | run 48642310915 completed, success (five jobs) | `gh run list` |
| Local changes | two untracked result directories (`experiments/results/cardio-env-audit/`, `pool_train_only_replay/`), now archived | `git status` |
| Durable stores | 17,296 files (`MANIFEST.sha256`) and 34,202 files (`MANIFEST-e4.sha256`) verify | `make-manifest.sh verify`, `make-manifest-e4.sh verify` |
| Free disk | about 58 GB of 460 GB (87% used) | `df -h` |
| Issues | 166 (31 open) | `gh issue list` |
| Historical tasks | 437 identifiers T001 to T437, 270 ticked, 167 unticked | `tools/traceability_matrix.py` |

Not re-executed here: the 185-of-235 evaluation count, the nine unit-level detectors, the page counts of the paper (24) and deck (69), and
the live platform checks. They are carried from the 2026-12-10 audit and retrospective as reported figures, not as re-verified ones.

## Task matrix

`TASK_MATRIX_2026-12-11.csv` has one row per task with: original disposition, program status, evidence state, evidence pointers, revised
objective, milestone (M01 to M18), tracking issue, authorization status and dependencies. Regenerate with
`python -m tools.traceability_matrix --csv docs/maintenance/traceability/TASK_MATRIX_2026-12-11.csv --summary docs/maintenance/traceability/TASK_MATRIX_SUMMARY_2026-12-11.json`.

| Status | Tasks | Meaning |
|---|---:|---|
| COMPLETED | 103 | Ticked and every evidence path cited for it in its section exists |
| IMPLEMENTED_UNVERIFIED | 167 | Ticked, but no evidence pointer (133) or at least one cited path is missing (34) |
| INCOMPLETE | 114 | Unticked; revised objective assigned (94 former LIM, 13 OPT and 7 NA tasks) |
| OWNER_DEPENDENT | 45 | Needs an owner action, approval or declaration, including the four tasks with no recorded disposition |
| BLOCKED | 4 | Held by the confirmatory lock or by missing authorization |
| SUPERSEDED | 4 | Replaced by a documented decision; the pointer is kept |
| INAPPLICABLE | 0 | None accepted: the seven former NA tasks are reopened by the brief |
| Total | 437 | |

Rules that matter:

- An earlier LIM, OPT, NA or LOCK disposition is history, not an exemption. Each such task now has a revised objective and a milestone.
- COMPLETED means the cited evidence files exist. It is not a re-verification of their content. Task `R-02` in the issue plan verifies the
  167 unverified tasks, starting with a stratified sample, and repairs the 34 broken evidence pointers (most cite files removed by the
  December manuscript reconstruction, for example `paper/make_figures.py`).
- No box was ticked, unticked or edited in the historical volumes.

## Obligations after T437

`issue_plan_new.json` is the register of obligations that no historical task covers: the brief's own objectives, the council directions never
adopted (SO18 to SO23 of the retrospective), and the S-series of the strategic retrospective. Each entry has an objective, scope,
non-goals, origin, dependencies, priority, acceptance criteria, required evidence and authorization status, and becomes one GitHub issue.
`issue_plan_existing.json` maps every existing open issue, and the closed issues to reopen, to the new milestones.

## R-02 task review (2026-12-11)

`R02_VERDICTS_2026-12-11.csv` holds one verdict per reviewed task (205): the 167 ticked tasks that had no verified pointer, 2 completed tasks downgraded after an adequacy check, and the 36 owner-review tasks, which are no longer owner-dependent because the human-review requirement was superseded on 2026-12-04. `tools/traceability_matrix.py` overlays the verdicts on the parsed volumes.
Method: each task was read against the live manuscript (read section by section), the code, the tests and the archived evidence, not against file existence. A COMPLETED verdict names the file and line that satisfies it. An INCOMPLETE verdict records what is absent and the issue that carries the work. SUPERSEDED means the task referred to a table or figure of the replaced manuscript.
Result: 263 completed, 152 incomplete, 9 superseded, 9 owner-dependent (release, DOI, declarations, venue formatting, attestation), 4 blocked.
Limits: the verdicts show that evidence exists and addresses the requirement; they do not re-establish scientific correctness, and the 101 completed tasks that still rest on dated audit notes (2026-11) were checked for relevance to their task, not re-executed. The notes cite the old manuscript's line numbers; the live manuscript was read instead. The review is model-assisted.

## Issue inventory

`ISSUE_INVENTORY_2026-12-11.csv` has one row per issue of the pre-change snapshot (166): state, old and new milestone, ticked and unticked criteria boxes, and a class
(`python -m tools.issue_inventory <snapshot> --csv ...`). Classes: 76 closed with all boxes ticked, 11 closed without boxes, 46 closed with only unticked boxes (#2 to #54, reconciled
against their closing evidence on 2026-12-06), 1 closed partly ticked (#200), 31 open and moved, 1 reopened (#259). The inventory counts boxes; the criteria of the closed
issues, including #133 to #190, were not re-checked against the implementation here. That belongs to R-02 and to each milestone gate.

## Issue review (2026-12-11)

`ISSUE_REVIEW_2026-12-11.csv` gives each of the 166 historical issues a disposition and the basis for it. Dispositions: `completed_verified` (boxes ticked or a progress record, cited artifacts exist, modules have tests, task statuses COMPLETED), `completed_gate_backed` (the verification-program issues #2 to #57, whose boxes were never ticked: the closing comment states the evidence, the artifacts exist and the gates pass today, but the criteria were not run one by one), `partially_completed`, `closed_prematurely` (reopened), `superseded`, `owner_dependent`, `open_in_scope_not_started`, `implemented_insufficiently_verified`.
Findings: #88, #89, #91, #92 were closed with ticked boxes although five, one, one and eight of their tasks fail the task review; they were reopened and their boxes synchronised (`python -m tools.github_plan sync`). #259 stays reopened. #79 is complete (the review corrected an earlier matrix verdict). #200 keeps one unticked owner-approval criterion that the owner brief of 2026-12-11 answers indirectly.
Limit: the review rests on the closing evidence, artifact existence, test presence and the current gates; it is model-assisted and does not re-execute the historical experiments.

## Archive

See `docs/maintenance/ARCHIVE_PROTECTION_2026-12-11.md`.

## Paper, slides and Explorer

No content-affecting change: this work adds tooling, planning records and issue organisation only. Paper, slides and Explorer are unaffected
and were not rebuilt. Justified no-change outcome recorded for 2026-12-11.

## Verdicts of 2026-12-24

`R03_VERDICTS_2026-12-24.csv` records the content review of the tasks that had only a section-level
evidence pointer or a recorded absence. Each row names a status, the file read and a pattern that
file must contain; `tests/test_traceability_matrix.py` checks the pattern. It overrides the
2026-12-11 verdicts. Result for the 437 tasks: 362 completed, 17 superseded, 40 closed as
documented limitations, 9 deferred, 9 waiting for the owner.
