# Reference revisions across four producers (#521, 2026-12-28)

Protocol `docs/roadmap/PRODUCER_REPLICATION_PROTOCOL_2026-12-28.md`, committed before any version of the new producers
was compared. **Retrospective replay of published revisions with injected faults; exploratory.** Output:
`verification/evidence/producer_replication_2026-12-28/`; raw scores and the downloaded inputs in the local store.

Producers: PUDL (two EIA tables, eight release pairs), US Census LEHD (six states' workforce indicators, two pairs),
Johns Hopkins (US counties, ten pairs), Italian Civil Protection (provinces, ten pairs). The first pair of each series
only calibrates. All records have unique keys. Figures are means over pairs (LEHD: over states and pairs); nothing is
pooled across producers, and pairs of one series share records.

## Revisions do not look alike

| | PUDL | LEHD | Johns Hopkins | Civil Protection |
|---|---:|---:|---:|---:|
| loads with any material disagreement (0.1%) | 7% | **100%** | **92%** | 0.1% (one pair of ten) |
| records disagreeing materially | 1% | **63%** (29 to 85%) | 4% | 0.0% |
| records differing only below 0.1% | 7 to 8% (one release changed storage types) | 2% | 0.4% | 0 |
| share of disagreeing records in the tenth of loads with most | **0.87** | 0.12 | 0.21 | 0.10 |
| revised records that were revised again in another pair | 1 to 7% | **81%** | 21% | 0 |

**Reading R1 (revisions concentrate in a few loads) holds for PUDL only.** For Civil Protection the measure is close
to meaningless: nine pairs have no revision at all.

## Operating points (record reconciliation, 0.1% tolerance, 1% of records missing)

| | recall / false alerts | PUDL generation | PUDL boiler | LEHD | Johns Hopkins | Civil Protection |
|---|---|---:|---:|---:|---:|---:|
| strict | | 1.00 / 0.07 | 1.00 / 0.07 | 1.00 / **1.00** | 1.00 / **0.91** | 1.00 / 0.00 |
| 5% percentile of earlier pairs | | 1.00 / 0.05 | 0.32 / 0.06 | 0.25 / **0.23** | 0.18 / **0.17** | 1.00 / 0.00 |
| 5% matched to the judged loads (not deployable) | | 0.74 / 0.04 | 0.47 / 0.04 | 0.06 / 0.05 | 0.23 / 0.05 | 1.00 / 0.00 |

Strict alerts on exactly the loads that have any disagreement, so its false-alert rate is the share of revised loads:
fine where that share is within what can be afforded (PUDL, Civil Protection), an alert on everything where it is not
(LEHD, Johns Hopkins). A recall of 1.00 at a false-alert rate of 1.00 is no detection. The percentile cutoff does not
rescue those two: it missed its 5% budget by a factor of three to five, and its recall is close to its false-alert
rate. **Neither rule finds a 1% fault there by counting disagreeing records.**

**Reading R2, strict against the 5% percentile.** PUDL generation: the percentile is at least as good on both counts.
PUDL boiler: strict is cheaper when a missed load costs more than 2.1 unnecessary alerts at 1% faulty loads (0.2 at
10%). LEHD and Johns Hopkins: the formula gives about 100 (9 at 10%), for a rule that alerts on almost everything, so
it is no recommendation. Civil Protection: no difference. No rule is better overall.

**Magnitudes.** With every rule, a change below the tolerance is found no more often than a clean load alerts, and a
change just above it is found as often as one a hundred times larger. The record score counts records, not sizes.
At exact equality strict finds changes of 0.05%, at false-alert rates of 0.14 on PUDL.

**Persistent faults** (in every load, calibration included) are found by percentile cutoffs about as often as clean
loads alert, on every producer.

**The observation unit changes the answer.** On LEHD, where record reconciliation is useless, strict comparison of
totals by age group finds 1% of records missing in 99% of loads with 3% false alerts (range over states 0 to 13%),
because revisions largely cancel in totals. It finds 1% of values multiplied by 1.1, a change of about 0.1% in a
total, in only 33%. On Johns Hopkins totals help much less (34% false alerts, strict).

## Revision logs and abstention (three states, 5% of values multiplied by 1.1)

| Log | What it assumes | False faults on clean loads (PUDL gen, PUDL boiler, LEHD, JHU) | Clean loads "cannot tell" |
|---|---|---|---|
| complete, from both versions | privileged; zero false faults by construction | 0, 0, 0, 0 | 7%, 7%, **100%**, 91% |
| 1% of entries lost | | 0.03, 0.05, 1.00, 0.56 | 4%, 2%, 0, 36% |
| 10% of entries lost | | 0.05, 0.07, 1.00, 0.84 | 2%, 0, 0, 7% |
| 10% of unchanged records added | inaccurate | as complete | as complete |
| keys revised in the previous pair | available when the check runs | 0.06, 0.07, 1.00, 0.90 | at most 1% |
| **published by the producer (Johns Hopkins)** | available with the reference | **0.91** | 0 |

* A faulty load is still recognised (recall 0.95 to 1.00) because most faults land on unrevised records. **A fault on
  revised records is never recognised with a complete log** (recall 0.00: all "cannot tell").
* With percentile cutoffs, faults on revised records add nothing to the score: on LEHD and Johns Hopkins their recall
  equals the false-alert rate.
* One lost entry in a heavily revised load is enough to call it faulty. Yesterday's revised keys predict nothing.
* On LEHD the complete log abstains on every clean load: the rule then only ever says "fault" or "cannot tell".

**The published log is accurate and far from complete** (`posthoc.json`). Among listed records present in both
versions, 98 to 100% did change; but it lists at most 23% of the records that changed, and under 1% in five of ten
pairs. The first two pairs use an older location format and match nothing. The registered `listed_changed` column of
`revisions.csv` counts listed dates that did not yet exist in the earlier version as unchanged and understates
accuracy; the figure above is the correction, made after the results. Only 0.05% of its US comments contain a fault
word: the log says that a value changed, rarely that the old one was an error. **Reading R3 is not met.**

| What a record can say | Where seen here |
|---|---|
| this record changed | any version difference; the published log, partly |
| why it changed | the log's comment, mostly "Correct ... data" |
| the change is legitimate | not established by any source used |
| the earlier value was wrong | a producer notice for one incident ([LEHD 2020](lehd_incident_results_2026-12-28.md)) |

## What generalises

Holds on every producer here: a change below the tolerance is invisible; persistent faults are absorbed by calibration;
strict false alerts equal the share of revised loads; a revised-key log that is not complete for a load does not stop
its false alert. Does not generalise from PUDL: concentration of revisions, the usefulness of a strict comparison,
and a modest (7%) abstention share.

## Limits

Four producers, chosen for public version history, not at random; two report the same subject; LEHD gives one evaluated
pair per state. Releases are about a quarter apart. Faults are injected. The reference is always a later version of
the same source, so for new records there is nothing to compare with (9 to 45% of records of later Johns Hopkins and
Civil Protection versions have no earlier version). Nothing estimates how real faults and revisions coincide.

## Amendment, 2026-12-28

Two of the ten Johns Hopkins pairs use an older location format and match no log entry: an identifier-matching failure,
not an incomplete log. Over the **eight pairs that match**, the log lists at most 23% of the materially changed records
(under 1% in four pairs), and used as published it gives false faults on 0.93 of clean loads (0.91 with the unmatched
evaluated pair included). "Concentration did not generalise" means it held for the PUDL tables and not for the three
other producers evaluated; it does not show that it is particular to PUDL.
