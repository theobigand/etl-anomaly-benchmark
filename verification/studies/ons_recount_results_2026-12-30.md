# Recount of the statistics-office wrong cells (#521, 2026-12-30)

Tool `tools/ons_recount.py`; output `verification/evidence/ons_recount_2026-12-30/report.json`. A reproduction
check, not a new experiment: a second implementation of the labelling rules on the same raw files. It shares the
registered case list and the reading of the notice pages with the original study. **The other thresholds were chosen
after the results.**

| Difference threshold | Notices | Wrong cells | Present in the previous release | Repeated there exactly | Share | Notices mostly repeated |
|---|---:|---:|---:|---:|---:|---:|
| any difference | 38 | 46,864 | 38,941 | 33,370 | 85.7% | 23 |
| 0.1% (registered) | 37 | 51,668 | 43,783 | 38,448 | 87.8% | 22 |
| 1% | 36 | 44,025 | 36,199 | 31,179 | 86.1% | 21 |
| 5% | 31 | 33,323 | 25,595 | 21,749 | 85.0% | 17 |

- At the registered threshold the counts agree exactly with the study (37 notices, 51,668 cells, 38,448 of 43,783).
- **The persistence finding does not depend on the threshold:** 85 to 88% of wrong cells present in the previous
  release repeat it.
- A lower threshold can give fewer wrong cells: once any series a notice names differs at all, the scope narrows to
  the named series instead of every series that differs.

## What this does not show

The case list, the judgement of which notices are eligible and the labels are unchanged: a wrong cell is still a
difference between two files, from one producer.

## Fixed scope and fixed population (added the same day)

The table above reruns the whole labelling procedure at each threshold, so the series in scope can change with it. Here
the 37 notices, their series and periods are fixed at the registered threshold, and the eligible population is the
187,030 cells in that scope with a non-zero corrected value. Only the threshold varies.

| Threshold | Wrong / eligible | Repeated / present in the previous release | Notices with a wrong cell | Mostly repeated |
|---|---:|---:|---:|---:|
| any difference | 53,762 / 187,030 (28.7%) | 40,425 / 45,875 (88.1%) | 37 | 22 |
| 0.1% (registered) | 51,668 / 187,030 (27.6%) | 38,448 / 43,783 (87.8%) | 37 | 22 |
| 1% | 43,489 / 187,030 (23.3%) | 30,643 / 35,663 (85.9%) | 35 | 20 |
| 5% | 33,274 / 187,030 (17.8%) | 21,700 / 25,546 (84.9%) | 30 | 16 |

- With the procedure held still, fewer differences are counted as the threshold rises, as they must be. The rise from
  46,864 to 51,668 cells between "any difference" and 0.1% in the first table came from the series selection, not from
  the threshold.
- The repeated share stays between 84.9 and 88.1%.
