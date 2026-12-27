# Where the domain-rule advantage comes from: results (2026-12-26)

Protocol `docs/roadmap/KNOWLEDGE_SOURCE_PROTOCOL_2026-12-26.md`, run at commit `149ca83d`. Exploratory, injected
faults on six exposed tables. Reports: `verification/evidence/knowledge_source_2026-12-26/`.

The reproduction gate passed: all 34 applicable stored oracle runs per seed gave exactly the same recall. Two
runs per seed were not applicable (a column exchange changed no cell).

## Recall at the 1% budget (primary seed, replicate in brackets)

| Constraints read from | Recall | Unaltered test rows with a violation |
|---|---|---|
| complete clean table | 0.737 (0.742) | 0.000 |
| training partition | 0.688 (0.690) | 0.008 |
| 2,000 training rows | 0.519 (0.549) | 0.063 (0.068) |
| 500 training rows | 0.382 (0.409) | 0.153 (0.168) |
| 100 training rows | 0.231 (0.275) | 0.361 (0.344) |

| Registered contrast (primary seed) | Difference | 90% interval over six tables |
|---|---|---|
| complete table minus training partition | +0.049 | -0.009 to +0.124 |
| complete table minus stored encoded detectors | +0.397 | +0.324 to +0.463 |
| training partition minus stored encoded detectors | +0.348 | +0.293 to +0.403 |
| training partition minus 2,000 rows | +0.170 | +0.097 to +0.243 |

## Readings fixed in advance

- **Not mostly due to reading test rows.** The loss from reading training rows only (0.05) is far below half of the
  oracle-minus-encoded contrast (0.20), and its interval includes zero.
- **The advantage over the encoded detectors remains** with constraints from training rows (interval above zero
  in both seeds).
- **Range constraints carry most of it.** Leaving them out costs 0.22 (training) and 0.24 (complete table);
  allowed values cost 0.04 on training rows; no other class costs more than 0.04.

## A limit found after the run

The protocol speaks of equal row access. It is not exact: the training-row rules read the whole training
partition, while the stored equal-resource detectors were fitted on at most 5,000 rows. Two comparisons that do
not share this gap point the same way, both post hoc and without a registered interval: the tuned encoded
detectors of the 2026-12-21 study, fitted without the cap, reach 0.425; rules read from 2,000 rows, fewer than
the detectors had, reach 0.519 against 0.345.

## What this does not show

Rules learnt from a short history lose recall and many healthy rows violate them (a count taken before the alert budget, not a count of rows alerted), so the result assumes a long, clean
history. The rule language is itself prior knowledge. The faults mostly change what a range or a value list can
express. Nothing here measures the human cost of rules or concerns natural ETL faults.
