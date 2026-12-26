# Software checks

Run `make env`, then `source .venv/bin/activate`. All commands run from the repository root. These checks
show that the software behaves as its tests state. They do not show that a scientific conclusion is valid.

| Command | What it does |
| --- | --- |
| `make verify-affected` | only the tests a change can affect |
| `make verify-fast` | lint and offline tests with line and branch coverage |
| `make verify-gate` | lint and workflow checks, in seconds; CI runs them first |
| `make verify-types` | mypy at the version pinned in CI |
| `make verify-preprocessing` | the frozen-partition preparation, with three deliberate leakage defects |
| `make verify-faults` | scientific defects applied to a temporary copy; each must fail a test |
| `make verify-real` | the three local example datasets match their sizes, labels and checksums |
| `make verify-reproduce` | controlled reproduction of the Cardio results ([reproducibility](reproducibility.md)) |
| `make verify-tools` | coverage of `verification/` itself |
| `make mutation-focus MODULE=research.<module>` | mutation testing of one changed module |

Archived results, tables, figures and run records are under `evidence/`, with their manifest.
[`outputs.md`](outputs.md) describes the archived outputs and [`claims.json`](claims.json) ties the quoted
software figures to the runs that produced them. Dated study protocols and results are in
[`studies/`](studies/) and [`../docs/roadmap/`](../docs/roadmap/).
