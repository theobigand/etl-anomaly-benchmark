# DR-0001: Modular monorepo with explicit domains and a dependency ratchet

Status: accepted, 2026-12-11 (owner brief of the same date). Enforced by `tools/boundaries.py`, configured in `docs/architecture/boundaries.json`.

## Context

`research/` holds 152 flat modules with 292 internal imports; `src/etl_benchmark` (23 modules), `experiments/` (10) and `verification/` (28)
sit beside it. Nothing states which module may depend on which. The platform (observability, industrial ELT, AIOps) and the scientific
instrument share the namespace although they are separate systems by design. Moving files first would change evidence bindings (DR-0002).

## Decision

1. One repository, thirteen domains, assigned by exclusive path patterns (a module matching two domains is an error):

| Domain | Modules | Role |
|---|---:|---|
| contracts | 1 | versioned typed contracts (`contracts/`), no project imports; every domain may import them |
| kernel | 23 | `src/etl_benchmark`: pipeline, detectors, splits, metrics; no project imports |
| fingerprint | 7 | `experiments/*.py` bound by the scientific fingerprint (recipe 2) |
| datasets | 33 | acquisition, catalog, registry, readiness, ledgers, pools |
| detectors | 9 | detector adapters, rule and schema baselines, deep support |
| faults | 14 | injection operators and fault protocols |
| engine | 13 | protocol engine, unit executor, campaign runner, typed benchmarks |
| statistics | 31 | inference, alert budgets, analyses and result summaries |
| verification | 31 | gates, provenance, mutation governance, claims |
| observability | 12 | logging, tracing, metrics, telemetry archives |
| industrial | 8 | ELT, dbt, Spark, PostgreSQL, quality suites |
| aiops | 13 | operational corpus, models, incidents, fusion |
| publication | 13 | paper tables, facts, Explorer export, dashboard |

2. Allowed direction (lower to higher): contracts, kernel < fingerprint < datasets, detectors < faults < engine < statistics < verification;
   observability < industrial, aiops; publication may read everything and nothing may read publication.
   The scientific domains and the platform domains do not import each other (shared run identifiers are the only coupling).
3. Ratchet: existing violations are listed in `baseline` (55 edges on 2026-12-11, mostly datasets/detectors/faults/engine mutual use).
   A new violation, an unassigned module, a double assignment or a baseline entry that no longer occurs fails `make lint`.
   The baseline can only shrink. Each entry is a candidate for a facade or a move (DR-0002).
4. `tools/` holds repository tooling outside the governed mutation roots (the roots test pins the four governed roots).
   Justification: no scientific output, deterministic, stdlib only, covered by behavioural tests. Anything that produces scientific
   evidence stays in `research/` or `verification/` and enters the governed scope.

## Alternatives considered

- Move modules into packages now: rejected, evidence records bind source paths and hashes (DR-0002).
- `import-linter` or `pydeps`: rejected, a 120-line stdlib checker covers the need without a new dependency and reads the repository's own domain model.
- Folder-per-domain without a checker: rejected, it cannot stop regressions.

## Consequences

Domains are logical until DR-0002 steps move code. The first-pass map is imperfect (for example `rule_baselines` imports the unit runner);
the baseline records exactly where. Changing a pattern is a reviewed change to `boundaries.json`.

## Verification and rollback

`python -m tools.boundaries` (also in `make lint`) and `tests/test_boundaries.py`. Rollback: remove the `python -m tools.boundaries` line from the Makefile.
