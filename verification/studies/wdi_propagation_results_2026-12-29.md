# Scale faults under partial and complete propagation at a second producer (#521)

Protocol: `docs/roadmap/WDI_PROPAGATION_PROTOCOL_2026-12-29.md`. Tool: `tools/wdi_propagation_study.py`.
Numbers: `verification/evidence/wdi_propagation_2026-12-29/report.json`. Retrospective and exploratory.

## Natural incidents: none recoverable

Two World Bank errata state a wrong scale (national accounts, July 2016; electric power losses, March 2012). Neither
faulty state could be recovered from the public archives: the 2016 archives before the correction either predate the
affected release or were rebuilt afterwards (no named cell differs by a factor of five), and the 2011 December archive
was also rebuilt. Eleven cells of the September 2011 archive differ by that factor, in scattered single years with a
median ratio of 1; they are revisions, not the named fault. **The Delphi propagation finding has not been replicated on
an independent natural fault.** An archive file dated to a release is not evidence that it holds what was released then.

A search of other producers (public errata and repositories of the US Census Bureau, LEHD, NOAA, the Bureau of
Economic Analysis, New York City Health, Our World in Data, Italy's Civil Protection, the Energy Information
Administration and PUDL release notes) produced no further candidate that was verified. That search was not exhaustive.

## Controlled replication: injected faults, not natural evidence

120 countries, 2000 to 2015; 109 have the official exchange rate. Each threshold is the 95th percentile of the
fault-free statistic between countries. Share of countries detected with a factor of 1,000 (10 in brackets):

| Fault reaches | step, all years read | step, affected years only | parts against GDP | US$ against rate | earlier release |
|---|---|---|---|---|---|
| components, 2013 | 1.00 (0.05) | no step exists | 1.00 (1.00) | 0.97 (0.06) | 1.00 (1.00) |
| components, 2010 to 2015 | 1.00 (0.05) | 0.05 (0.05) | 1.00 (1.00) | 0.99 (0.06) | 1.00 (1.00) |
| components, all years | 0.05 (0.05) | 0.05 (0.05) | 1.00 (1.00) | 1.00 (0.06) | 1.00 (1.00) |
| components and GDP, all years | 0.05 (0.05) | 0.05 (0.05) | 0.05 (0.05) | 1.00 (0.06) | 1.00 (1.00) |
| every amount, all years | 0.05 (0.05) | 0.05 (0.05) | 0.05 (0.05) | 0.06 (0.06) | 1.00 (1.00) |

- **What remains informative under complete propagation depends on which fields were transformed**, not on how many
  years: parts against GDP while GDP is left right (including a factor of 2), the US$ figure while it is left right, the
  earlier release as long as that release does not already hold the fault.
- When every amount is scaled in every year, every internal relation here is preserved and only history sees it. That is
  a property of multiplication, not a measurement.
- **Magnitude is set by the calibration.** The largest step over 16 years has a fault-free 95th percentile of about a
  106-fold change (redenominations, inflation), so it misses a ten-fold fault even where the joint is present. The
  earlier release resolves about 4-fold, the exchange-rate comparison about 12-fold, parts against GDP about 26% in the
  ratio. A factor of 1.1 is at the false-alert level for every check.

## Coverage and time (components, GDP left right; step read for one year)

| Countries affected of 120 | 1 | 12 | 30 | 60 | 90 | 108 | 120 |
|---|---|---|---|---|---|---|---|
| peer comparison, affected flagged | 1.00 | 1.00 | 1.00 | 1.00 | 0.06 | 0.06 | 0.05 |
| peer comparison, unaffected flagged | 0.05 | 0.06 | 0.05 | 1.00 | 1.00 | 1.00 | none left |

The figures are the same for factors of 1,000 and 10. Step, parts against GDP and the earlier release stay at 0.99 to
1.00 at every coverage. **Detection is not a smooth function of propagation:** the comparison between countries is
complete up to a quarter, flags everyone at half, points at the healthy countries beyond it and, with every country
affected, returns to about its background rate. The turn at half belongs to this comparison with a median under these
conditions, not to detectors in general.

Over time, with the fault in every country from 2010 to 2013: the step check flags the onset (2010) and the recovery
(2014), and in between only the background share, 0.05, so it responds to the discontinuity; parts against GDP and the earlier release flag each
faulted year, so they respond to the value; the peer comparison stays at its background rate, 0.05. A step read over a single year
does detect the ten-fold fault that the 16-year maximum misses: the observation unit changes what is detectable at the
same false-alert level.

## Calibration on other observations

The thresholds above were set on the countries they were read on. Read again on other observations (one-year checks,
factor 10, 2008 to 2015; ranges over the years):

| Threshold from | false alerts: step | parts | peer | faulty detected: step | parts | peer |
|---|---|---|---|---|---|---|
| other countries, clean | 0.06 to 0.07 | 0.06 to 0.07 | 0.06 to 0.07 | 1.00 | 1.00 | 1.00 |
| 2001 to 2007, clean | 0.02 to 0.07 | 0.05 to 0.09 | 0.01 to 0.06 | 1.00 | 1.00 | 1.00 |
| 2001 to 2007, a tenth of countries faulty throughout | 0.01 to 0.06 | 0.00 | 0.00 to 0.06 | 1.00 | 0.17 to 0.31 | 1.00 |

The nominal 5% is approximately kept out of sample and drifts with the period. A persistent fault in the history moved
the cut-off of the check that sees it (parts against GDP, which fell to under a third of the faulty countries) and not
of the checks to which a constant factor is invisible (the step and the comparison of steps). The clean rows describe
an ideal: a deployed check has no certified clean history.

## Limits

Injected, multiplicative faults in one dataset; one fault form; the coverage and controlled tables set thresholds on the countries
they are read on, so their 5% is by construction; the earlier release is taken to be right. No detector family is compared.
