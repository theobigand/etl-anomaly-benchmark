# Project audit, blocker register and roadmap (2026-12-10)

Evidence class: repository and GitHub audit by model-assisted review (`docs/roadmap/REVIEW_POLICY.md`). It is not independent human
review and not scientific attestation. No experiment was run, no confirmatory data were read, and no requirement was weakened.
The confirmatory lock stays active. Figures below were read from GitHub and `main` on 2026-12-10 (`main` at the merge of PR #288).

## 1. Method and limits

- All 166 issues (31 open, 135 closed) were read from GitHub (state, milestone, labels, task boxes, linked pull requests) and from
  `git log main` (commits that cite the issue number).
- A closed issue is listed as completed only when its closing evidence exists in `main`: a linked pull request, a commit citing the
  issue, or fully ticked criteria whose cited files exist. This is a record check. Behaviour was not re-executed issue by issue, and the
  legacy issues #2 to #47 rely on the 2026-12-06 reconciliation (`LEGACY_ISSUE_RECONCILIATION_2026-12-06.md`), which re-checked 123 cited files.
- No issue was reopened. Two inconsistencies were found and corrected (section 2).
- Pull-request column format: linked closing pull requests + commits citing the issue.

## 2. Findings corrected in this pass

| Finding | Correction |
|---|---|
| #101 and volume 11 ticked T372, T373, T378 and T379 although the 2026-12-02 reopening requires owner-attested facts and the school's submission rules; the manuscript states "unfunded" and "no competing interests" without a recorded owner attestation | The four tasks and the matching acceptance criteria are unticked until the owner records the declarations (decision D10) |
| #266, #269 and #140 still said 96 of 235 groups were evaluated | Updated to 185 (pilot 24, E1 34, E2 23, E3 15, E4 89) from `corpus_disposition_2026-12-06.json` |
| Verifier coverage was measured by running the whole suite a second time in CI (about 25 of 54 minutes) | One run now measures both scopes (section 7) |
| Four manuscript review items were partial (T307, T309, T315, T324) | Addressed in the manuscript (PR #289); owner approvals remain pending |

## 3. Issue register

Disposition counts: completed and verified 134, superseded in part 1, partially completed 13, not started 11, blocked 4, requires human verification 3.
No issue is classified duplicate, obsolete or incorrectly closed. Columns: boxes checked/unchecked, pull requests, disposition, priority of the open work, note.

| Issue | State | Milestone | Boxes | PR+commits | Disposition | Pri | Note |
|---|---|---|---|---|---|---|---|
| #2 | closed | - | 0/35 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #3 | closed | - | 0/5 | 1+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #4 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #5 | closed | - | 0/4 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #6 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #7 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #8 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #9 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #10 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #11 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #12 | closed | - | 0/5 | 1+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #13 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #14 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #15 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #16 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #17 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #18 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #19 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #20 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #21 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #22 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #23 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #24 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #25 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #26 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #27 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #28 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #29 | closed | - | 0/5 | 0+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #30 | closed | - | 0/5 | 1+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #31 | closed | - | 0/4 | 1+0 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #38 | closed | - | 0/5 | 0+1 | Completed and verified | - | legacy post-audit issue; evidence checked 2026-12-06 |
| #39 | closed | - | 0/6 | 0+3 | Completed and verified | - | legacy post-audit issue; evidence checked 2026-12-06 |
| #40 | closed | - | 0/5 | 0+1 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #41 | closed | - | 0/5 | 0+1 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #42 | closed | - | 0/5 | 0+5 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #43 | closed | - | 0/5 | 0+1 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #44 | closed | - | 0/6 | 0+7 | Completed and verified | - | closed with evidence; non-blocking limitations recorded in body (no independent attestation) |
| #45 | closed | - | 0/6 | 0+3 | Completed and verified | - | closed with evidence; non-blocking limitations recorded in body (no independent attestation) |
| #46 | closed | - | 0/6 | 0+2 | Completed and verified | - | legacy issue; closing comment and cited files re-checked 2026-12-06 |
| #47 | closed | - | 0/5 | 0+1 | Completed and verified | - | closed with evidence; non-blocking limitations recorded in body (no independent attestation) |
| #48 | closed | - | 0/5 | 0+8 | Completed and verified | - | legacy issue; closing comment and cited files not covered by the 2026-12-06 reconciliation; closing comment read in the second pass only for #51 to #53 |
| #49 | closed | - | 0/6 | 0+0 | Completed and verified | - | legacy post-audit issue; evidence checked 2026-12-06 |
| #50 | closed | - | 0/0 | 1+3 | Completed and verified | - | legacy issue; closing comment and cited files not covered by the 2026-12-06 reconciliation; closing comment read in the second pass only for #51 to #53 |
| #51 | closed | - | 0/8 | 0+8 | Completed and verified | - | legacy issue; closing comment and cited files not covered by the 2026-12-06 reconciliation; closing comment read in the second pass only for #51 to #53 |
| #52 | closed | - | 0/8 | 0+5 | Completed and verified | - | legacy issue; closing comment and cited files not covered by the 2026-12-06 reconciliation; closing comment read in the second pass only for #51 to #53 |
| #53 | closed | - | 0/7 | 0+3 | Completed and verified | - | legacy issue; closing comment and cited files not covered by the 2026-12-06 reconciliation; closing comment read in the second pass only for #51 to #53 |
| #54 | closed | - | 0/6 | 0+2 | Completed and verified | - | legacy issue; closing comment and cited files not covered by the 2026-12-06 reconciliation; closing comment read in the second pass only for #51 to #53 |
| #57 | closed | - | 0/0 | 0+2 | Completed and verified | - | closing evidence in merged work |
| #63 | closed | - | 0/0 | 0+4 | Completed and verified | - | closing evidence in merged work |
| #64 | closed | - | 0/0 | 1+3 | Completed and verified | - | closing evidence in merged work |
| #65 | closed | - | 0/0 | 1+6 | Completed and verified | - | closing evidence in merged work |
| #66 | closed | - | 0/0 | 1+15 | Completed and verified | - | closing evidence in merged work |
| #67 | closed | - | 0/0 | 0+3 | Completed and verified | - | closing evidence in merged work |
| #68 | closed | - | 0/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #69 | closed | - | 0/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #70 | closed | - | 0/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #77 | open | Thesis 08 — Optional resea | 1/1 | 0+0 | Not started | P3 | Optional extension (Thesis 08); typed injection on 94 ineligible tables; one task done, protocol exists in verification/typed_mixed.md; new runs not authorized |
| #78 | open | Thesis 08 — Optional resea | 1/1 | 0+0 | Not started | P3 | Optional extension; chronological study beyond five datasets needs new data and runs |
| #79 | closed | Full-Corpus Evaluation | 3/0 | 1+0 | Completed and verified | - | closing evidence in merged work |
| #80 | open | Thesis 04 — Hybrid pipelin | 0/0 | 0+0 | Not started | P2 | Needs new tuning runs outside the registered design; scientific purpose must be defined first (owner decision D5) |
| #81 | open | Thesis 05 — Temporal valid | 0/0 | 0+0 | Not started | P2 | Isolated timings on real pool datasets need new serial runs; operational performance of exploratory studies already measured |
| #82 | open | Thesis 07 — Reproducibilit | 0/0 | 0+0 | Not started | P1 | Replay of large pool archives at the registering commit; new run, reproduction check only, never a restamp |
| #83 | open | Thesis 02 — Statistical va | 0/0 | 0+0 | Partially completed | P1 | Covered by verification/evidence/validity/summary.md (ten seeds, label rules, Holm tests, 80 source groups); paper-claims clause now addressed by the revised manuscript; owner approval pending |
| #84 | open | Thesis 07 — Reproducibilit | 0/0 | 0+0 | Blocked | P1 | Independent attestation needs a second machine and owner authorization to transfer the repository; Linux lock with PyTorch and remaining mutation survivors recorded |
| #85 | closed | - | 0/0 | 1+0 | Completed and verified | - | closing evidence in merged work |
| #88 | closed | Thesis 01 — Manuscript and | 41/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #89 | closed | Thesis 01 — Manuscript and | 39/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #90 | closed | Thesis 01 — Manuscript and | 24/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #91 | closed | Statistical Validation | 15/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #92 | closed | Thesis 01 — Manuscript and | 31/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #93 | open | Thesis 02 — Statistical va | 25/13 | 0+0 | Partially completed | P0 | 9 of 17 open tasks ticked; 3 limitation, 5 not applicable or superseded; criteria stay unticked |
| #94 | open | Thesis 02 — Statistical va | 14/6 | 0+0 | Partially completed | P0 | One superseded task remains; label-free threshold results exist as exploratory evidence |
| #95 | open | Thesis 03 — Fair baselines | 6/24 | 0+0 | Partially completed | P1 | 6 ticked; 19 are limitations or future work (new comparisons not authorized) |
| #96 | open | Thesis 03 — Fair baselines | 15/25 | 0+0 | Partially completed | P1 | 15 ticked; 20 limitations or future work |
| #97 | open | Thesis 04 — Hybrid pipelin | 5/31 | 0+0 | Partially completed | P1 | 4 ticked; 25 limitations (ablations and tuning need new runs); 1 optional |
| #98 | open | Thesis 05 — Temporal valid | 20/24 | 0+0 | Partially completed | P1 | 20 ticked; 17 limitations; 2 not applicable |
| #99 | open | Thesis 06 — IMRaD synthesi | 2/35 | 0+0 | Requires human verification | P0 | 28 manuscript-review tasks: all now addressed in the manuscript, every owner approval pending; 2 superseded |
| #100 | open | Thesis 07 — Reproducibilit | 24/12 | 0+0 | Partially completed | P0 | 11 ticked; 2 limitations; 5 need owner decisions (release, DOI) |
| #101 | open | Thesis 06 — IMRaD synthesi | 19/0 | 0+1 | Partially completed | P0 | T372, T373, T378, T379 need owner attestation and the school's rules; criteria corrected to match (2026-12-10) |
| #102 | open | Thesis 08 — Optional resea | 0/22 | 0+0 | Not started | P3 | Optional extensions and deployment scenarios; outside mandatory scope |
| #103 | open | Thesis 07 — Reproducibilit | 8/15 | 0+0 | Partially completed | P1 | 1 ticked, 6 limitations, 2 owner or lock, 2 not applicable |
| #104 | open | Thesis 08 — Optional resea | 0/11 | 0+0 | Not started | P3 | Optional agentic extension A1 (status:if-time); not authorized |
| #105 | open | Thesis 08 — Optional resea | 0/11 | 0+0 | Not started | P3 | Optional agentic extension A2 |
| #106 | open | Thesis 08 — Optional resea | 0/12 | 0+0 | Not started | P3 | Optional agentic extension A3 |
| #107 | open | Thesis 08 — Optional resea | 0/12 | 0+0 | Not started | P3 | Optional agentic extension A4 |
| #108 | open | Thesis 08 — Optional resea | 0/11 | 0+0 | Not started | P3 | Optional agentic extension A5 |
| #109 | closed | Final Thesis Release | 22/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #110 | closed | Final Thesis Release | 15/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #111 | closed | Final Thesis Release | 14/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #112 | closed | Academic Publication and D | 15/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #116 | closed | Final Thesis Release | 11/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #129 | closed | Full-Corpus Evaluation | 2/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #131 | open | Full-Corpus Evaluation | 17/17 | 0+0 | Blocked | P0 | Pipeline-level study: 10 tasks need owner decisions (T424 addendum, T425 unit, T381-T387 scope) and any run needs the lifted lock |
| #133 | closed | Scientific Execution Engin | 4/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #134 | closed | Scientific Execution Engin | 4/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #135 | closed | Scientific Execution Engin | 2/0 | 0+3 | Completed and verified | - | closing evidence in merged work |
| #136 | closed | Scientific Execution Engin | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #137 | closed | Scientific Execution Engin | 3/0 | 0+5 | Completed and verified | - | closing evidence in merged work |
| #138 | closed | Scientific Execution Engin | 3/0 | 0+6 | Completed and verified | - | closing evidence in merged work |
| #139 | closed | Scientific Execution Engin | 2/0 | 0+5 | Completed and verified | - | closing evidence in merged work |
| #140 | open | Scientific Execution Engin | 0/2 | 0+0 | Partially completed | P1 | Per-group disposition exists for 235 groups (185 evaluated exploratorily); first criterion needs reserve groups evaluated, which the lock forbids |
| #141 | closed | Research Platform Validati | 3/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #142 | closed | Research Platform Validati | 3/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #143 | closed | Research Platform Validati | 3/0 | 0+5 | Completed and verified | - | closing evidence in merged work |
| #144 | closed | Research Platform Validati | 3/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #145 | closed | Research Platform Validati | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #146 | closed | Research Platform Validati | 3/0 | 0+4 | Completed and verified | - | closing evidence in merged work |
| #147 | closed | Research Platform Validati | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #148 | closed | Research Platform Validati | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #149 | closed | Research Platform Validati | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #150 | closed | Research Platform Validati | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #151 | closed | Research Platform Validati | 2/0 | 0+3 | Completed and verified | - | closing evidence in merged work |
| #152 | closed | Statistical Validation | 3/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #153 | closed | Statistical Validation | 2/0 | 0+5 | Completed and verified | - | closing evidence in merged work |
| #154 | closed | Statistical Validation | 2/0 | 0+2 | Completed and verified | - | closing evidence in merged work |
| #155 | closed | Platform 05 — MLOps, Profe | 2/0 | 1+1 | Completed and verified | - | closing evidence in merged work |
| #156 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #157 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+2 | Completed and verified | - | closing evidence in merged work |
| #158 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+2 | Completed and verified | - | closing evidence in merged work |
| #159 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #160 | closed | Platform 05 — MLOps, Profe | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #161 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #162 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #163 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #164 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+11 | Completed and verified | - | closing evidence in merged work |
| #165 | closed | Platform 05 — MLOps, Profe | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #166 | closed | Platform 05 — MLOps, Profe | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #167 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+3 | Completed and verified | - | closing evidence in merged work |
| #168 | closed | Platform 05 — MLOps, Profe | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #169 | closed | Platform 06 — Intelligent  | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #170 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #171 | closed | Platform 06 — Intelligent  | 2/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #172 | closed | Platform 06 — Intelligent  | 2/0 | 0+4 | Completed and verified | - | closing evidence in merged work |
| #173 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #174 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #175 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #176 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #177 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #178 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #179 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #180 | closed | Platform 06 — Intelligent  | 1/0 | 0+2 | Completed and verified | - | closing evidence in merged work |
| #181 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #182 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #183 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #184 | closed | Platform 06 — Intelligent  | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #185 | closed | Personal Thesis Explorer | 1/0 | 0+2 | Completed and verified | - | closing evidence in merged work |
| #186 | closed | Personal Thesis Explorer | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #187 | closed | Personal Thesis Explorer | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #188 | closed | Personal Thesis Explorer | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #189 | closed | Personal Thesis Explorer | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #190 | closed | Personal Thesis Explorer | 1/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #191 | open | Final Thesis Release | 2/0 | 0+0 | Partially completed | P1 | Tracker; closes when every child issue is closed or explicitly dispositioned by the owner |
| #200 | closed | Final Thesis Release | 1/1 | 0+2 | Completed and verified | - | workflow passes; owner approval of identifiers above T415 is an open decision (D3) |
| #258 | closed | Scientific Execution Engin | 5/0 | 1+2 | Completed and verified | - | closing evidence in merged work |
| #259 | closed | Personal Thesis Explorer | 0/4 | 1+1 | Superseded (in part) | - | private-deliverable decision and deck choice; tracked deliverables restored 2026-12-06 |
| #260 | open | Personal Thesis Explorer | 5/2 | 1+1 | Requires human verification | P1 | Local explorer built; GitHub Pages criterion superseded by the local-only policy; Safari, VoiceOver, projector and dark-theme checks not performed |
| #266 | open | Scientific Execution Engin | 4/2 | 0+0 | Blocked | P0 | Needs confirmatory runs (22 usable clusters of 416 required) and an owner authorization record; exploratory coverage 185 of 235 |
| #267 | open | Personal Thesis Explorer | 3/3 | 0+0 | Requires human verification | P1 | Local deliverables maintained; Safari and VoiceOver checks, projector check and second critique remain to be performed |
| #268 | closed | Statistical Validation | 4/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #269 | open | Full-Corpus Evaluation | 2/3 | 0+0 | Blocked | P0 | Reserve groups (32) unevaluated under the lock; 9 profile-only and 9 excluded with recorded reasons |
| #270 | closed | Scientific Execution Engin | 4/0 | 0+1 | Completed and verified | - | closing evidence in merged work |
| #271 | closed | Research Platform Validati | 2/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #272 | open | Academic Publication and D | 0/2 | 0+0 | Partially completed | P1 | Question bank, rehearsal guide and reference exist as local private notes; packaging checklist and human rehearsal outstanding |
| #278 | closed | Scientific Execution Engin | 6/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #279 | closed | Scientific Execution Engin | 6/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
| #285 | closed | Full-Corpus Evaluation | 12/0 | 0+0 | Completed and verified | - | closing evidence in merged work |
## 4. Milestone audit

| Milestone | Issues (open/closed) | Verdict |
|---|---|---|
| Thesis 01, Manuscript and methods corrections | 0/4 | Objective met (framing, detector definitions, dataset accounting, figures); closed 2026-12-10. Later manuscript work is tracked in Thesis 06 |
| Statistical Validation | 0/5 | Stays open: its Definition of Done names an independent review of #153; the review was model-assisted by policy (decision D11) |
| Full-Corpus Evaluation | 2/3 | Open: #131 and #269 are blocked by the lock and owner decisions |
| Scientific Results and Analysis | 0/0 | Overlaps Thesis 04 and Thesis 05 and holds no issue; stays open because its Definition of Done (results integrated from shared facts) is not yet met for ablations and temporal validity (decision D12) |
| Thesis 02 to Thesis 08 | 3,2,2,2,2,4,8 open | Open: every issue has unmet criteria with a recorded reason (sections 5 and 6) |
| Scientific Execution Engine | 2/11 | Open: #140, #266 blocked by the lock |
| Personal Thesis Explorer | 2/7 | Open: manual verification outstanding (#260, #267) |
| Academic Publication and Defense | 1/1 | Open: #272 |
| Final Thesis Release | 1/5 | Open: tracker #191 |
| Research Platform Validation, Platform 05, Platform 06 | 0/12, 0/14, 0/16 | Closed 2026-12-10: every issue closed with merged work; Research Platform Validation's Definition of Done (archived raw outputs) is met by `docs/thesis-remediation/evidence/platform-raw-2026-12-06/` |

Scientific milestones (Thesis 01 to 08, Statistical Validation, Full-Corpus Evaluation, Scientific Results) and technical platform milestones
(Scientific Execution Engine, Research Platform Validation, Platform 05, Platform 06, Personal Thesis Explorer) stay distinct. No unfinished work was moved to a new milestone.

## 5. Blocker register

A blocker is listed per requirement, not per category. "Independent work" states what was or can be done meanwhile.

| ID | Issue | Exact blocking requirement | Evidence | Part affected | Independent work | Action to resolve |
|---|---|---|---|---|---|---|
| B1 | #266, #269, #140 | Confirmatory runs need 416 independent clusters; 22 are unexposed and usable (deficit 394); execution needs an owner authorization record | `verification/d15_feasibility_review_2026-12-06.md` | Confirmatory execution and evaluation of 32 reserve groups only | Exploratory coverage, dispositions and reporting are done (185 of 235) | Owner decision D2: accept exploratory framing, or authorize outcome-blind acquisition under a record |
| B2 | #131 | T424 batch addendum not approved, T425 `relational_load` unit not registered, T381 to T387 scope | `verification/batch_pilot_addendum_proposal.md` | New batch-level runs and unit registration | Batch pilot (descriptive) is reported; operators implemented and tested | Owner decisions D2 and D4 |
| B3 | #84 | Independent attestation needs a second machine and authorization to transfer the repository | #84 body | Attestation only | Linux lock and mutation records are in `main` | Owner decision D7 |
| B4 | #80, #81, #82 | New runs outside the registered exploratory programs: tuning, isolated real-dataset timings, replay at the registering commit | issue bodies | The runs | Operational performance of E1 to E4 is measured and reported | Owner decision D5: authorize with a stated purpose, or record as future work |
| B5 | #100 | Release, DOI and new release (T337, T338, T339, T365) are external publications | volume 11 | Publication steps | Release evidence and manifests are in `main` | Owner decision D6 |
| B6 | #101 | Owner-attested funding, competing interests, integrity policy (T372, T373, T378) and the school's formatting rules (T379) | volume 11, #101 | Four tasks | Everything else of #101 is ticked | Owner decision D10: send the declarations and the rules |
| B7 | #99 | Owner approval of the manuscript against the 28 review tasks | `MANUSCRIPT_REVIEW_RECORD.md` | Approval only | All 28 are addressed in the text | Owner reads the manuscript and records approval or objections |
| B8 | #260, #267 | Human verification: Safari, VoiceOver, physical projector, dark theme and narrow widths, second critique | `ACCESSIBILITY_AUDIT_2026-12-04.md` | Verification only | Automated axe run reports 0 violations on the deck | Procedures in section 8 |
| B9 | #272 | Human rehearsal and packaging checklist | local notes | Rehearsal | Question bank and rehearsal guide exist | Owner rehearses; section 8 |
| B10 | #102, #104 to #108, #77, #78 | Optional extensions are outside the mandatory scope and unauthorized | `status:if-time` labels | Everything | None needed | Decision D9: keep as future work |

## 6. Owner decision register

Recommendations are advice and do not authorize anything. The longer dossier with options and trade-offs is kept in the private local notes.

| ID | Decision | Options | Recommended | Consequence of the recommendation | Authorization needed |
|---|---|---|---|---|---|
| D1 | Approve the manuscript corrections | approve / request changes | approve after reading | Closes the 28 review tasks | Owner statement |
| D2 | Claim scope: confirmation not feasible | (a) exploratory framing and future work; (b) authorize acquisition and a confirmatory protocol; (c) leave open | (a) | No result changes; narrows the title claim | Owner statement; (b) also needs a protocol amendment |
| D3 | Identifiers above T415 (#200) | T438+ for amendments and `M001` for upkeep / one series with a label | first | No renumbering | Owner statement |
| D4 | T424 and T425 | approve and run later / defer as future work / amend the batch claim | defer as future work | Two mandatory tasks closed by decision | Owner statement |
| D5 | The 94 limitation tasks and #80 to #82 | accept as stated limitations / authorize named runs | accept | Issues close with documented limits | Owner statement |
| D6 | Release, DOI, new release | do now / after defense / never | after defense | Release steps stay open | Owner action, external |
| D7 | Second-machine attestation | authorize transfer / decline | decline unless a supervisor requests it | #84 stays blocked or becomes future work | Owner action, external |
| D8 | Authorization-dependent requirements (T344, T404, T423, T428 and the outreach of T426) | authorize named actions / record as future work | record as future work | No external contact or spend | Owner statement |
| D9 | Optional Thesis 08 items | keep / close as future work | close as future work after D2 | Backlog shrinks honestly | Owner statement |
| D10 | Funding, competing interests, integrity declarations and the school's rules | supply / defer | supply | Unblocks T372, T373, T378, T379 | Owner attestation and document |
| D11 | Accept the model-assisted review for the Statistical Validation milestone | accept / require human review | accept | Milestone can close | Owner statement |
| D12 | Scientific Results and Analysis milestone | close as overlapping, or assign #97 and #98 to it | assign | Removes the overlap | Owner statement |

## 7. Test and CI runtime

The hosted `test` job took 54 minutes: FAST 26 min and the verifier-coverage step 25 min, the remainder setup, typing and pool preparation. The verifier
step re-ran the whole `not real and not fault` suite only to measure `verification/`. `make verify-fast` now measures `src/etl_benchmark`,
`experiments` and `verification` in one pytest run and exports the first two as `coverage.json` and the third as
`experiments/results/verifier_coverage.json`; `make verify-tools` enforces the unchanged 100 percent line and branch gate on the second export and writes the same evidence.
Selection, branch measurement and thresholds are unchanged. Other candidates, not changed without measurement: the fault-matrix tests that copy the code tree, the 11,467-line view test module,
and the 87 percent full disk (a 20 GB guard applies before expensive runs).

## 8. Manual verification procedures

None of these has been performed. Do not record a pass until it has been.

| Check | Issue | Equipment | Steps | Pass | Fail |
|---|---|---|---|---|---|
| Safari rendering of the deck and Explorer | #260, #267 | macOS with Safari | Build with `make slides`; open `slides/` output and the Explorer (`private/explorer`, port 5317); step through every slide and view; resize to 1280 and 390 px wide | No clipped text, no missing fonts or figures, animations run, no console errors | Any clipped, missing or broken element |
| VoiceOver pass | #260, #267 | macOS VoiceOver | Navigate the deck and Explorer by headings and landmarks; read each chart's text alternative | Every slide title, chart and control is announced meaningfully, focus order follows reading order | Unlabelled control, focus trap, or chart with no description |
| Physical projector | #267 | The defense projector and cable | Present the full deck full-screen at the room resolution; check contrast of the cobalt palette and the smallest text from the back row | Smallest text readable, no colour loss, build animations acceptable | Illegible text or lost contrast |
| Explorer dark theme and narrow widths | #260 | Browser and devtools | Toggle the dark theme and test 320, 390, 768 px | No overflow, charts legible | Overflow or illegible chart |
| Second critique pass over the narrative | #267 | A reader other than the author | Read the deck against the manuscript, list unsupported claims | No unsupported claim | Any unsupported claim |
| Rehearsal | #272 | A listener | Run `REHEARSAL_GUIDE.md` against the question bank, timed | Within the allotted time and every claim traceable | Over time or untraceable claim |

## 9. Roadmap

No academic deadline is recorded in the repository; none is invented here.

**Before submission (mandatory)**
1. D10 declarations and the school's rules (#101): P0.
2. D1 manuscript approval and D2 claim scope (#99, #266, #269): P0.
3. D3, D4, D5 records so that #131, #93 to #98, #103 can close with documented dispositions: P1.
4. D6 release decisions (#100) and the tracker #191: P1.

**Before the defense**
5. Manual verification in section 8 (#260, #267): P1.
6. Rehearsal and packaging (#272): P1.

**Valuable, not essential (P2)**
7. #80 tuning study, #81 isolated timings, #82 replay, each only after a stated research purpose and authorization.
8. Further reduction of CI time by measuring the slowest test modules.

**Future research outside the thesis (P3)**
9. Confirmatory study with an outcome-blind sample of 416 clusters; batch-level study (T424, T425); optional Thesis 08 items (#102, #104 to #108, #77, #78).

Assessment: the thesis is not yet ready for submission and not yet ready for defense. Submission needs owner declarations, approval of the manuscript and a decision on claim scope.
Defense needs the manual checks and a rehearsal. The exploratory evidence base (185 of 235 groups, E1 to E4, F1, S1) is complete within its stated limits, and no confirmatory claim is made.

## 10. Second pass (2026-12-10, after the adversarial manuscript review)

Evidence class: model-assisted; not independent human review.

- **Manuscript.** An adversarial model review found two critical defects (design-time allocation presented as executed use; incomplete disclosure of the language-model role in the design decisions) and seven substantial ones. Dispositions are in `MANUSCRIPT_REVIEW_RECORD.md`. The retired-wording test in `tests/test_deliverable_consistency.py` banned the phrase "independent human review" even in a negated disclosure; it now bans only positive uses, so the manuscript can state that no independent human review took place.
- **Dead-code sweep.** No Python module under `src`, `research`, `experiments`, `verification` or `platform` is unreferenced by non-test code, Makefile, workflow or script (`platform/overhead_check.py` is a documented CLI), and a text match found no declared dependency without a reference (a coarse heuristic: the declaration itself can count as a use, vulture was not installed, and no artefact of the method was kept). Forty-one public functions and classes are referenced only by tests (for example in `research/batch_statistics.py`, `verification/evidence_schema.py` and `research/fusion_analysis.py`). They sit inside the governed mutation scope, so removing them changes bound mutation evidence; they were left in place and listed as optional work (roadmap C). No tracked evidence, dataset, protocol or archive was removed. The untracked `experiments/results/cardio-env-audit/` and `pool_train_only_replay/` are evidence and were left alone.
- **Closure challenge.** Closed issues #3 to #54 still carry unticked boxes. #2 to #47 were reconciled on 2026-12-06. #48 to #54 were not in that scope; their closing comments (#51, #52, #53 read in full) cite the merged pull request, the hosted certification runs and the findings, so the closures stand. The unticked boxes are a bookkeeping gap, not missing work. No issue was reopened.
- **Platform.** The `platform`, `faults`, `slides` and `website` jobs passed on #292 and #294; #293 failed once on the hash-pinned legacy manuscript, which was restored. The platform objectives were compared with the issue register only; no end-to-end re-execution of the live stack was done in this pass.
- **Owner material.** `OWNER_DECISIONS_AND_VERIFICATION_2026-12-10.md` supersedes sections 6 and 8, which are kept as the register of 2026-12-10, as the single owner document: recommended claim scope, D1 to D12, the D10 factual questions, the manual checklist and the A to D roadmap.

## 11. Governance, Explorer and live platform (2026-12-10, final pass)

Evidence class: model-assisted; not human review.

- **GitHub.** All 31 open issues now carry one roadmap label (`roadmap:A-before-submission`, `B-before-defense`, `C-optional`, `D-future`) and one status label (`awaiting-owner`, `awaiting-human-check`, `blocked-lock`), `status:needs-audit` was removed, and each body starts with a marked block (category, status, owner decision, blocker, next action) that links to the owner document. Counts: A 15 (#99, #101, #266, #269, #140, #131, #83, #93 to #98, #103, #191), B 4 (#100, #260, #267, #272), C 3 (#80 to #82), D 9 (#84, #102, #104 to #108, #77, #78). No issue was created: every requirement already had an issue. No issue was closed or reopened, and no milestone was closed. Statistical Validation (0 open) stays open for D11 and Scientific Results and Analysis (empty) stays open for D12, as no owner decision exists.
- **Explorer (local, untracked).** The capacity statements now give the registered 22 and 394 and the corrected at most 21 eligible and deficit of at least 395; the Corpus page states that cohorts are design-time roles and gives the pilot and E1 counts; the Limits page discloses the delegation, the model-assisted writing and review, the absence of independent human review, and the pending attestations. Type check, 89 unit tests, the exporter data check, the production build and the browser QA (0 issues) pass. This is not native Safari or VoiceOver.
- **Slides.** The status slide note gives the corrected eligibility; `qa.py` layout, motion and axe pass (0 violations) and the 69-page PDF was re-rendered.
- **Live platform.** With the local Docker engine and the already built images, `platform/smoke.sh` passed for core, elt, etl, aiops, analytics, relational, mlops, observability and orchestration, and `platform/e2e_check.sh` passed all 11 observability steps with drills and correlations (traces in Tempo, metrics in Prometheus, logs in Loki, Grafana panels, collector stop and restart). Findings: the aiops profile prints `config file not found: drain3.ini` and falls back to defaults; the end-to-end check notes that Spark metrics and a PostgreSQL exporter are not configured. Neither was changed. Resources: images total roughly 20 GB, the host had 51 GB free, and every stack was torn down by the scripts. Not exercised: acquisition from the live public sources (it needs network access and authorization) and any new scientific run.
- **Cleanup.** The dead-code sweep and dependency check of section 10 stand; the three merged working branches were deleted locally with `-d`. Remote branches are removed by the merge hook.
