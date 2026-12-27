# Prospective confirmatory feasibility (issue #331, 2026-12-27)

A planning assessment. It registers, opens and runs nothing. No reserve table, label or score was read; the
sizing uses exposed stored runs only. The owner approved preparing it on 2026-12-27.

## What the three recent studies change

- **Information access.** The domain rules' lead does not come mainly from reading test rows, so a fair contrast
  can give both sides the training rows only.
- **External generator.** The main contrasts keep their sign under faults written by others, so an estimand need
  not depend on this project's injectors.
- **Calibration history.** About 40 exchangeable clean loads suffice for a rank cutoff, but not in recorded
  order. A batch-level confirmation at a fixed false-alert level would be testing a level that is not held in
  order; only the row-level budget contrast is a candidate.

## Candidate estimands

Common to all: tabular rows, recall at a 1% alert budget, constraints and models read from training rows only,
classical detectors named in advance (isolation forest and nearest neighbours), fault kinds weighted equally,
one cluster per independent publisher.

| | Contrast | What a result would tell an operator |
|---|---|---|
| A (registered) | rules minus classical | the original question; its sign depends on how each family is represented, which must be fixed after exploratory results were seen |
| B | domain constraints read from training rows minus encoded classical | whether writing constraints of seven classes beats a detector given the same rows |
| C | fitted constraint rules (no domain classes) minus encoded classical | which tool to deploy with no domain knowledge |
| D | encoded minus numeric-only classical | whether to encode non-numeric columns |

## Effect of interest

**0.05 is kept.** At a 1% budget it means five more faulty rows found per hundred faulty rows for the same
review work. That is still a convention: no operator study supports it, and nothing supports 0.10 except the
size of the corpus. The observed exploratory differences are not used to choose the effect.

## Sizing from exposed runs

Registered rule unchanged: standard deviation times 1.755, design effect 1.3, two-sided 0.05, power 0.80.
Six exposed tables, two seed sets, this project's generator and the external one
(`tools/feasibility_sizing.py`; `verification/evidence/feasibility_sizing_2026-12-27/report.json`).

| Contrast | Mean difference seen | Standard deviation | Raw clusters at 0.05 | Raw clusters at 0.10 |
|---|---|---|---|---|
| B | 0.35 to 0.46 | 0.11 to 0.18 | 158 to 392 | 42 to 101 |
| C | -0.03 to 0.08 | 0.16 to 0.19 | 331 to 476 | 85 to 121 |
| D | 0.02 to 0.09 | 0.03 to 0.09 | 16 to 111 | 7 to 30 |
| A | (registered rule) | 0.181 pilot, 15 clusters | 416 | 107 |

Six tables give a very unstable standard deviation: the range across seed sets and generators is the honest
reading, not any one row. These are analytic figures for one contrast, without multiplicity.

## Independence and supply

- **One correction to the candidate list of 2026-12-20.** `cubico_kelmarsh` is listed as unexposed, but the
  batch pilot of 2026-12-19 and three later batch studies ran detectors on it. It should be removed: 224
  cautious clusters, not 225 (258, not 259, in the best case). No other candidate appears in a later study's
  per-table results.
- **Counts after the removal.** The removed table is alone in its cluster, has no record-metadata link and was not
  matched by content under the original duplication rule. So the count with every shared uploader or community
  name linked is 151 (was 152), and under the original duplication rule 188 cautious and 218 best case (were 189
  and 219). The lowest of the 36 rules gave 109: **not recomputed**; it is 108 or 109, since the stored record does
  not say whether that rule had already removed the table. Earlier dated documents keep their own figures.
- Upstream terms were not read for the Zenodo candidates.
- **A different source of clusters** would give independence by construction: open-data portals, one cluster per
  publishing organisation, with stated licences. Catalogue metadata read on 2026-12-27 (no file opened):
  data.gov.uk lists 651 publishers with CSV datasets, open.canada.ca 77, and data.gouv.fr 28,155 CSV datasets.
  These are upper bounds before the row floor, the duplication rules and removal of publishers already used.
  Supply of publishers is therefore not what stops a confirmation; acquisition and reading work is.
- Non-numeric columns are needed for D. How many candidates have them is not known from metadata.

## Recommendation: no-go for now

1. **A** stays out of reach at 0.05 with the present candidates (416 against 224).
2. **B** could fit the candidates if its standard deviation were at the low end, but it is the least informative:
   the injected faults mostly break exactly what constraints express, so the answer is largely built into the
   faults. A confirmation would add precision to a statement that natural faults could overturn.
3. **C** is the useful practical question and does not fit at 0.05.
4. **D** is the cheapest and the narrowest: its sign already reverses on numeric faults, so it is a statement
   about a fault mix.

A confirmatory study is worth reopening if a second producer of natural faults appears (#521), because then
the faults would not decide the answer in advance. It is reopened by that evidence, not by a date; the reserve stays sealed.
