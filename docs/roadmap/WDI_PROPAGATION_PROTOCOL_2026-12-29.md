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
