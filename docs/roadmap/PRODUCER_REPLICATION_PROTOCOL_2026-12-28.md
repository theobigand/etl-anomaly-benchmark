# Reference revisions across producers, operating points and revision logs (#521)

Registered before any score or version difference was computed for the new producers. The owner approved the design on
2026-12-28. **Retrospective replay of published revisions with injected faults. Exploratory.**

## Eligibility of a producer (fixed before any value was compared)

1. A producer other than EIA/PUDL; files public without registration.
2. At least three complete historical versions retrievable by a stable identifier (release or commit).
3. A record key unique in at least 99.9% of the records of each version.
4. The same key and at least one numeric measure in every version used.
5. Records carry a period that gives loads of at least 20 records.
6. At most 2 GB to download.

Revision behaviour is not a criterion.

| Candidate | Decision |
|---|---|
| US Census LEHD, Quarterly Workforce Indicators | eligible: releases R2026Q2, R2026Q3, R2026Q4 (only these three are kept) |
| Johns Hopkins CSSE, US county series | eligible: repository history |
| Italian Civil Protection, province series | eligible: repository history |
| BLS QCEW; HM Land Registry yearly files | not taken up: only the current version was found (criterion 2) |
| NCBI ClinVar monthly archives | not taken up: measures are mostly text and records move between date periods (4, 5) |

Johns Hopkins and Civil Protection both report COVID-19, so they are two producers and one subject.

**Seen before this protocol:** file lists and headers; the Johns Hopkins errata rows and commit history read in an
earlier correction-log check and pilot (which compared old and new values of faults, not revision rates); the count of
Italian *regional* daily files changed after first publication (374 of 1,782). No QWI value has been read. PUDL results
under [the earlier replay](CLUSTERED_REVISIONS_PROTOCOL_2026-12-27.md) are known.

## Versions, records, loads

| Producer | Versions | Key (load period in bold) | Measures (total first) | Group for aggregates |
|---|---|---|---|---|
| QWI, `sa_f_gc_ns_op_u`, states AK AL AR AZ CA CO (first six by postal code) | the three releases | **year, quarter**, county, sex, age group | Emp, EmpEnd, HirA, Sep, EarnS | age group |
| Johns Hopkins, `time_series_covid19_{confirmed,deaths}_US` | last commit before 1 Jan, Apr, Jul, Oct, from 2020-07-01 to 2023-01-01 | **date**, UID | confirmed, deaths | state |
| Civil Protection, `dpc-covid19-ita-province` | same eleven dates | **date**, region code, province code | totale_casi | region |
| PUDL (rerun, for the new operating points) | as before | as before | as before | energy source |

Records with a repeated key are dropped. Successive versions form a pair: output from the earlier, reference from the
later, loads present in both. Each QWI state is a separate series of one producer. A record recurs in several pairs, so
pairs and loads are not independent samples: every result is given per producer (and table), as the mean and range over
pairs, and nothing is pooled across producers.

## What is described about the revisions

Per pair: share of loads with any disagreement at exact equality and at 0.1%; share of records disagreeing at exact
equality but not at 0.1% (storage and rounding); share added and removed; share of materially disagreeing records held
by the tenth of loads with most of them. Per series: share of keys revised materially in at least two pairs
(repeated revision), and share of the later versions' records that have no earlier version (they could not be checked
against history). **Reading R1:** revisions are *concentrated* for a series when the top tenth of loads holds at least
half of the materially disagreeing records, on the mean over pairs.

## Faults

As in the earlier replay (missing at random, missing last keys, repeated, exchanged values, values multiplied by 1.1;
1%, 5%, 20%; seeds 20261227, 20261228), and:

* **magnitudes:** the total column multiplied by 1 + d, d = 0.0005, 0.0009, 0.0011, 0.002, 0.01, 0.1, on 5% and 20%
  of records (tolerance 0.001; integer counts are not rounded back);
* **overlap:** the multiplication by 1.1 and the loss of records, at 5%, placed only on records that changed between
  the versions, and only on records that did not; the same loads for both (those with enough of each);
* **persistent:** missing at random and multiplied by 1.1 at 5% in every load of every pair.

## Operating points (record reconciliation; key and aggregate kept at strict and 5%)

At tolerances 0, 1e-6, 1e-4, 1e-3, 1e-2:

* **strict:** alert on any disagreement. Deployable.
* **percentile, 1%, 5% and 10% budgets:** split-conformal cutoff on the clean loads of earlier pairs. Deployable.
* **matched, 1%, 5% and 10%:** the cutoff that holds the budget on the evaluated pair's own clean loads.
  **Not deployable**: it reads the loads it is judged on.

For each, recall and achieved false-alert rate; precision at faulty-load prevalences 1% and 10%; and, between strict and
the deployable 5% percentile, the **break-even cost ratio** c = (1-p)(F_s - F_p) / (p (R_s - R_p)): strict has the
lower expected cost when a missed faulty load costs more than c unnecessary alerts.

**Reading R2:** on a series, strict is preferable to the 5% percentile for a fault *without cost assumptions* only when
it has higher recall and no higher false-alert rate (and conversely); otherwise report c. No method is called better
overall.

## Revision logs and three states

The three-state rule of the earlier protocol, read with: the complete log (built from both versions; privileged, zero
false faults by construction); entries lost with probability 0.01 and 0.1; 10% of unchanged records added wrongly
(inaccurate); and the changed keys of the **previous** pair only (delayed: available when the check runs). Reported:
recall (decided "fault"), false faults, abstention on clean and faulty loads, coverage (share of loads decided), missed.
An abstention is never a detection.

**Published log.** Johns Hopkins publishes `Errata.csv` (update date, file, location, date, old, new, comment). For each
pair the entries of the US files dated after the earlier and not after the later version are the log, matched on
`Combined_Key` and date. It is read as published, with the reference. Reported: the share of entries that can be
matched, the share of records materially revised that it lists, the share of listed records that did change, and the
three states. Its comments are tabulated by whether they contain a fault word (error, incorrect, mistake, bug, typo,
duplicate, wrong); "correct" alone states a change, not that the earlier value was a processing error.

**Reading R3:** the published log supports abstention when three states give a false-fault rate on clean loads at most
half the strict false-alert rate while recall on 5% multiplied values stays at least 0.9.

## Limits fixed in advance

Releases are about a quarter apart, not the delay at which a load is checked. Faults are injected. QWI gives two pairs,
so one evaluated pair per state for anything calibrated. Nothing estimates how faults and revisions are associated in
reality. A result on these producers is not a result on ETL pipelines in general.
