# One documented processing fault at a third producer: COVIDcast survey signals, 2020 (#521, 2026-12-28)

Protocol `docs/roadmap/COVIDCAST_INCIDENT_PROTOCOL_2026-12-28.md`, committed before the series were downloaded (one
state and day had been queried, as stated there). **One incident, read retrospectively.** Output and input hash:
`verification/evidence/covidcast_incident_2026-12-28/report.json`; raw answers in the local store.

Delphi states that in two survey signals an answer of "no" was treated as missing. Every issue is still served.

## What the data show (`smoothed_tested_14d`; the weighted signal behaves alike)

* The issue of 5 October republishes all of September with values a third higher (median) and sample sizes a quarter
  smaller than the values finally kept. **Visible: met.**
* In each faulty issue up to 11 October, the older days are wrong and **the newest day alone is right**.

## Checks, with the specificity requirement

| First faulty issue (5 October) | published | correct values, same cells | largest on earlier issues | Reading |
|---|---:|---:|---:|---|
| within the issue: change between the two latest days | 0.249 | 0.022 | 0.093 (25 issues) | **detects** |
| revision of values already published | 0.328 | 0.000 | none defined | rank only |
| revision of sample sizes | 0.247 | 0.000 | none defined | rank only |

No earlier issue had revised any published day, so the two history checks have no calibration and do not count as
detections under the protocol, although a rule "nothing already published changes" would have fired, and not on the
correct values.

## Why the detection does not travel

* **It depends on the fault being partial.** The within-issue check sees the joint between wrong older days and a
  right newest day. It stops seeing the fault from the issue of 12 October, while values are still wrong. Had every
  day been wrong alike, it would have had nothing to see.
* **A large reissue is not specific to the fault.** On 5 October the control signal `smoothed_cli`, which the notice
  does not name, was also reissued with sample sizes changed by 33% (median). Its within-issue statistic stayed below
  its own earlier maximum (0.078 against 0.164); its value revisions (0.049) exceeded its earlier maximum (0.038).
* Ordinary revisions also meet the registered definition of a faulty issue on the control: that definition marks
  difference from the final value, not a fault. Attribution rests on the producer's notice.

## What this adds

A third producer with a stated processing fault and both versions, and the first of these isolated cases with a check
that passes a specificity test. It is one incident: no family of methods is ranked, and the comparative thresholds are
not met.
