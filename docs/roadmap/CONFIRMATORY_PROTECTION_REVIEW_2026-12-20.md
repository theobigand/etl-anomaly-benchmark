# Confirmatory protection review (2026-12-20)

Scope: the detector-evaluation milestone of 2026-12-20 (fit-cap, tuned-neural and factorial studies, detector inventory, run reconciliation, evidence-class protocols, Explorer). The owner approved this review on 2026-12-20.

## Findings

- The protected reserve stayed sealed. No study specification of the fifth study onward (fifth, sixth, seventh, fit-cap, tuned-neural, factorial; 18 specifications) names a table of the reserve, under either list of reserved tables
  (the 81 reserved clusters of the fifth study's holdout record and the 32 groups the coverage matrix marks reserved). `tests/test_exploratory_specs_clear_of_reserve.py` checks this and fails on a future overlap; the three new spec generators also refuse a panel that touches the reserve.
- No protected outcome was opened, the confirmatory protocol was not executed or authorized, and no confirmatory dataset was used for tuning or method selection: label-free tuning ran on exposed exploratory tables only, and the label-free selection never read the labels of the evaluated table.
- No scientific criterion was changed after a result. The registrations of the new studies were committed before their runs; their analysis tools were written after registration and before any capped, tuned-neural or factorial outcome was inspected.
- Candidate counts: the content-based duplication audit and its sensitivity grid (`DUPLICATION_RULE_SENSITIVITY_2026-12-20.md`) remain the evidence for the count of eligible independent clusters. This milestone adds no candidate and changes no count. The count stays rule-sensitive
  (about 190 to 225 cautious clusters under the defensible rules; 109 to 225 under the extreme ones), a column-value match proves no shared origin, and a missing match proves no independence; licence and linkage checks are those of the candidate-licence and linkage notes. The freeze package should
  continue to carry the conservative figure beside the kept one.
- The relevance of the 0.10 effect size is unresolved and stays so: nothing in this milestone makes 0.10 relevant or irrelevant. The sizes of the new exploratory contrasts (for example tuning gains near +0.01 and neural-versus-classical differences of a few hundredths) are descriptive of exposed tables and are not an estimate of the smallest effect worth confirming.
- New evidence that bears on a future confirmatory design is limited to variability and cost facts: the tuning, neural and fit-cap studies give between-table standard deviations and run-time multiples that a sizing note may cite as exploratory planning inputs, never as confirmatory evidence.

## Not done

No confirmatory freeze, no unit approval for the reserve, no opening of reserve outcomes. A confirmatory run still needs the registered protocol, unit approval, a bound authorization record and the freeze lifted.
