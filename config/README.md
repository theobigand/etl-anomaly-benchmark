# Configuration

Three kinds of configuration stay apart.

| Kind | Where | Changes when |
|---|---|---|
| Platform and tooling settings (resource budgets, scratch, compose profiles, log level) | `config/defaults.toml`, `config/environments/<name>.toml` | the host or the environment changes |
| Scientific protocol parameters (seeds, budgets, severities, splits, preprocessing) | the registered protocol and `ExecutionConfig` in `research/unit_executor.py`; the run digest binds them | never silently: a change is an amendment with a new digest |
| Secrets (database and dashboard passwords, tokens) | the process environment or an untracked `.env.local`; names in `.env.example` | per machine; never in a tracked file |

Precedence, lowest to highest: `defaults.toml`, `environments/<name>.toml` (`ETLB_ENV`, default `local`), environment variables `ETLB_<SECTION>__<KEY>` (for example `ETLB_RESOURCES__MAX_WORKERS=1`).
`python -m tools.settings [--env NAME]` prints the resolved settings. The loader rejects an unknown section or key and a key whose name looks like a secret, so a typo or a pasted credential fails instead of being ignored.
Docker Compose profiles keep their own file (`platform/compose.yaml`); the environments list which profiles to start. Compose reads secrets from the environment and refuses to start without them.

## Bounded runs

`python -m tools.scratch [--env NAME] -- COMMAND ...` refuses to start below the disk and memory floors, runs the command with `TMPDIR` set to a private scratch directory, stops it when that directory exceeds `scratch_budget_gb`, removes the directory after a success and keeps it after a failure or an over-budget stop. It deletes only directories it created (marker file `.etlb-scratch`) and never touches `experiments/results`, `verification/evidence`, datasets or `scientific-artifacts`. `tools.scratch.bounded_copytree` refuses to copy protected evidence into a workspace and any tree above a size limit.
`ResourceBudget.workers_for(available_ram, cpu_count)` (`contracts/resources.py`) gives the number of workers a scheduler may start: bounded by `max_workers`, by cores minus one and by memory above the floor; 0 means do not start.
Resume after an interruption: the unit executor writes `result.json` last, so a configuration whose directory holds it is skipped on the next call; attempt logs are append-only (see `research/pilot_runner.py`).
