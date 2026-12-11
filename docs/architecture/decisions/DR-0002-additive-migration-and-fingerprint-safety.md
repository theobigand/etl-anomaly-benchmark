# DR-0002: Additive, reversible migration that keeps scientific bindings valid

Status: accepted, 2026-12-11.

## Context (verified in the repository)

- The scientific fingerprint, recipe 2 (`experiments/provenance.py`), hashes `src/**/*.py`, `experiments/*.py` except three verification-only
  scripts, the result functions of `experiments/provenance.py`, `environment.yml` and the `[project]` table of `pyproject.toml`.
  Any byte change or move there changes the fingerprint of every future run. `research/` is not in the fingerprint.
- Evidence binds source paths: `verification/mutation_risk_policy.json` lists units by path, measurement records carry `source_sha256`,
  study registrations name modules, and the replay scripts in the durable store run frozen snapshots (`replay-src-*`) at the registering commit.
- The roots test pins the governed mutation roots to `src/etl_benchmark`, `experiments`, `research`, `verification`.

## Decision

1. All of `src/` (the fingerprint hashes `src/**/*.py`; a new package there changes every future fingerprint) and `experiments/*.py` are frozen for the migration: no move, no edit, no new file. New kernel behaviour goes into
   new modules under a new domain package and reaches the kernel only through its public interface.
2. Migration is additive: a step adds a typed contract or a domain package and a compatibility facade; old import paths keep working for
   one release cycle; deleting an old path is a later, separate step.
3. One domain per pull request. Each step must show: boundary check green (baseline not larger), full test run, the replay of one registered
   study at its registering commit reproducing its fingerprint (reproduction check, never a restamp), and a rollback note.
4. A step that edits a governed `research/` or `verification/` module follows the new-module checklist (policy entry, shard weight, measurement record,
   formatting) and rebinds the affected `source_sha256` honestly, with the mutation evidence reused when the cache is valid.
5. Raw evidence stays where it is. The archive of 2026-12-11 and the two durable stores are addressed by their old paths; nothing needs re-mapping.

## Order of steps

| Step | Content | Gate |
|---|---|---|
| 0 | Boundary ratchet and domain map (this change) | tests, lint |
| 1 | Typed contracts (detector, protocol, operator, dataset record) with conformance tests over current implementations | tests; fingerprint unchanged |
| 2 | Configuration model for resources and run specs (new module, no change to registered specs) | tests |
| 3 | Domain package `platform_*` for observability, industrial, aiops facades (no scientific import) | boundary check; platform smoke |
| 4 | Scientific domains: datasets, faults, detectors, engine facades; shrink the baseline | replay of one study |
| 5 | Statistics, verification and publication facades | replay; consistency tests |
| 6 | Retire old import paths after one cycle | full gate at the milestone |

## Recovery

A failed step is reverted with `git revert` of its merge commit (history is never rewritten). The archive
`scientific-archive-2026-12-11/` and the store manifests (`make-manifest.sh verify`) are re-verified before and after steps 4 and 5.
