# Partial and complete scale faults at a second producer: World Development Indicators (#521)

Registered before any archive file was downloaded or any value read. The owner approved the design on 2026-12-29.
Retrospective and exploratory.

## Source and incidents

The World Bank publishes dated errata ([data updates and errata](https://datahelpdesk.worldbank.org/knowledgebase/articles/906522-data-updates-and-errata))
and keeps each release as an [archive](https://datatopics.worldbank.org/world-development-indicators/wdi-archives.html).
**Seen before this protocol:** the notices quoted here and the archive file names.

1. **National accounts, 2016** (partial). "On July 8 an update was processed to correct the scale of national accounts
   GDP expenditure and value added components for Iceland, Ireland, Japan, Switzerland, and United States from 2010 to
   2015" (the notice also names other series; only this clause states a scale fault).
2. **Electric power losses, 2012** (expected complete). "Electric power transmission and distribution loss data have
   been corrected to the proper scale" (March 2012 release).

The notices state a wrong scale, not whether it arose in the Bank's processing or in a delivery to it. That is weaker
attribution than the earlier producers' rule requires, and is reported as such; these incidents are not counted towards
a five-incident panel.

## Versions

Corrected: the first archive after the notice. Faulty: the latest earlier archive that differs from it on the named
cells (2016: `2016_07` or `2016_06` against `2016_08`; 2012: `2011_12` or `2011_09` against `2012_04`). Previous: the
archive before the faulty one. If no archive holds the fault, record not recoverable.

## Faulty observations

A cell (country, indicator, year) **in the notice's scope** (2016: the five countries, 2010 to 2015, indicator codes
`NE.*` and `NV.*` in levels; 2012: codes `EG.ELC.LOSS.*`, all countries and years) whose value in the faulty archive is
at least five times larger or smaller than in the corrected one. Differences alone, outside the scope, are not faults.

## Checks, each read on one archive unless stated

| Check | Rule (fixed now) | Data it needs |
|---|---|---|
| step | a level differs by a factor of 5 or more from the previous year of the same series | the series |
| step inside the affected years | the same, using only 2010 to 2015 | the affected part alone |
| parts and whole | 2016: consumption + capital formation + net trade within 20% of GDP (current local currency); agriculture + industry + services between 50% and 110% of GDP | other series of the same archive |
| bound | a value-added share of GDP above 100%; losses above 100% of output | one cell |
| second calculation | 2016: current US$ within a factor of 5 of local currency over the official rate; 2012: losses in kWh over production against the published percentage, within a factor of 5 | other series |
| previous release | a current-price level differs by a factor of 5 from the same cell in the previous archive | history |

**Controls:** every check on the corrected archive for the same cells; on the faulty archive for all other countries
(2016) or other series of the group (2012) and, for step checks, the years before 2010.

## Readings

- **Replication**: the step check finds the joint on the affected series with clean years included, and finds nothing
  when only affected years are read, while corrected values raise neither. This is the propagation property; for a
  uniform factor the second half follows from arithmetic, so the empirical content is whether real faults are uniform.
- A check **remains informative under complete propagation** if it fires on affected cells and not on their corrected
  values when only affected years are read.
- A check that fires at the same rate on controls is not specific.

All results are reported per incident; no detector family is compared or ranked.

## Outcome of the natural study, and a controlled replication (registered before it was run)

Neither incident is recoverable. No archive holds the 2016 fault: the June archive predates the release it concerns and
the July archive was rebuilt after the correction (no named cell differs by a factor of five). For 2012, the December
archive was rebuilt after the correction; eleven cells of the September archive differ by that factor, but the median
ratio is 1 and they are scattered single years, so they are revisions and not the named scale fault. **No natural
replication results from this producer.**

**Controlled replication, injected faults.** It takes its shape from the 2016 notice and is not natural evidence.
Corrected archive `2016_08`; unit: one country; countries with GDP and its value-added components in current local
currency for 2000 to 2015. A fault multiplies cells of one country at a time by a factor of 1,000, 10, 2 or 1.1:

- **years**: 2013 only; 2010 to 2015; all years;
- **series**: components only; components and GDP in local currency; every amount, local currency and US dollars.

Checks, each a country statistic (largest absolute log ratio): step between consecutive years of a series; the same
reading only the affected years; parts against GDP (value added, expenditure); US dollars against local currency over
the official rate; current-price cells against the June 2016 archive. Each threshold is the 95th percentile of that
statistic over the same countries without a fault, so the false-alert level is fixed at 5% by construction. Measured:
share of countries whose statistic with the fault exceeds it. All cells of the grid are reported.

## Coverage across countries and over time (registered after the controlled replication above, before this was run)

Same data and injection (value-added and expenditure components only, factors 1,000 and 10, so GDP is left right).

- **Coverage:** in 2013, the fault reaches one country, then 10%, 25%, 50%, 75%, 90% and 100% of the countries
  (20 random draws of the set, seed 0; one country: each in turn).
- **Checks, per country:** step from 2012 to 2013 of the components (responds to a discontinuity); **peer comparison**,
  the distance of that step from the median step of all countries (responds to disagreement between countries);
  parts against GDP in 2013 (responds to the defect); current values against the June 2016 archive.
- Thresholds: the 95th percentile over countries of the fault-free statistic. Measured: share of affected and of
  unaffected countries flagged.
- **Over time:** the fault reaches all countries from 2010 to 2013 and is gone in 2014; each check's share of countries
  flagged in each year from 2008 to 2015.

The peer and step results at full coverage follow largely from arithmetic; the measured content is the fault size each
check resolves at this false-alert level and where coverage turns the peer comparison round.

## Calibration on other observations (registered before it was run)

Every threshold above was set on the same fault-free countries it was then read on, so its 5% level holds by
construction and says nothing about new data. The one-year checks (step, parts against GDP, peer comparison) are
read again, year by year from 2008 to 2015, with the same 120 countries and factor 10 in value added and expenditure:

- **other countries:** threshold from a random half of the countries, false alerts and detection on the other half
  (200 draws, seed 0; countries are kept whole, so their years do not cross the split);
- **earlier years:** threshold from the pooled country-years 2001 to 2007, read on each year from 2008 to 2015;
- **earlier years, contaminated:** the same, with a tenth of the countries carrying the factor-10 fault throughout
  2001 to 2007 (20 draws, seed 0). The first two assume a clean reference; this is closer to what a deployed check has,
  where no one has certified the history.

Measured: share of fault-free countries flagged and share of faulty countries detected, per year. The peer comparison
takes its median from the year being read; only its threshold comes from elsewhere.
