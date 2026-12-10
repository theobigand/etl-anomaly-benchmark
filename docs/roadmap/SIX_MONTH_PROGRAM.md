# Six-month program, 2026-12-11 to 2027-06-11

Status: planning record created 2026-12-11 from the owner brief. It supersedes the milestone layout of `ROADMAP.md` for new work; historical
milestones stay attached to closed issues. Counts come from `docs/maintenance/traceability/` (task matrix, `issue_plan_new.json`,
`issue_plan_existing.json`). Estimates are untested planning ranges, not commitments.

## Milestones, windows and dependencies

| Milestone | Window | Depends on | New issues | Existing issues | Open task rows |
|---|---|---|---:|---|---:|
| M01 Strategic Reconciliation | Dec 11 to Jan 10 | none | 2 | #102, #191 | 0 |
| M02 Architecture Rebuild | Dec 11 to Feb 10 | M01 | 9 | none | 0 |
| M03 Scientific Foundations | Jan 11 to Mar 10 | M01 | 3 | none | 69 (verification of ticked tasks, R-02) |
| M04 Dataset Engineering | Jan 11 to Apr 10 | M03 | 4 | #77, #140, #266, #269 | 3 |
| M05 Experimental Engine | Jan 11 to Mar 10 | M02 | 6 | #78, #80, #81, #82, #98, #131 | 63 |
| M06 Detector Ecosystem | Feb 11 to Mar 31 | M05 | 3 | #95 | 36 |
| M07 Fault Engineering | Feb 11 to Mar 31 | M05 | 2 | #96 | 43 |
| M08 Adaptive Intelligence | Mar 11 to Apr 30 | M06, M09 (ST-02) | 3 | #97 | 16 |
| M09 Statistical and Confirmatory Research | Mar 11 to May 31 | M05 | 3 | #83, #93, #94 | 24 |
| M10 Industrial Data Engineering | Mar 11 to May 10 | M02 | 7 | none | 4 |
| M11 Data and System Observability | Apr 11 to May 10 | M10 | 3 | none | 0 |
| M12 MLOps Lifecycle | Apr 11 to May 31 | M11 | 2 | none | 2 |
| M13 AIOps Benchmark | Apr 11 to May 31 | M11 | 3 | none | 3 |
| M14 Agentic Systems | May 1 to May 31 | M12, M13 | 2 | #104 to #108 | 0 |
| M15 Analytics and BI | May 1 to Jun 5 | M10 | 3 | none | 0 |
| M16 Explorer and Design System | Feb 11 to Jun 5 | M09 (ST-02) | 3 | #260, #267 | 0 |
| M17 Documentation and Reproducibility | continuous, gate Jun 5 | all | 3 | #84, #100, #103 | 43 |
| M18 Scientific Publication | continuous, gate Jun 11 | M09, M16, M17 | 3 | #99, #101, #259, #272 | 39 |

64 new issues and 32 existing ones are mapped. Closed historical issues keep their original milestones.

## Month plan (the brief's calendar, with first-assignment status)

| Month | Plan | State on 2026-12-11 |
|---|---|---|
| 1 (Dec 11 to Jan 10) | Reconcile, verify baseline and archive, design architecture, restructure GitHub, foundations, CI and security basics | Matrix, archive with restore check, DR-0001 to DR-0003, boundary ratchet and migration plan done in the first assignment; GitHub restructuring applied after merge; typed contracts, config, security audit next |
| 2 | Literature review, taxonomy, targeted acquisition plan, protocols, engine migration, pilots | not started |
| 3 | Detector ecosystem, AutoML, independent injectors, sensitivity, batch, micro-batch, streaming, cost campaigns | not started |
| 4 | Exploratory statistics, performance maps, selector, fusion, event-driven platform | not started |
| 5 | Observability, MLOps, AIOps, agents, confirmatory readiness | not started |
| 6 | Remaining campaigns, integration, BI and Explorer, package, manuscripts, presentations, portfolio | not started |

Outcome-blind acquisition (D-01) and the literature review (F-01) start in month 1 or 2 because everything scientific waits on them.

## Capacity estimate

Method: effort ranges in agent working days per milestone, anchored on observed throughput (57 platform issues in four days, 2026-11-26 to 29, mostly
documentation and synthetic checks; E1 to E4 executed in three days once the executor existed) and discounted for gates (local suite about 11 minutes,
hosted `test` job about 28 minutes), review rounds and the 16 GB host.

| Milestones | Agent days |
|---|---|
| M01, M02, M17 | 24 to 37 |
| M03, M04 | 35 to 60 |
| M05 to M09 | 69 to 113 |
| M10 to M15 | 67 to 108 |
| M14, M16, M18 | 35 to 59 |
| Total | 222 to 363 (overlaps counted once) |

The window holds about 130 working days. The plan therefore does not fit a single sequential stream. It needs two to three overlapping streams (engineering,
science, deliverables) after the foundations are stable, and it still leaves little slack. This is the result of the inventory, not a reason to drop work:
the overdue risk is stated here and re-estimated at each milestone gate.

## Obligations that cannot be completed by effort alone

| Obligation | Why | Handling |
|---|---|---|
| Confirmation of the registered contrast (416 clusters, at most 21 eligible) | Needs outcome-blind acquisition of hundreds of independent clusters (months) and an authorization record | ST-03 designs a per-mechanism program; no retroactive confirmation |
| Real ETL incident evidence, real operational telemetry for AIOps | No public source found so far (T426); partner data are external | D-04 keeps searching; synthetic, injected and real evidence stay separate |
| Independent attestation (second machine), independent human review | Needs a person or a second device | Owner dependent; never simulated |
| Declarations, school rules, manual accessibility and projector checks, rehearsal | Owner facts and physical devices | Preserved as owner obligations |
| Independent backup | Needs a separate authorized device | Owner action |
| Release, DOI, preprint, visibility change, paid tools | Outward-facing | Owner approval first |

## Owner-only decisions pending

D1 to D12 of `OWNER_DECISIONS_AND_VERIFICATION_2026-12-10.md` remain open unless the brief of 2026-12-11 already answers them
(it adopts the formerly optional research directions and the local-only rule). The S-series of the strategic retrospective is superseded by the
issue plan: S01 to S06, S08 to S10, S12, S17, S18, S19 and S20 are now issues in M05 to M14; S07 continues in D-04; S11 and S14a become OB-03 and EX-03.
S13 (live acquisition) and S15, S16, S21 stay recorded without an issue until an owner decision.

## Exact next executable scope

1. Merge the reconciliation pull requests; apply the GitHub restructuring (milestones, issue bodies, reopening, new issues).
2. M02: typed contracts (A-03), configuration and resource guard (A-04, A-09), security audit (A-07).
3. M03/M04: dated search protocol for the literature refresh (F-01) and the outcome-blind coverage-target table (D-01); no acquisition before the table is committed.
4. M09: dated analysis note for the exploratory analyses of E1 to E4 and F1 (ST-02) before any number is read.
5. R-02: stratified verification sample of the 167 ticked-but-unverified tasks and repair of the 34 broken evidence pointers.
