# DR-0001: Modular monorepo with explicit domains and a dependency ratchet

Status: accepted, 2026-12-11 (owner brief of the same date). Enforced by `tools/boundaries.py`, configured in `docs/architecture/boundaries.json`.

## Context

`research/` holds 152 flat modules with 292 internal imports; `src/etl_benchmark` (23 modules), `experiments/` (10) and `verification/` (22)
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
| publication | 13 | paper tables, facts, reading tools export, dashboard |

2. Allowed direction (lower to higher): contracts, kernel < fingerprint < datasets, detectors < faults < engine < statistics < verification;
   observability < industrial, aiops; publication may read everything and nothing may read publication.
   Scientific and platform domains are separate except for the engine, which may use observability (run events and traces); a few historical crossings in both directions sit in the baseline.
3. Ratchet: existing violations are listed in `baseline` (56 edges on 2026-12-11, mostly datasets/detectors/faults/engine mutual use).
   A new violation, an unassigned module, a double assignment, a baseline entry that no longer occurs or an entry without a reason and a ticket fails `make lint`.
   The baseline is meant to shrink and every entry names its ticket. Each entry is a candidate for a facade or a move (DR-0002).
4. `tools/` holds repository tooling outside the governed mutation roots (the roots test pins the four governed roots).
   `contracts/` is also outside the governed roots (type definitions only, covered by contract tests).
   Justification: no scientific output, deterministic, stdlib only, covered by behavioural tests; the GitHub write path of `tools/github_plan.py` is network code with unit-tested planning and rendering but no network test. Anything that produces scientific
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

## Known limits of the checker

Resolved on 2026-12-11 after the independent review: relative imports, imports of a package through its `__init__.py` (the files are scanned and assigned), literal dynamic imports, bare imports across folders when the importer inserts a folder in `sys.path`, and the `platform/` and `slides/` folders. Baseline entries are individual importer/imported pairs with a reason and a ticket; the check fails on an entry without them, on one that no longer occurs, and on any new pair, so exchanging one violation for another is caught.
Not resolved: computed dynamic imports (`src/etl_benchmark/quality/deep.py`, `ml.py`, `research/unit_executor.py` read a module name from configuration; the check prints them as notes), conditional installation of optional packages, and folders outside the scanned roots (`site/`, `tools/`). A reviewer can still edit the baseline together with the code; the entry must then carry a reason and a ticket, which makes the exception visible in the diff.
