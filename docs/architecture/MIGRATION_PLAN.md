# Migration plan and recovery

Governing records: DR-0001 (domains) and DR-0002 (additive migration). This plan lists what changes, in what order, how each step is verified and
how it is undone. Dates are targets of the six-month program (`docs/roadmap/SIX_MONTH_PROGRAM.md`).

| Step | Window | Change | Verification | Rollback |
|---|---|---|---|---|
| 0 | 2026-12-11 | `tools/boundaries.py`, `boundaries.json` (55 baselined edges), `make lint` hook | `tests/test_boundaries.py`; `python -m tools.boundaries` ok | drop the Makefile line |
| 1 | by 2027-01-10 | Typed contracts with conformance tests (issue A-03) | tests; fingerprint unchanged; one replay | revert merge |
| 2 | by 2027-01-10 | Configuration model, resource guard (A-04, A-09) | fail-closed tests; guard refusal recorded | revert merge |
| 3 | January 2027 | Platform domains behind facades (observability, industrial, aiops) | boundary check; platform smoke and e2e check | revert merge |
| 4 | February 2027 | Scientific domains: facades and moves, baseline shrinks | replay of one registered study; mutation records rebound | revert merge; archive restore for outputs |
| 5 | March 2027 | Statistics, verification, publication facades | replay; consistency tests; rebuilt paper and slides | revert merge |
| 6 | milestone gate | Remove old import paths after one cycle | full local gate | revert merge |

Pre-step checklist (each of steps 3 to 6): `git status` clean apart from known untracked directories; `../scientific-artifacts/make-manifest.sh verify` and the E4
manifest verify; `../scientific-archive-2026-12-11/restore-check.sh` passes; free disk at least 20 GB; full tests green before the change.

Recovery from a failed step: revert the merge commit; re-run the checklist; if an output was altered, restore it from the archive with
`rsync -a --ignore-existing` as written in the archive's `RESTORE.md` and compare against `MANIFEST.sha256`. Never force-push and never rewrite history.

Independent backup: the archive and both stores share the internal disk. A physically separate, authorized device is an owner action
(see `docs/maintenance/ARCHIVE_PROTECTION_2026-12-11.md`).

## State on 2026-12-25 (#327): remaining moves deferred

Step 0 is in place (`tools/boundaries.py`, run by `make lint`). The remaining package moves (steps 1 to 6) are
deferred until after submission: moving fingerprinted or evidence-bound modules needs a replay per step, gives no
new capability, and adds risk while the academic handover refers to the current paths. Old import paths are the
only paths, so nothing is half-migrated.

## Decision on 2026-12-26 (#327): package migration not planned

The remaining moves (steps 1 to 6) will not be carried out, and #327 is closed as not planned. The owner approved this.

- Capability: none added; the moves only change where code lives.
- Maintainability and risk: the property that matters, no dependency from the scientific core to platform code, is already
  checked on every `make lint` by `tools/boundaries.py` against `boundaries.json`, with the known edges recorded.
- Cost: moving fingerprinted or evidence-bound modules needs a replay and a rebinding of mutation records per step, and
  changes paths that the manuscript and handover material name.

The table above is kept as the record of the plan. It can be reopened if a module has to change for another reason and the
boundary check is no longer enough.

