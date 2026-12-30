# Accounting relations assigned from the producer's tables

Committed before any table-based relation was evaluated on any incident release.

## Status of the evidence

Retrospective and exploratory. The incidents, their wrong values, the title-based relations and the detectors' results
on them have all been read before (`ONS_CONSTRAINTS_PROTOCOL_2026-12-29.md`). Coverage gains or losses seen here are
not validation on unseen faults.

## Question

The earlier study attached relations to series from their titles. Would relations read from the statistics office's
own tables change what a relation can detect, and where relations fail, is that because they were attached wrongly,
because none is published, or because the fault leaves them true?

## Mappings

| Mapping | How a relation is assigned |
|---|---|
| Titles | the frozen rules of the earlier study, unchanged |
| Tables | read from the producer's published tables and series labels, below |
| Both | the union of the two |
| Both, screened on history | the union, keeping a relation only if the release preceding the faulty one breaks it nowhere |

No mapping reads the corrected release, a correction notice or any incident outcome to decide applicability.

### Tables mapping

`tools/ons_table_mapping.py` builds `verification/evidence/ons_mapping_2026-12-30/mapping.json` from six published
reference files (hashes inside), and reads no incident release.

| Source | Relation |
|---|---|
| Consumer trends current-price tables | classification codes: an item is the sum of its sub-items; national = domestic + net tourism; goods and services totals |
| Quarterly national accounts tables, current prices | the column identities listed in the tool, as the column headings state them |
| UK Economic Accounts reference tables | a column is the sum of the columns whose European accounts code extends its own by one level, on the same side of the account |
| Labour market tables A01 and A02 | active = employed + unemployed; population = active + inactive; all = men + women; age bands add up |
| Any current-price or volume flow table | annual = sum of four quarters for every series shown in it |
| Turnover series labels | total = home (domestic) + exports, for series whose label differs only in that word |

Chained volume aggregation across items is left out: the producer states that chained volumes are not additive.
Weighted index aggregation (production, services, prices) is left out: the weights of past releases are not published
with the series. A relation that the producer's own reference table contradicts, beyond rounding, is treated as
misread and removed before any incident release is opened; relations no table value can test are marked unchecked.
The reference tables are of the current vintage; series identifiers are stable, and a relation applies to a release
only if the release publishes every series in it.

Rounding allowance and residuals are those of the earlier study.

## Methods

Incidents, clusters, fitting and calibration on the previous release, the 20,000 sampled unchanged values, seed and
classical and rule detectors are those of the detector study. Each detector is fitted five times: on its own features,
and with the residuals of each of the four mappings added. Each mapping is also scored alone as a check that flags any
value in a broken relation.

## Operating points

Detectors: the 99th percentile of the calibration scores (nominal 1% per value), and, retrospectively, the threshold
giving the false-alert rate that the same mapping's check reached on that incident. Checks: the rounding allowance.

## Populations

- **Complete:** every wrong value of every eligible incident; a value in no relation is not flagged by a check.
- **Common covered:** values that take part in a relation under both the titles and the tables mapping.

## Measures, reported separately for each population

| Measure | Definition |
|---|---|
| Coverage | share of wrong values that take part in an evaluable relation |
| Recall | share of wrong values flagged |
| False-alert rate | share of sampled unchanged values flagged |
| Precision | wrong among flagged, unchanged values weighted to their full number |
| Fault specificity | of flagged wrong values, the share no longer flagged once corrected |
| Localisation | with k wrong values, the weighted share of wrong values among the k highest scores; ties shared |
| Area under the curve | ranking of wrong against unchanged values |

Unit of analysis: the 32 incident clusters of the earlier study; family values are means of members. Contrasts, with
10,000 cluster bootstrap resamples (seed 20261229): tables check minus titles check; screened check minus unscreened
union check; classical detectors given table residuals minus without any, and minus given title residuals; tables
check minus classical detectors without residuals.

## Why relations fail

Each wrong value is classed under each mapping as **unavailable** (no evaluable relation), **preserved** (every
relation it takes part in still holds) or **broken**. Values unavailable or preserved under titles but broken under
tables show a mapping failure; values preserved under both show a fault that keeps the relations true; values
unavailable under both show no published relation was found. Relations broken on unchanged values measure wrongly
attached relations.

## Expectations, written before running

1. The tables mapping covers more wrong values than titles for labour market and turnover releases.
2. It flags fewer unchanged values than titles.
3. Most newly covered wrong values still preserve their relations, because processing faults move whole blocks.
4. History screening lowers false alerts and costs little recall.
