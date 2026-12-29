# Detector families on the ONS processing corrections (#560, 2026-12-29)

Protocol `docs/roadmap/ONS_DETECTOR_PROTOCOL_2026-12-29.md`, committed with the code and the cohort before any detector
ran. Tool `tools/ons_detector_study.py`; output `verification/evidence/ons_detectors_2026-12-29/report.json`.
Exploratory in full. One run, no configuration changed afterwards. 37 notices, 32 independent incidents, labels are
differences between files.

## Ranking the cells of a faulty publication (AUC, mean over 32 incidents)

| Reads | Rules | Classical | Classical minus rules [95%] | Incidents higher / lower |
|---|---:|---:|---|---|
| the publication alone | 0.571 | 0.605 | +0.034 [+0.005, +0.062] | 22 / 10 |
| with the previous release | 0.599 | 0.632 | +0.033 [-0.014, +0.078] | 22 / 10 |

Previous release against publication alone, classical: **+0.027 [-0.044, +0.101]**, no clear gain.

- **The small family difference rests on one rule.** Alone, the z-score reaches 0.602 and the interquartile rule 0.540;
  classical members run from 0.572 to 0.628. With each family's member chosen on the other incidents: rules 0.602,
  classical 0.628 alone, and rules 0.658, classical 0.639 with the previous release. Which family leads depends on the
  member, as in the injected benchmark.
- Sensitivity, classical minus rules alone: notices not merged +0.036 [+0.008, +0.064]; datasets resampled +0.034
  [+0.005, +0.059]; high-confidence subset (9 incidents) +0.029 [-0.024, +0.083].

**Later qualification (#565):** the features include one accounting relation, the gap between quarters and their year.
Without it the difference between families is +0.010 [-0.014, +0.031]; see `ons_ablation_results_2026-12-29.md`.

## At a nominal false-alert rate

This is not a fixed number of alerts. Each threshold is the quantile of scores on held-out cells of the previous release
that should be exceeded by 1% of unchanged cells; the number of alerts then follows from the faulty file. Means over
incidents.

| Reads | Family | Recall | False alerts | Precision | Recall at matched 1% (retrospective) |
|---|---|---:|---:|---:|---:|
| alone, 1% | rules | 0.077 | 0.011 | 0.014 | 0.076 |
| alone, 1% | classical | 0.097 | 0.011 | 0.014 | 0.091 |
| with previous, 1% | rules | 0.202 | 0.070 | 0.017 | 0.160 |
| with previous, 1% | classical | 0.293 | 0.159 | 0.021 | 0.177 |

- **Nothing here is usable as an alarm.** About one alert in seventy is on a wrong cell.
- **Calibration does not carry over once releases are compared.** A nominal 1% alerted on 7 to 16% of unchanged cells:
  the release used for calibration had been revised far less than the release being checked.
- At matched false alerts the previous release does add recall (classical +0.086 [+0.031, +0.149]); no deployed check
  could have set that threshold.
- **Whole publication.** Alone, the interquartile rule flagged 17 of 37 faulty publications and 6 corrected ones; other
  detectors were closer to even. With the previous release they flagged faulty and corrected publications alike.
- Share of affected series with any alert at 1%: 0.21 (rules) and 0.24 (classical) alone; 0.33 and 0.42 with the
  previous release, at the higher false-alert rates above.

## Where performance comes from

| Stratum | Incidents | Classical alone | Classical with previous | Faulty scored above corrected, with previous |
|---|---:|---:|---:|---:|
| wrong values mostly as in the previous release | 18 | 0.552 | 0.459 | 0.12 |
| otherwise | 15 | 0.667 | 0.842 | 0.62 |
| not updated | 6 | 0.624 | 0.435 | 0.15 |
| otherwise wrong | 26 | 0.601 | 0.677 | 0.39 |

A strata row counts an incident if any of its notices is in it, so counts can add to more than 32.

- **The previous release helps with errors it does not hold and hurts with errors it does.** When the wrong value was
  already there, it looks like the most ordinary cell, and the corrected value looks more anomalous than the fault
  (paired share well under one half). No feature of the previous release can separate the two states it does not tell
  apart.
- The highest scores from the publication alone include the two faults confined to annual values (`ct_v30` 0.95,
  `lms_v44` 0.99 for classical members): they break the annual-quarter gap that the features contain. Most large
  incidents keep that gap and sit near or below 0.5.
- Larger relative changes and fewer primary cells score somewhat higher; history length does not vary enough to test.

## Against the earlier studies

| Earlier finding | On these natural faults |
|---|---|
| generic detectors near chance on natural faults of one energy pipeline | recurs: 0.57 to 0.61 from the publication alone |
| which family leads depends on the member chosen (injected) | recurs |
| history or computed fields that hold the fault defeat the check (Federal Reserve) | recurs, in most incidents |
| revisions raise false alerts of comparisons with a reference (replayed) | recurs: calibrated rates 7 to 16 times nominal |
| propagation from partial to complete (Delphi, injected WDI) | not testable: no intermediate states |
| an outside measurement sees what the release accepts (Federal Reserve) | not testable: no outside reference |

## Counts, independence and information (checked afterwards, 2026-12-29)

- **39, 37, 32.** 39 notices are eligible; for 37 the faulty and corrected files differ. Four labour-market notices
  about series not updated merge into one incident (-3), two about the same output weights into one (-1) and two about
  the same labour-market back series into one (-1): 32.
- **Independence is an assumption, not a finding.** The 32 come from one producer and nine datasets and share staff,
  software and release days; neighbouring releases of one dataset recur. Resampling datasets instead of incidents widens
  the interval for the family difference only slightly (+0.005 to +0.059), but no resampling can remove what one
  producer has in common.
- **Some reference releases are themselves faulty.** The release before the fault is another documented faulty release
  for `lms_v88`; the calibration comparison reaches a documented faulty release for `lms_v53` and `ct_v17`; and the
  "corrected" file of `lms_v87` is the faulty release of `lms_v88`. The data are what a monitor would have had.
- **"The publication alone" describes scoring only.** Every method is fitted on 5,000 cells of the previous release and
  calibrated on 20,000 others, whichever information it reads when scoring.

## Stricter subset beside the full cohort (AUC)

| Cohort | Incidents | Rules alone | Classical alone | Rules with previous | Classical with previous | Classical minus rules alone [95%] |
|---|---:|---:|---:|---:|---:|---|
| all proxy labels | 32 | 0.571 | 0.605 | 0.599 | 0.632 | +0.034 [+0.005, +0.062] |
| stricter subset | 9 | 0.582 | 0.611 | 0.621 | 0.685 | +0.029 [-0.024, +0.083] |

## Limits

One producer. Labels are unverified differences; outside the high-confidence subset some may be revisions. Features are
simple and were chosen knowing the screening results. Controls are unchanged cells, not verified ones. No neural
detector and no tuning. No onset, delay or event result. No ranking beyond this producer.
