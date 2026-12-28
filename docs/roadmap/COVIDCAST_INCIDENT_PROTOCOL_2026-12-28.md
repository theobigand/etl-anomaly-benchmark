# One documented processing fault in the COVIDcast survey signals (#521)

Registered before the series below were downloaded. The owner approved the design on 2026-12-28. **One incident, read
retrospectively.**

## The notice

Delphi's COVIDcast changelog, 20 November 2020: in the symptom survey signals `smoothed_tested_14d` and
`smoothed_wtested_14d`, an answer of "no" had been treated as a missing response, so estimates calculated before
8 October were wrong; the data were reissued. The public API keeps every issue (publication date) of a value.

**Seen before this protocol:** the three answers of one query for one state and one day (California, 20 September,
`smoothed_tested_14d`): issued 8.36 (21 September), 11.23 (5 October), 8.36 (19 November and 9 December). The issue of
21 September therefore does not simply hold the first computation, or it was not affected.

## Data

Both signals, all states, reference days 1 September to 15 November 2020, all issues to 31 December 2020, value and
sample size. As a control, the same for `smoothed_cli` of the same survey, which the notice does not name.

## Definitions

* **Correct value of a cell** (state, reference day): the value in its last issue before 2021.
* **Faulty issue:** an issue in which more than half of the cells differ from their correct value by more than 0.1%.
* A **check** reads one issue with information published by that date only. Its baseline for a cell is the value in
  the previous issue of the same cell; cells without one are not compared.

## Checks

1. **history of values:** median over cells of the relative change from the baseline;
2. **history of sample sizes:** the same on the sample size;
3. **within the issue:** median over states of the absolute relative change between the two latest reference days.

## Readings, fixed now

* **Visible:** faulty issues exist, and their median relative difference from the correct values is at least ten times
  that of the other issues.
* **A check detects the fault** only if (a) its statistic on the first faulty issue exceeds its largest value on all
  earlier issues, and (b) the same statistic computed with the correct values of the same cells against the same
  baseline does **not** exceed it. A check that flags both versions has responded to something other than the fault
  (specificity).
* Fewer than ten earlier issues: (a) is reported as a rank and not as a detection.
* The control signal is reported for the same issues and checks.

Below the thresholds for a comparison of detector families, which are unchanged: no method family is ranked.
