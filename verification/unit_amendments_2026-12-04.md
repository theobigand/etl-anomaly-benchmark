# Unit amendments S03 (#154), dated 2026-12-04

Authority: D-13 as delegated by the owner on 2026-12-04 (`docs/roadmap/DELEGATED_DECISIONS_2026-12-04.md`). No human review
occurred. Each amendment adopts the corresponding column of `unit_amendment_proposals.md` (unit identity, boundaries,
grouping, eligibility, split, leakage prevention, failure modes, limitations) **as narrowed below by what the executor
implements and the pilot protocol registers**. Approval of a unit is not approval of any dataset, detector or run; runs need
a scope registry entry and a configuration-bound authorization file.

| Protocol | Approved unit | Ground truth | Registered operator (pilot protocol v1) | Evaluation | Boundaries and leakage |
|---|---|---|---|---|---|
| P-TAB | `row` | injected rows in test partition only | x10 scale of the first numeric column with more than one distinct value | recall at k = floor(0.01 N), P = max(20, k) | hash split of row ordinal 70/15/15; fit on train only |
| P-TS | `time_window` | injected (series, window) pairs in the test partition, drawn uniformly over all series and windows | level shift of 6 standard deviations of that series' test partition (1 for a constant series) over one window | same | chronological blocks, straddling windows dropped; train-only statistics |
| P-SEQ | `event_sequence` | injected traces | adjacent event swap in the selected traces | same | hash split of case id; whole traces; train-only transitions |
| P-REL | `relationship` | child rows with a broken foreign key | foreign-key break | same | hash split of child rows; parents visible; no parent statistic from test children |
| P-NEST | `nested_path` | (record, path) pairs with the removed path | path removal at the registered path | same | hash split of whole records; train-only schema statistics |

Common rules: injection after the split and into test units only; the same seed and configuration give every detector the
same injected data; ties broken by SHA-256 of the unit identifier; no minimum-one-alert exception; natural defects are not
labelled and precision is not reported as real-world precision; a detector that cannot score the unit is `inapplicable`,
never imputed. On P-SEQ, P-REL and P-NEST the rule side is a deterministic constraint rule reading exactly the structure the
operator breaks; these protocols are outside the primary contrast by definition (protocol v1 section 2) and their results
are reported as harness ceiling checks. No cell of the primary contrast (P-TAB, P-TS) is dropped after outcomes are seen; if
both arms sit at the ceiling or at zero, that is reported as a degenerate contrast, not repaired by exclusion.

Limitations: one operator per protocol (the 28-cell mechanism-severity mix of the proposals is not implemented, so
conclusions are operator-limited); run-time loader heuristics (case/event columns, first single-column FK, most frequent
nested path) and a 200,000-row cap per view; P-REL parent truncation can create artificial orphans; the unit floor is
counted on executor units, not on the registry's structural proxy.

Detector applicability: Great Expectations is inappropriate for P-SEQ, P-REL and P-NEST and is not in the executor; it is not
approved in any cell. Approved executable cells for the pilot are the executor's `DETECTORS` plus `rule_baseline` where
`RULE_PROTOCOLS` allows, for the participations that pass the floors.
