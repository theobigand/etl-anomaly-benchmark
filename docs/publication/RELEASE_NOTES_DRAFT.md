# v1.0.0-rc.1: thesis snapshot (draft, not published)

Code, protocols and aggregate results behind the master's thesis *When Detector Rankings Change in ETL Data Quality Benchmarks: Fault Mechanisms, Information Access, and Alert Budgets*.

## Contents

- Detectors, injection operators, evaluation protocols and study specifications.
- Aggregate results and study reports, with the negative results.
- A data platform on synthetic data: ELT, orchestration, observability, incident analysis.

## Main finding, exploratory

On the same stored runs, rules lead classical detectors by 18.8 points on family averages, by -0.1 when each family's
member is chosen on other tables, and trail by 4.7 when the best member is picked afterwards. Faults are injected, the
sources are public tables, and no confirmatory study was run.

## Limits

- **This is not a certified release.** `make verify-release` rejects it: see `docs/publication/README.md`.
- No independent reproduction.
- Datasets are not included; each is obtained from its provider under its own terms.
- No result on natural ETL faults.
