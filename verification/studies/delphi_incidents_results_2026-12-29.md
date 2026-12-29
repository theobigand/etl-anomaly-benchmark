# Processing incidents of one producer: screening and fault propagation (#521, 2026-12-29)

Protocol `docs/roadmap/DELPHI_INCIDENTS_PROTOCOL_2026-12-29.md`: eligibility rules committed before the candidates were
queried, checks before they were computed. Retrospective and exploratory. Output:
`verification/evidence/delphi_incidents_2026-12-29/report.json`; raw answers in the local store.

## Eligibility: four incidents of five required

No detector comparison runs. The per-candidate outcomes are in the protocol's screening section. Together with the US
Census workforce incident, two producers now have isolated documented processing faults with both versions, and neither
has five.

## Registered checks

The registered definition of a faulty issue (any value more than 0.1% from the last one served) is too wide here:
ordinary source revisions meet it, so the calibrated statistics had fewer than ten earlier issues, or none, and **no
calibrated detection is counted**. For the survey weights the within-issue change on the first affected issue (0.056)
equals that with corrected values (0.058): **the publication does not show the fault**.

Constraint checks over all issues so defined (fires on faulty / on corrected values / on other issues):

| Fault | Check | faulty | corrected | other |
|---|---|---|---|---|
| cumulative rate halved | never decreases | 20 of 29 | 6 of 29 | 3 of 3 |
| | rate over count, against previous issue | 2 of 29 | 10 of 29 | 1 of 3 |
| national rate inflated | at most 100,000 per 100,000 | 22 of 27 | 0 | 0 of 1 |
| | within the state rates | 22 of 27 | 0 | 0 of 1 |
| | rate over count, against previous issue | 22 of 27 | 26 of 27 | 1 of 1 |

## Breakdown of the large errors (chosen after the tallies: values more than 25% wrong)

* **Halved cumulative rates.** While old and new computations were mixed (issues of 4 to 9 November), all 50 states
  showed a cumulative value that decreased; with corrected values none did. From the issue of 11 November every served
  day was halved and **no state showed a decrease**, although the values were still wrong until 19 November. Over all
  issues the yes/no rule also fires on ordinary source revisions (17 of 21 other issues, never more than four states),
  so it is not specific as registered; a threshold on the number of states would separate them, chosen after the fact.
* **The same incident against the previous issue.** Rate over count changed at onset (4 November) and when the halving
  reached the remaining days (11 November) and was silent while the values stayed wrong.
* **Inflated national rates.** A range constraint and the comparison with the state rates, computed by a separate
  path, found 22 of 27 issues, with nothing on corrected values or on the unaffected issue, throughout the fault and
  without history. The five missed issues carry too small a value in one recent day.

## Reading

| Comparison tried | Halved rate | Inflated national rate | Survey weights |
|---|---|---|---|
| checks within one publication | fired only while partial | a physical bound fired | the tested statistic did not fire |
| against another part of the output | not tested | parts against whole fired | not available |
| against the previous issue | at onset and spread only | not specific | not tested |
| against an outside reference | not tested | not tested | not tested |

That the uniform halving and the duplicate weights would need outside information is not shown: only the checks above
were tried. The detection of the faulty values in the corrected history (by comparing releases) is how they were
identified, not an evaluated control.

Three incidents of one producer: the table describes them and ranks no method. The duplicate-weight attribution is the
weakest of the four eligible incidents.
