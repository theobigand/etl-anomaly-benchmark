# Platform consolidation and roadmap state, 2026-12-25

Engineering on synthetic data. No scientific run, no protected material, no publication.

## Delivered

| Capability | Where |
|---|---|
| One demonstration entry point with selective stages and bounded cleanup | `platform/demo.sh` |
| Optional BI surface over the warehouse | [DR-0010](../architecture/decisions/DR-0010-business-intelligence.md) |
| Bounded research-support assistant with a fixed evaluation | [DR-0011](../architecture/decisions/DR-0011-research-assistant.md) |
| Assessment of LLM-generated constraints: not started | [assessment](../research/AGENTIC_CONSTRAINTS_ASSESSMENT.md) |
| Current architecture and generated references | [PLATFORM](../architecture/PLATFORM.md), [reference/](../reference) |
| Separation plan, deferred migration | [SEPARATION_PLAN](../architecture/SEPARATION_PLAN.md), [MIGRATION_PLAN](../architecture/MIGRATION_PLAN.md) |

One defect was found by the demonstration and fixed: two workflows triggered together failed because both wrote
the warehouse file; its writers now take a lock.

## Final delivery verification, same day

Every demonstration stage was run from a fresh clone. Defects found and fixed: cleanup could remove containers
it had not created and reached other copies' projects; the tracing stage removed the shared `etl-platform`
project; SQL Lab could read and write files inside its container; an unreachable model client ended in a
traceback; some counts of the manuscript and decks were typed by hand.

## Open issues after this round

| Issue | State | What is missing |
|---|---|---|
| #104 assessment of the agentic extension | completed | - |
| #319 separation plan | completed (plan); the separation itself is an owner decision | - |
| #323 architecture documentation and references | completed | - |
| #334 research-support agent | completed as a bounded assistant | human comparison is not measured |
| #350 BI tool | completed | - |
| #307 generation pipeline | completed by the final verification | dated single statements stay typed |
| #327 package migration | deferred until after submission | the moves and their replays |
| #306, #313 reading tools and design system | outside this repository since the cleanup; owner of that work decides | their own verification |
| #329 excluded structures | deferred research | protocols for the excluded structures |
| #331 confirmatory programme | blocked by an owner decision | sizing and authorization |
| #362 operational remediation agent | deferred | a qualified detector and authorized evidence |
| #493 independent operational evidence | deferred | an independent author or authorized data |
| #272, #315, #325 defence, manuscript, preprint | blocked by owner actions | reading, rehearsal, school rules, declarations, publication decision |

## Not mutation-measured

The new code is in `platform/` and `tools/`, outside the governed research and verification roots. It is covered
by unit tests and by the live runs above; no mutation score is claimed for it.
