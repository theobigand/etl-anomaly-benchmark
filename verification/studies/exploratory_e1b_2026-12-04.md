# Study E1b: P-TS amendment re-execution of the E1 integer-dtype failures (registered 2026-12-04)

Purpose `exploratory`; evidence class exploratory, not confirmatory. Amendment study to `exploratory-e1-2026-12-04`.

## Reason

In E1, every P-TS run of nine clusters failed with `TypeError: Invalid value ... for dtype 'int64'` (405 runs): the injected
float values could not be written into integer-typed series. The failed runs carry no detector outcome. The defect is recorded
in the E1 study note, which stays unchanged, and E1's attempt log keeps those 405 failures.

## Amendment

Series are held as floating point before injection (`protocol_engine.partition_units`, P-TS). Values, seeds, operators,
severities, detectors, preprocessing and budgets are unchanged; a float-typed series is unaffected, so earlier P-TS results
(pilot, S1, the three completed E1 P-TS clusters) remain valid.

## Design

Groups: the nine E1 P-TS clusters whose runs all failed on this defect (`panel.json`; E1-exposed already, the exposure ledger
lists them). Arms: the five E1 P-TS arms (registered level shift at 6 SD, level shift 2 and 12 SD, spike 4 and 16 SD, all
`series_scaled`). Seeds: derived from the owner seed, group and protocol exactly as in E1, so each participation has the seed it
would have had in E1. 9 clusters x 5 arms x 9 detectors = 405 runs. E1b results are analysed next to E1's P-TS results and are
never merged into E1's files; the combined P-TS view is a separate, labelled analysis.

## Authorization

The `exploratory` scope entry is rebound from the finished E1 panel to this panel (E1 has no scheduled run left). No
confirmatory source is touched.
