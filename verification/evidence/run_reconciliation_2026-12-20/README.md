# Run-count reconciliation (2026-12-20)

`reconciliation.json` is written by `tools/run_reconciliation.py` from the durable result store and the committed study specs. Terms: a planned run is one configuration of the expanded spec; an attempt is one
line of an attempt log (resumed and reverse workers can attempt a run again); the final status is the status of the last logged attempt; a stored result is a result folder with a result file.

| Study | Planned runs | Attempts | Final status: completed / timed out | Stored results | Timed out and without stored result |
|---|---|---|---|---|---|
| Fifth (other sources) | 1,125 | 1,125 | 1,125 / 0 | 1,125 | 0 |
| Sixth (neural) | 750 | 752 | 747 / 3 | 748 | 2 |
| Seventh, main | 1,500 | 1,510 | 1,481 / 19 | 1,483 | 17 |
| Seventh, replicate 1 | 600 | 609 | 592 / 8 | 592 | 8 |
| Seventh, replicate 2 | 600 | 609 | 592 / 8 | 592 | 8 |
| Fit-cap study, main | 624 | 624 | 622 / 2 | 622 | 2 |
| Fit-cap study, replicates 1 and 2 | 312 each | 312 each | 312 / 0 each | 312 each | 0 |
| Tuned-neural study, main | 576 | 576 | 576 / 0 | 576 | 0 |
| Tuned-neural study, replicates 1 and 2 | 192 each | 192 each | 192 / 0 each | 192 each | 0 |
| Factorial pilot, main | 1,080 | 1,080 | 1,080 / 0 | 1,080 | 0 |
| Factorial pilot, replicate | 180 | 180 | 180 / 0 | 180 | 0 |

Findings: no run is missing or attempted outside the plan. The earlier statement "749 completed" of the sixth study counted completed attempts (749 of 752), not runs; the corrected figures are 747 runs
completed by last attempt and 748 stored. The seventh study's 35 timeouts are counted by last attempt; 33 have no stored result because two timed-out runs finished late and left a result file. The registered
analyses count a run as completed only when its result is stored, and keep every other planned run in the denominator, so no analysis result changes. Timings of all of these runs are loaded-machine timings.
