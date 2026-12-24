# Confirmatory decision brief (2026-12-24)

For the owner to decide whether to run a confirmatory study. It activates nothing: no amendment is
signed, no freeze record is written, no reserve table, label or score was read, and no study was run.
Every figure is taken from existing records, named at the end.

## Is a confirmatory study needed?

Not for the thesis as it is now written. The manuscript claims a benchmark design and exploratory
findings, and says that no detector family is shown superior. None of those claims needs
confirmation.

It is needed only for a sentence of the form "rules (or classical detectors) detect more of these
injected faults than the other family". Even a successful study would support that sentence for one
contrast, one unit (tabular rows), injected faults and a difference of the registered size. It would
say nothing about natural ETL faults.

## What would be tested

- **Primary:** rules minus classical learned detectors, recall at the 1% alert budget, tabular units,
  source cluster as the unit.
- **Secondary, no confirmatory claim:** classical minus neural, rules minus neural.

**A definition must be fixed before registration.** Exploratory work since the design shows that the
contrast changes sign with whether a family is represented by its average detector or by its best
one on each table. The registered text must say which, or name the detectors. Choosing it now, with
those results seen, must be declared as a choice made after exploratory outcomes.

## The smallest effect of interest

| | 0.05 (registered, in force) | 0.10 (amendment of 2026-12-19, not in force) |
|---|---|---|
| Meaning | five more faults detected per hundred, at the same number of alerts | ten more per hundred |
| Clusters needed (design effect 1.3) | 416 | 107 |
| Reason | registered before the pilot's result was known | feasibility only, proposed after the pilot's result was known |

Nothing in the project shows that 0.10 is the smallest difference that matters to an operator. A
result that is inconclusive at 0.10 does not show the absence of a difference between 0.05 and 0.10.

The amendment takes effect only with (1) a dated frozen list of at least 107 unopened clusters,
(2) time order and upstream licence terms read, or their absence recorded, for each, and (3) the
freeze lifted with a bound authorization record.

## Sizing and supply

- Planning standard deviation 0.181 (pilot, 15 clusters) times a registered factor 1.755 = 0.318.
  Contrast alone at 0.10: 82 effective clusters analytically, 104 to 130 raw.
- The three-contrast family at the measured neural variability (ratio 1.62, upper limit 2.57): 234 to
  286 raw clusters; not covered under conservative readings. The plan is the single contrast.
- Supply in the extended candidate list: 225 (cautious) to 259 (best case). The cautious count ranges
  from 109 to 225 over 36 duplication rules, and is 152 if every shared uploader or community name
  counts as a link. The single contrast at 0.10 is covered under all of these, the thinnest by 2
  clusters (109 against 107). At 0.05 (416) no reading covers it.

## Independence

The design effect 1.3 is an assumption; the empirical median was 1.17 (1.42 for small sources). Many
candidate clusters are Zenodo records whose independence rests on stated authors. Origin and licence
have not been read for the listed tables, and any table whose terms forbid use reduces the supply.

## If the study stays exploratory

The thesis is complete and defensible as an exploratory benchmark study. The cost is that no
comparative claim is confirmed, which the manuscript already states. The reserve keeps its value for
a later study.

## Decisions still needed to run it

1. Accept 0.10 as a feasibility concession, or keep 0.05 and not run.
2. Fix the family representation (average, best, or named detectors).
3. Read origin and licence terms; choose the cluster-independence reading.
4. Sign and date the freeze record; register the protocol with its digest.
5. Approve the unit, lift the freeze, and issue the bound authorization record.

**Recommendation:** do not run it for the thesis. The single contrast would need the reading work of
step 3 on more than a hundred tables, and at 0.10 it would answer a narrower question than the one
the exploratory results have shown to matter (which mechanism, what information, which family
representative).

## Sources

`CONFIRMATORY_DESIGN_ASSESSMENT_2026-12-20.md`, `CONFIRMATORY_FAMILY_SIZING_2026-12-20.md`,
`CONFIRMATORY_FREEZE_PACKAGE_2026-12-20.md`, `CONFIRMATORY_PROTOCOL_DRAFT_2026-12-18.md`,
`verification/confirmatory_effect_amendment_2026-12-19.md`.
