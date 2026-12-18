# Registration of the D7 and D10 operators in the P-TAB engine path (exploratory), 2026-12-12

Status: engineering integration with a synthetic execution record. No scientific run was made and no result is claimed.

## What was registered

| Operator | Taxonomy leaf | Engine name | Unit | Ground truth | Severity |
|---|---|---|---|---|---|
| `injection_rows.disguised_missing` | D7 disguised missing value | `P-TAB` / `disguised_missing` | row (the changed cell is recoverable from the diff) | row ids where one numeric cell now holds a sentinel its column never otherwise holds | none (configuration value 0) |
| `injection_rows.misaligned_fields` | D10 misaligned or swapped fields | `P-TAB` / `misaligned_fields` | row | row ids where two numeric columns exchanged their values | none (configuration value 0) |

Both run after the partition, on the test partition only, like the registered operators. They touch numeric, non-boolean columns; other columns are never changed. A table with fewer than one (D7) or two (D10) numeric columns, or more faults than rows, is refused as inapplicable. The default operator of every registered study stays `registered`, so no configuration digest, partition, seed or stored result of an existing study changes.

## Severity

D7 and D10 have no magnitude. The configuration rule is now: an operator in `protocol_engine.SEVERITYLESS` (`registered`, `disguised_missing`, `misaligned_fields`) has severity 0; any other needs a positive severity. The rule for the existing operators is unchanged.

## Exposure decision (exploratory, under the existing delegation)

- Allowed: synthetic fixtures and the already exposed exploratory corpus, in descriptive or exploratory runs.
- Not allowed: reserved partitions, protected confirmatory evidence, any run that would be labelled confirmatory. No dataset was read for this registration.
- The operators were designed before any result of them existed; the sentinel list and the swap rule are fixed in `research/injection_rows.py`.
- Protocol amendment: the P-TAB operator list is extended (`protocol_engine.OPERATORS`); no registered hypothesis, threshold, partition or analysis rule changes. Any study that uses them must register the arm (operator, no severity) before running, as for `scale` and `shift`.

## Leakage and validity risks

- D7 sentinels are chosen from columns' own observed values only to avoid collisions; a sentinel far outside the column range is trivially detectable by range checks and z-scores, so recall on such faults says little about detectors on realistic disguised missing values (a sentinel inside the column range is harder; not implemented).
- D10 swaps only numeric columns, so a swap between columns with similar distributions is nearly invisible and one between distant distributions is trivially visible; results must be stratified by column-distribution distance.
- Truth is at row level; cell-level scoring needs a diff against the original.

## Verification

- Tests: `research/tests/test_row_fault_operators_engine.py` (registration, truth equals changed rows, determinism, input unmodified, non-numeric columns untouched, dtype preservation, inapplicable cases, severity rule, an engine evaluation), `research/tests/test_unit_executor_amendments.py`, `research/tests/test_taxonomy.py` and `test_taxonomy_mapping.py`.
- Synthetic execution through `protocol_engine.evaluate_data`: `docs/thesis-remediation/evidence/row-operators-engine-2026-12-12/execution.json` (2 operators, 2 detectors, 3 seeds; all engine checks pass). Recall at k equals the maximum possible in every run because the synthetic faults are far outside the training range; this is a plumbing check, not evidence about detectors.
- The default synthetic P-TAB fixture of `unit_executor` has one numeric column, so `misaligned_fields` is refused there with an inapplicability message; this is the intended failure path.

## Next step

An exploratory pilot arm needs a registered study specification and the preconditions of `research/campaign_runner.py` (participations on exposed groups only). It is not started by this change.
