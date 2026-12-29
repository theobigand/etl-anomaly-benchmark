# Documented accounting relations against detectors (#563, 2026-12-29)

Protocol `docs/roadmap/ONS_CONSTRAINTS_PROTOCOL_2026-12-29.md`, committed with the code and the relation counts before
any relation was evaluated. Tool `tools/ons_constraint_study.py`; output
`verification/evidence/ons_constraints_2026-12-29/`. Retrospective and exploratory: the incidents had been read before.

## Coverage

A relation with at least one wrong value exists for 12 of 32 incidents. The mean share of an incident's wrong values
that any relation reads is 27%; pooled over all wrong values it is 52% (26,980 of 51,668), most of them in two large
incidents. No relation could be stated for the two output indices or producer prices, and the labour-force identity,
read from series titles, reached none of the wrong values in ten labour-market incidents.

## Which faults break a relation

| Incident | Wrong values read | Break a relation only while faulty | Relation |
|---|---:|---:|---|
| consumer expenditure, annual figures wrong (`ct_v30`) | 407 | 407 | quarters sum to the year |
| consumer expenditure, deflators (`ct_v39`) | 555 | 484 | implied deflator |
| the other ten incidents with wrong values read | 26,018 | 0 | preserved |

Two incidents break a documented relation. The other ten preserve every relation that reads them, including the two
largest (6,796 capital-formation values and 14,609 accounts values). Two further violations involving wrong values
(`ct_v50`, `ukea_v71`) are the same in the corrected file, so they are not evidence of the fault.

## Registered comparison, same cells, 12 incidents

| Method | AUC | Recall | False alerts | Precision |
|---|---:|---:|---:|---:|
| constraint check, nothing fitted | 0.607 | 0.251 | 3.4% | 0.027 |
| generic rules | 0.513 | 0.055 | 1.1% | 0.048 |
| classical detectors | 0.538 | 0.048 | 1.1% | 0.048 |
| generic rules given the residuals | 0.543 | 0.122 | 1.1% | 0.061 |
| classical detectors given the residuals | 0.555 | 0.138 | 1.2% | 0.059 |
| size of the change from the previous release | 0.483 | 0.170 | 24.2% | 0.004 |

Precision is a mean over the incidents where a method raised any alert. Operating points differ: detectors use a nominal
1% per-value rate, the check its rounding allowance.

| Contrast | AUC [95%] | Higher / lower |
|---|---|---|
| constraint check minus classical | +0.069 [+0.028, +0.115] | 9 / 3 |
| classical given residuals minus classical | +0.017 [-0.012, +0.055] | 5 / 7 |
| classical given residuals minus the check | -0.052 [-0.098, -0.014] | 3 / 9 |

- At the check's own false-alert rate, set retrospectively per incident, classical detectors recall 0.083, or 0.194 with
  the residuals, against 0.251 for the check (interval of the difference from the plain detectors: -0.000 to +0.354).
- **Part of the AUC lead is not detection.** Without the two breaking incidents the check still leads classical detectors
  by +0.058 on the other ten, because the check sits at chance there and the generic detectors can fall below it.
- **Stricter subset: 2 incidents have any wrong value read.** Nothing is found by any method; no conclusion.

## Over the whole eligible population (computed afterwards)

All 32 incidents, a wrong value that no relation reads counted as missed. "Macro" is the mean over incidents, "pooled"
the share of all 51,668 wrong values.

| Share of wrong values | Macro | Pooled |
|---|---:|---:|
| read by any relation | 0.267 | 0.522 |
| flagged by the check | 0.077 | 0.021 |
| breaking a relation only while faulty | 0.054 | 0.017 |
| the same, screened reading | 0.042 | 0.012 |

Across the population the check flags no larger a share of wrong values than generic detectors at their nominal 1% rate
(0.077 rules and 0.097 classical from the publication alone; operating points differ). Its recall of 0.251 above applies
only to the 12 incidents and cells it reads. One incident in sixteen (2 of 32) has a fault that breaks a relation.

The screened reading changes the denominator: 11 incidents instead of 12, 4,596,150 unchanged values instead of
4,926,140. One of the two breaking incidents, the deflators, is a fault mostly present in the previous release, and the
screen removed part of it (543 flagged wrong values to 283).

The generic features of this comparison include one relation, the annual-quarter gap; see
`ons_ablation_results_2026-12-29.md`.

## Expectations

| Expectation | Outcome |
|---|---|
| breaks on one-sided faults, not on series moved consistently | consistent with the two breaks and ten preservations; the mechanisms of the ten were not each established |
| false alerts near zero on unchanged values | **rejected**: 5.9% of unchanged values pooled |
| coverage well under half | holds per incident (27%), not pooled (52%) |
| residuals improve detectors' ranking | **not shown** |

## Post hoc: why the check alerted on unchanged values

Looking at the violations showed series whose titles say "current price" but which are balance-sheet positions, and
deflators paired with the wrong companions: the relations were documented, their assignment to series from titles was
not. A second reading drops, per incident, any relation on a series that the **previous release** already violated. It
uses no corrected file, but it was chosen after seeing the registered result.

| Reading | Unchanged values flagged | Wrong values flagged, only while faulty |
|---|---:|---:|
| as registered | 290,642 of 4,926,140 (5.9%) | 891 |
| screened on the previous release | 3,404 of 4,596,150 (0.07%) | 631 |

The screen keeps all 407 annual values of `ct_v30` and 224 of the 484 deflator values of `ct_v39`. The rest of the
remaining false alerts in `ct_v30` are the correct members of a broken year: a violated identity names its terms, not
the wrong one. A fault already in the previous release would be screened away with the bad assignments, which is the
price of learning applicability from history.

## Transfer to another producer

One bounded search found no second producer meeting the registered conditions. The Bureau of Economic Analysis keeps
as-issued account tables, but no recoverable processing correction was identified in it, and the Statistics Canada
notices found replace the affected table. No substitute was run. The open-pipeline incidents studied earlier are a
retrospective comparison only: a roll-forward identity found about half of the swapped balances and conservation could
not see a reallocation between generators.

## Correction during the work

The first output recorded nonzero residuals where the protocol asks for wrong values in any evaluated relation. The
count was replaced and the comparison rerun; every analysis figure was identical.

## Limits

One producer, retrospective, labels from differences between files. Relations were written by someone who knew the
incidents. Series were matched by title, not by the producer's own aggregation tables, which would be the thing to use.
No relation for output indices. No onset or event result.
