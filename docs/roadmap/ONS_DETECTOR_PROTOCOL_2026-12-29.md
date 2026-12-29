# Detector families on the ONS processing corrections (#560)

Registered before any detector of this comparison was run. The owner approved the design on 2026-12-29.
**Exploratory in full:** the incidents, their values and the results of three simple relations on them were already
examined (`ons_incidents_results_2026-12-29.md`), and the features below were chosen knowing that many faults sat in the
previous release. Code: `tools/ons_detector_study.py`, committed with this protocol.

## Cohort

39 notices were eligible; 37 files hold a difference. The **independent incident** is the unit of analysis: repeated or
shared failures are merged (four "series not updated" labour-market notices; two notices about 2025 weights not updated;
two 2019 labour-force back-series notices sharing series), giving **32 incidents**. Consumer Trends errors also
appearing in the UK Economic Accounts, quarterly accounts and Blue Book were listed once when eligibility was judged.
Two eligible notices with no difference above 0.1% are not evaluated (`cxnv_v44`, `diop_v83`).

Labels are differences between the superseded file and the next one, not verified faults:

- **primary (proxy)**: the registered scope of the screening; 51,668 cells;
- **documented**: those in series the notice names; 3,848 cells, in 16 notices;
- **other changed cells** (outside the registered scope; 50,266) are neither faulty nor controls;
- **high-confidence subset**: named series hold at least 95% of all changed cells and the correction was not published
  at a scheduled release time (07:00 or 09:30): 10 notices, 9 incidents.

Some corrections changed reference years or weights (that is itself the fault in `cxnv_v97`; it cannot be separated
from it in others). Outside the high-confidence subset, revisions published with a correction may be among the primary
cells.

| Notice | Incident | Primary | In named series | Other changed | High confidence | Kind | Mostly as before |
|---|---|---:|---:|---:|---|---|---|
| ct_v50 | own | 3743 | 0 | 0 |  | wrong | yes |
| ct_v30 | own | 407 | 0 | 0 |  | not updated |  |
| ct_v17 | own | 5 | 5 | 2438 |  | wrong | yes |
| ct_v15 | own | 314 | 314 | 0 | yes | not updated | yes |
| ct_v39 | own | 671 | 671 | 120 |  | wrong | yes |
| cxnv_v97 | own | 216 | 216 | 0 | yes | wrong |  |
| cxnv_v39 | own | 6920 | 0 | 0 |  | wrong | yes |
| diop_v142 | own | 7106 | 0 | 45478 |  | wrong |  |
| diop_v129 | gva_weights_2025 | 4064 | 0 | 2149 |  | not updated | yes |
| diop_v111 | own | 6 | 0 | 0 |  | wrong |  |
| diop_v87 | own | 632 | 0 | 0 |  | wrong |  |
| ios_v124 | gva_weights_2025 | 1944 | 0 | 0 |  | not updated | yes |
| ios_v50 | own | 1881 | 0 | 0 |  | not updated | yes |
| lms_v84 | series_not_updated_lms | 112 | 0 | 0 |  | not updated | yes |
| lms_v128 | series_not_updated_lms | 18 | 0 | 0 |  | not updated | yes |
| lms_v87 | series_not_updated_lms | 80 | 0 | 0 |  | not updated | yes |
| lms_v92 | series_not_updated_lms | 9 | 0 | 0 |  | not updated | yes |
| lms_v88 | own | 1677 | 0 | 0 |  | not updated | yes |
| lms_v73 | own | 1805 | 1805 | 0 | yes | wrong |  |
| lms_v57 | lfs_back_series_2019 | 2 | 2 | 0 | yes | wrong |  |
| lms_v53 | lfs_back_series_2019 | 114 | 114 | 0 | yes | wrong | yes |
| lms_v51 | own | 64 | 0 | 0 |  | wrong |  |
| lms_v44 | own | 81 | 81 | 0 | yes | wrong |  |
| mm22_v93 | own | 397 | 0 | 6 |  | wrong | yes |
| mm23_v43 | own | 9 | 9 | 0 | yes | wrong |  |
| mm23_v129 | own | 4 | 4 | 0 | yes | wrong |  |
| qna_v7 | own | 24 | 24 | 11 |  | wrong | yes |
| qna_v15 | own | 69 | 0 | 1 |  | wrong | yes |
| qna_v46 | own | 14894 | 0 | 0 |  | wrong | yes |
| ukea_v71 | own | 32 | 32 | 0 |  | wrong |  |
| ukea_v67 | own | 378 | 378 | 51 |  | wrong |  |
| ukea_v55 | own | 85 | 85 | 0 | yes | wrong | yes |
| ukea_v47 | own | 2181 | 0 | 0 |  | wrong | yes |
| ukea_v32 | own | 36 | 36 | 12 |  | wrong | yes |
| ukea_v29 | own | 1605 | 0 | 0 |  | wrong |  |
| ukea_v25 | own | 11 | 0 | 0 |  | wrong |  |
| ukea_v21 | own | 72 | 72 | 0 | yes | wrong | yes |

The screening's annual-against-quarters counts: **19** notices had at least one wrong series-year the relation could be
computed for (7,086 units). The later breakdown by side counts 6,779 of them in **18** notices; an incident appears
under every side it has (3 annual only, 10 quarters only, 13 both), so those numbers do not add. The other 307 units
have only monthly wrong cells (all 300 of `diop_v129`, 7 of `lms_v53`).

## Questions and primary contrasts

Over 32 incidents, with the area under the ROC curve (AUC) of one publication's cells:

1. learned classical detectors minus rules, reading the faulty publication alone;
2. for the classical detectors, reading the previous release too minus the publication alone.

Also reported: classical minus rules with the previous release.

## Unit, population and labels

One scored unit is a cell (series, period) of the faulty publication in a series with at least 8 values at that
frequency. Positives: primary cells. Controls: a seeded sample of 20,000 cells the correction did not change (unchanged
is not verified correct). No onset or event claim is made.

## Information regimes and features

No notice, series name or later value reaches a detector. All features are absolute, divided by the series' median
absolute step within the file read, and log-compressed.

- **alone**: step from the previous and to the next period, seasonal step (second difference for annual), distance from
  the five-period median, gap between an annual value and its quarters (sum or mean, whichever is closer);
- **with_previous**: the same plus the change from the previous release, that change relative to the old value, and
  whether the cell is new;
- **privileged diagnostic**: the corrected file, read only to compare each primary cell's score with the score of its
  corrected value (**paired**: share where the faulty one is higher, ties half) and as the control publication.

## Detectors, fit and calibration

Rules: z-score and interquartile range. Classical: isolation forest, ECOD, COPOD, HBOS, k-nearest neighbours, LOF, PCA,
one-class SVM. All are the repository's implementations at their default settings; nothing is tuned, so no
development split is taken (it would halve 32 incidents). A single-feature baseline, the relative revision, is reported.
No neural detector: the input is five or eight derived numbers per cell, on which none of the six would read anything
the others do not, and there is no held-out incident to choose its settings.

Fit: 5,000 cells of the previous release (features against the release before it). Thresholds: the 99th and 95th
percentiles of scores on 20,000 other cells of the same release (budgets 1% and 5%). The previous release may hold the
same fault; that is the situation of a deployed check. A detector is not evaluated for an incident with no primary cell
in the population.

## Measures

Per incident and detector: AUC; paired; at each budget recall on primary cells, false alerts on controls, precision at
the publication's own prevalence, share of affected series with an alert, and whether the **publication** is flagged
(its alert rate on 20,000 cells exceeds the highest of the three earlier releases), with the same rule on the corrected
publication. Recall at a matched 1% false-alert rate on the controls is retrospective and labelled so.

## Analysis

Family value: mean of members. Incident value: mean of its notices. Summaries: mean and median over incidents, paired
differences with a 95% percentile bootstrap over incidents (10,000 draws, fixed seed) and the number of incidents on
each side. Sensitivity: notices instead of merged incidents; resampling datasets; high-confidence subset. Also each
family's member chosen on the other incidents. Strata (descriptive): mostly as before or not; not updated or otherwise
wrong; larger or smaller relative change; more or fewer primary cells (medians). Annual, quarterly and both are read
from the screening. No ranking beyond this producer is claimed. No configuration is changed after the results; a defect
in code is corrected, reported and rerun.
