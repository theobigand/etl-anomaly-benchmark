# Faults at pipeline stages, checked against imperfect references (#521)

Registered before any score was computed. The owner approved the design on 2026-12-27. **Exploratory, injected
faults.** Seen before: the column names, row counts, date ranges and the first two rows of the three tables, all of
which earlier exploratory studies had read. No table of the confirmatory reserve is used.

**Question.** How much of the advantage of a source-to-target check over a monitor of the output alone survives when
the copy of the source that the check reads is itself wrong, late or out of date, and for which fault sizes?

## What follows from the definitions, and is therefore not a finding

A check that recomputes the target from a perfect source finds every change the pipeline made and nothing else. No
comparison of source and target sees an error already in the source. A sum per group does not move when values are
exchanged inside the group. These cases are run only to test the code.

## Pipeline

One load is the records of one calendar day (one week for the fines). The pipeline keeps the records that pass a
business rule, joins a mapping from a key to a group, and writes an amount.

| Source | Load | Business rule | Mapping key to group | Amount |
|---|---|---|---|---|
| UCI Online Retail | day | not a cancellation, quantity and price above 0 | stock code to its first two characters | quantity times price |
| Road Traffic Fine Management, `Create Fine` events | week | amount above 0 | resource to resource modulo 10 groups | amount |
| French property sales (DVF) | day | nature is `Vente`, value above 0 | commune to department | value |

The retail and fines mappings are constructed, not taken from the producers. Each record has a key, assumed stable.
Loads with fewer than 20 kept records are dropped. In time order, the first 40% of loads are history, the next 30%
calibration and the last 30% test.

## Faults

Each test load is scored clean and with one fault of each kind, at shares of 1%, 5% and 20% of its records.

| Stage | Fault |
|---|---|
| extract | records missing at random; the last records of the load missing |
| load | records written twice |
| transform | amounts exchanged between records; keys joined to another existing group; amounts multiplied by 1.1 |
| upstream | amounts multiplied by 1.1 in the source itself, so the pipeline copies them faithfully |

A **persistent** variant puts the group fault or the amount factor into every load from the first, so history and
calibration contain it.

## Methods, by what they read

One score per load. Higher is more suspect.

| Reads | Method | Score |
|---|---|---|
| output and its past | volume monitor | absolute log of the row count over the median of the 8 previous loads |
| output and its past | profile monitor | largest absolute robust z, against the 8 previous loads, of row count, total, mean and standard deviation of log amount, and the share of each of the 10 largest groups |
| output | row detector | share of the load's rows above the 99th percentile of an isolation forest fitted on history rows (amount, group) |
| output and declared constraints | constraints | share of rows with amount not above 0, unknown group or repeated key |
| output and source keys | key reconciliation | keys missing, extra or repeated, over source records |
| output, source and mapping | total reconciliation | sum over groups of the absolute difference of totals, over the source total |
| output, source and mapping | record reconciliation | records missing, extra, repeated or with a different group or amount, over source records |

## Reference conditions

The pipeline always uses the true source and mapping. Only the checker's copy changes. Per load, the share of
records or keys concerned is drawn uniformly between half and one and a half times `q`, for `q` of 1% and 5%.

| Condition | What the checker's copy holds |
|---|---|
| exact | the truth |
| late arrivals | additional records that arrived after the load |
| later corrections | amounts amended after the load |
| incomplete copy | some records absent |
| outdated mapping | some keys still in their previous group |
| unknown rule | the records the business rule excludes (no `q`) |
| correction burst | later corrections at `q`; in 10% of test loads, at ten times `q` |

## Operating points and measures

The cutoff is the rank cutoff at a nominal 5% false-alert rate on the calibration loads, which carry the same
reference condition and no burst. The three reconciliations are also read at zero tolerance: any difference alerts.
Per source, fault and share: recall over faulted test loads, false-alert rate over clean test loads, and precision
recomputed for 10% faulty loads, recall times 0.1 over that plus the false-alert rate times 0.9. Results are given
per source and as their mean; three sources give no interval worth stating. Two injection seeds, `20261227` and
`20261228`.

## Readings fixed in advance

A method **finds** a fault at a share when its mean recall is at least 0.5 and its mean false-alert rate at most
0.10.

1. Under stable imperfection at `q`, record reconciliation at the calibrated cutoff stops finding faults whose share
   is below `q`, and still finds those at 20%.
2. In burst loads, record reconciliation alerts on more than half of the clean loads.
3. No monitor of the output finds a 1% fault of any kind.
4. Under persistence, the monitors of the output alert on faulted loads no more often than on clean ones.

Each reading is reported as met or not met. No method is ranked, and no result says anything about natural faults.

## Amendment 1 (2026-12-27, before any result was read)

The first run stopped on the property sales: the extract covers one department, so "commune to department" gives a
single group and no other group exists to misjoin to. The mapping for that source becomes commune to commune number
modulo 10, constructed like that of the fines. The run had written raw scores for the other two sources; they were
not opened, and all three sources are run again. The owner approved the amendment on 2026-12-27.
