# Where the domain-rule advantage comes from: registered protocol (2026-12-26)

Registered before any run of this study. Exploratory, injected faults on exposed tables; no confirmatory
claim, no hypothesis test. The owner approved the design on 2026-12-26.

## Question

In the four-condition comparison of 2026-12-21 the domain-oracle rules lead the generic rules by 0.57 and the
encoded detectors by 0.40 in recall at the 1% budget. The oracle reads its constraints from the complete clean
table, including rows that later become test rows. The manuscript names this as an open threat to internal
validity. Two questions:

1. How much of the advantage survives when the same seven constraint classes are read from the training rows
   only, or from a small sample of them?
2. Which constraint class carries it?

## Design

Same six tables, six faults, partitions, fault seeds and 1% budget as the 2026-12-21 study (primary and
replicate seed), taken from the configurations of its stored runs. Only the table from which the constraints are
read changes:

| Source | Constraints read from |
|---|---|
| `full` | the complete clean table (the stored oracle condition) |
| `train` | the training partition |
| `train_n`, n in 100, 500, 2000 | a sample of n training rows drawn with the run's seed (capped at the partition size) |

For `full` and `train`, each class is also scored alone and left out. No learned detector is run; the stored
recalls of the 2026-12-21 study are reused for the comparison with the encoded detectors.

**Reproduction gate.** Every `full` run must reproduce the stored oracle recall exactly. If one does not, the
study stops and no contrast is reported.

## Quantities

- Recall at the 1% budget. A run whose fault cannot be injected (changes no cell) is not applicable and excluded
  for every source alike. Any other failure stays in the denominator with recall 0.
- Share of unaltered test rows with at least one violation: what the rules would alert on without a budget.
- Contrasts, per table mean over faults, then mean over tables with a 90% cluster-bootstrap interval over the six
  tables: `full` minus `train`; `train` minus the stored encoded detectors; `train` minus `train_n`; each
  leave-one-class-out loss.

## Reading rules, fixed in advance

- The advantage is called **mostly due to reading test rows** if `full` minus `train` is more than half of the
  stored oracle-minus-encoded contrast and its interval excludes zero.
- Rules are said to **keep an advantage at equal row access** only if `train` minus encoded has an interval
  above zero, in both seeds.
- Equal row access is not equal information: the rule language itself (formats, keys, ordered pairs) is prior
  knowledge that the detectors receive only through the encoded representation. No result here says what writing
  rules costs a person.

## Limits stated in advance

Six exposed tables, one rule language, injected faults that largely change what a constraint can express.
Constraints read from a clean training partition assume a clean history.

## Run

`python -m tools.knowledge_study --runs <stored equal-resource runs> --store <new store> --out <report>` at the
registering commit, with `PYTHONPATH=research:src:.`.
