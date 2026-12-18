# Hosted mutation diagnostics, 2026-12-18

Two single-shard diagnostic runs of the hosted mutation controller on `main` at `9faa9224` (run 50286929610 with `verification/mutation_shards.py`, run 50298533303 with `verification/mutation_run.py`). Both ended with native exit code 0 and recorded killed and survived verdicts for every mutant of the modules the plan assigns to the diagnostic shard. All ten modules are at or above their level threshold on the hosted Linux runner (`summary.json`).

What this is. The controller executed the native mutation engine on one shard each, with fresh mutants and no shard cache. It corroborates the local focused records for those ten modules on a second platform.

What this is not. It is not a formal certification: no full sharded campaign ran at a release commit, no shard cache binds the verdicts to the policy, and the verdicts are not attested by the release gate. The modules changed by the row-operator work (`research/protocol_engine.py`, `research/unit_executor.py`) were in neither shard; their evidence stays the local focused record `focused-row-operators-2026-12-12`.

Why the earlier hosted runs had no verdicts. The native statistics run failed before any mutant was executed, three times for three separate causes, each fixed in the repository: the sandbox lacked `contracts`, `tools` and `config` (#383), lacked `platform` (#384), and the manuscript generators run by a test failed under the statistics environment (#387). No survivor was excluded or marked equivalent.

Survivors. The two lowest margins are `research/relational_units.py` (95.53 against 95) and `research/operational_figures.py` (92.22 against 90); both pass without any exclusion. Survivor names are in the run artifacts (`mutants/attempts/*/native.log` and the evidence files of each run, retained 90 days).
