# Faults at pipeline stages, checked against imperfect references (#521, 2026-12-27)

Protocol `docs/roadmap/STAGED_RECONCILIATION_PROTOCOL_2026-12-27.md`, committed before any score. Exploratory,
injected faults, three transaction tables already read by earlier studies; two key-to-group mappings are
constructed. Output: `verification/evidence/staged_reconciliation_2026-12-27/report.json`; per-load scores in the
durable store. Test loads: 92 retail days, 210 weeks of fines, 75 days of property sales; two injection seeds.
Figures are recall / false-alert rate, means over sources.

## Readings fixed in advance

| Reading | Result |
|---|---|
| 1. Under stable imperfection at `q`, calibrated record reconciliation stops finding faults whose share is below `q` and still finds 20% | **met** |
| 2. In burst loads it alerts on more than half of the clean loads | **met** (0.99 and 1.00) |
| 3. No monitor of the output finds a 1% fault of any kind | **not met**: the declared key constraint finds every repeated record (1.00 / 0.00) |
| 4. Under persistence, output monitors alert on faulted loads no more often than on clean ones | **met, and uninformative**: they did not without persistence either |

## Monitors of the output alone

The volume monitor, the profile monitor and the isolation forest alerted on faulted loads about as often as on
clean ones for every fault and share, **including a 20% loss of records** (volume 0.04 / 0.02). Loads differ by
large factors from one day or week to the next: the calibrated cutoff on the row count is an absolute log ratio of
0.79 to 1.45, and a 20% loss is 0.22. A post hoc monitor against the same weekday of the four previous weeks, on
the two daily sources, did not change this (recall 0.01 to 0.09 at every share). Declared constraints found repeated
keys, and in the retail table a part of the misjoins, to groups absent from history (0.33 / 0.00 overall).

## Reconciliation

**Exact reference** (a test of the code, not a finding): record reconciliation finds every target-stage fault with
no false alert, except exchanges between records of equal amount (0.85 at 1%); it finds no upstream error.

**Imperfect reference.** Record reconciliation, calibrated cutoff, records missing at random:

| Checker's copy | 1% missing | 5% missing | 20% missing |
|---|---|---|---|
| late arrivals, `q` = 1% | 0.60 / 0.09 | 1.00 / 0.09 | 1.00 / 0.09 |
| late arrivals, `q` = 5% | 0.19 / 0.04 | 0.75 / 0.04 | 1.00 / 0.04 |
| later corrections, `q` = 5% | 0.15 / 0.05 | 0.63 / 0.05 | 1.00 / 0.05 |
| incomplete copy, `q` = 5% | 0.15 / 0.05 | 0.64 / 0.05 | 1.00 / 0.05 |
| outdated mapping, `q` = 5% | 0.09 / 0.05 | 0.31 / 0.05 | 0.95 / 0.05 |

- **With any difference as the alert rule**, false alerts are 0.98 to 1.00 under every imperfection with a rate
  (each load has at least one affected record, by design) and 0.67 when the business rule is unknown to the checker.
- **A calibrated cutoff absorbs stable noise and hides what is smaller than it.** The limit follows largely from
  the uniform noise assumed: a fault adding share `s` to a disagreement of width `q` crosses the cutoff in roughly
  the fraction `s/q` of loads. The 1% and 5% rows bear this out; it is not an independent discovery.
- **A burst defeats it.** Corrections at ten times their usual rate alert on every clean burst load, and with 10%
  of loads in bursts the overall false-alert rate is 0.15 to 0.18.
- **A check that reads less is immune to faults in what it does not read.** Key reconciliation is untouched by later
  corrections and outdated mappings (missing 1%: 1.00 / 0.00) and sees no wrong value.
- **No level of aggregation dominates.** For a 1% misjoin under corrections at 1%, group totals reach 0.89 against
  0.49 for records; for missing records under late arrivals at 5%, records reach 0.19 and totals 0.09. A possible
  reason, not tested: random corrections partly cancel inside a sum.
- **A persistent fault is absorbed by calibration.** When the fault is in every load from the first, calibrated
  record reconciliation with an exact reference recalls 0.07 to 0.14, since the calibration loads carry the same
  disagreement; the zero-tolerance rule recalls 1.00. This was not among the readings fixed in advance.

At one faulty load in ten, a recall of 1.00 with 0.09 false alerts is a precision of 0.55; with 0.04 it is 0.74.

## What the sources disagree on

The unknown business rule matters where it excludes many records: a 1% loss is found in 0.04 of retail loads and
0.07 of property loads, against 1.00 on the fines, where the rule excludes 36 of 150,000 records.

## Limits

Injected faults; three tables, no interval. The imperfections are drawn independently per load, uniformly and
independently of the fault; real revisions cluster (see [observed revisions](observed_revisions_results_2026-12-27.md)) and may correlate with the faults. Records carry a
stable key, which many sources lack. The monitors are simple and untuned: the result says that these did not see
these faults against this variation. A run that stopped on the property mapping is recorded in the protocol's
amendment.
