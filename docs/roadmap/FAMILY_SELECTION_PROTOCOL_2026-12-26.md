# Detector-family selection outside the test dataset: protocol (issue #525)

Committed before any selection scheme was computed. Approved as recorded in
`APPROVED_DECISIONS_2026-12-26_RESEARCH_PROGRAMME.md`. Exploratory reanalysis of stored runs; no
detector is run. Family averages and best-of-family maxima of these runs were known beforehand.

## Data

| Role | Stored runs |
|---|---|
| Targets | 25 OpenML tables: rules and classical (`exploratory_e5_2026-12-19`), neural (`exploratory_e6_2026-12-20`) |
| External selection pool | the tabular unit-level runs of the first and new-cluster UCI studies (`exploratory_e1_2026-12-04`, `exploratory_e3_2026-12-05`), rules and classical only |

Families: rules = z-score, IQR; classical = isolation forest, HBOS, ECOD, COPOD, PCA, kNN, LOF;
neural = the six of the neural study. All runs use pooled numeric preprocessing, library defaults,
no tuning, a 1% alert budget and recall at that budget. The injected data of the two target studies
are identical cell by cell.

## Schemes, per target table and family

1. **Family average**: mean over members.
2. **Fixed representative**: z-score, isolation forest, autoencoder (the conventional member of each,
   named here by convention).
3. **Nested, within panel**: the member with the highest mean recall on the other target tables,
   leaving out every table in the target's cluster (worst-case cluster mapping). Ties: mean over the
   tied members.
4. **External**: the member with the highest mean recall on the UCI pool (rules and classical only).
5. **Retrospective best** (diagnostic, uses the target's results): highest recall on the target.

**Search budget.** Families differ in size (2, 7, 6). Schemes 3 to 5 are also reported with every
family cut to two members: the mean over all two-member subsets.

## Measures

The injected arms (scale 3 and 30, shift 2 and 8) are primary; the label-proxy arm is reported
apart. A table's value is its mean recall over arms. A run with no result counts as recall 0
(primary); the sensitivity uses only cells where every member of the compared families completed.
Contrasts: rules minus classical, classical minus neural, rules minus neural, under each scheme,
mean over tables with a 95% cluster bootstrap, and by arm. Cost: median stored run seconds per
member (shared machine, indicative). Failures are listed.

**Not matched.** Neural detectors have no external pool. Defaults are not equal effort across
families. All selection pools and targets are injected faults on tabular data.

## Correction (2026-12-26, after the run)

The arm stored as `registered` is not a label proxy, as written above. It is the registered fault
operator of the unit runs, a ten-fold scale fault on the first numeric column, and the arm the thesis
reports first. The primary analysis stays the four scale and shift arms, as committed; the registered
arm is reported beside it under its correct name. No value changes.
