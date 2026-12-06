# Operational performance of E1, E1b and E2, with replay reproduction (2026-12-05)

Evidence class: exploratory. Source: re-execution of the registered E1, E1b and E2 campaigns on one laptop
(MacBook Air M4, 16 GB RAM, serial execution), because the original run directories were lost with a removed
working copy. Each study was replayed from the commit that registered it (E1 07cc28c9, E1b 525028c7, E2
e4b0ecad) with its registered specification, seed, panel and scope; the raw runs are kept outside the
repository in a durable local store. Nothing in the committed analyses was restamped or overwritten.

## Reproduction against the committed analyses

| Study | Committed completed runs | Replay completed runs | Result |
|---|---:|---:|---|
| E1 | 1,098 | 1,098 | `arms`, `complementarity_mean_by_arm`, `completed_runs`, `severity_curve` identical to the committed report |
| E1b | 405 | 405 | 405/405 completed; matches the committed integrity record |
| E2 | 268 | 272 | 7 of 8 arms identical; one arm differs only in fixed membership (below) |

- E1: the first pass completed 1,097 runs; one run (`nyc_tlc`, `ecod`, P-TAB shift 2.0) was killed by SIGBUS with
  no error text. A resumable second pass completed it. The crash remains in the attempt log. Before the retry,
  the affected arm differed in the fifth decimal of its mean (-0.04642 against -0.04639).
- E2: the replay completed `copod`, `ecod`, `hbos` and `iforest` on both P-NEST clusters, so the fixed-membership
  sensitivity set of that arm has five detectors instead of one (`pca`). The committed group contrasts are
  unchanged. Four runs that did not complete in the original execution completed here, so P-NEST completion
  depends on the execution environment (memory pressure and time limit). The committed E2 results stay the
  registered record; the replay is reported as a sensitivity observation, not a replacement.
- Timeouts are therefore environment-dependent and must be reported with their denominators.

## Operational findings (exploratory, single machine)

Attempts: E1 1,530 (1,098 completed, 432 failed), E1b 405 (all completed), E2 296 (272 completed, 8 timed out,
16 failed). E1 failures are the documented integer-dtype P-TS defect plus injection preconditions; E2 failures
are injection preconditions (no or too few candidates). The full taxonomy is in `failure_reasons`.

- Typical runs are cheap: median 1.3 s (E1), 1.6 s (E1b), 1.0 s (E2). Per protocol medians (completed runs): P-REL
  0.34 s, P-TAB 1.3 s, P-TS 1.6 s, P-SEQ 2.0 s, P-NEST 14.2 s.
- P-NEST dominates cost: peak resident memory up to 6.8 GB (median 1.7 GB) and a 690 s maximum; all 8 timeouts
  (`knn`, `lof` on the 15-minute limit) are P-NEST. P-TAB, P-TS, P-SEQ and P-REL stay below 1.3 GB.
- Runtime grows with the number of scored units (Spearman 0.92 for `zscore`; for `knn` 0.82 over completed runs and 0.74 when its 4 timeouts enter at the limit (a censored correlation, which can move either way; medians and means are the lower bounds)); detector medians
  among the vector detectors differ by about a factor of two (1.0 to 2.1 s), whereas protocol medians span
  more than a factor of forty; this is a descriptive contrast, not a tested variance decomposition.
- Pareto-efficient detectors by protocol (median recall against median runtime, pooled over groups):
  P-TAB iqr, zscore, pca, knn; P-TS zscore, knn; P-SEQ, P-REL rule_baseline; P-NEST rule_baseline. The pooled medians mix
  different groups per detector and are descriptive, not a ranking. `hbos` is never Pareto-efficient;
  `knn` buys its recall at the largest cost. In P-NEST, `knn` and `lof` have the same median recall as `rule_baseline` (0.85) but 4 of 8 runs time out, so their runtime median is a lower bound of about 470 s against 13.4 s; an earlier version of this report ranked `knn` cheapest there because it used completed runs only (median 9.7 s). Timed-out runs enter every cost summary and the front at the limit; `scaling_by_detector` stays over completed runs and `scaling_by_detector_lower_bound` includes the timeouts, sized from completed runs of the same configuration (448 of 2,231 attempts cannot be sized: failed runs and some timeouts).

## Limits

One machine under serial load; no production-scale claim. Runtime covers the whole detector run (injection,
fitting and scoring); shared preparation is not separated because it is not instrumented. Failed and timed-out
runs carry no measurement and are never counted as zero; statistics including timeouts are lower bounds.
Peak memory is the per-run process maximum. Artifact integrity does not establish methodological validity.

## Files

- `operational_performance.json`: all distributions, censoring-aware lower bounds, scaling, failure reasons.
- `figures/runtime_memory_by_detector.png`, `figures/cost_versus_detection.png`.
- Regenerate: `research/operational_performance.py` and `research/operational_figures.py`
  (`--study NAME=DIR` per replay directory).
- Replay provenance (SHA-256 of each `attempts.jsonl`): E1 `262a723b78ed3101be36d6eb2b2232398642d80e286217477e6882ddaccdde96`
  (1,098 results), E1b `6dda873de2f59b46019e155c06afe42b05bd23835934afd506c0fc685bfc4a34` (405),
  E2 `1e61f228c88fcd29d73f62daabb4ecce95f1fabfc06e706731de4ecd88331bde` (272).

## Correction 2026-12-06

The cost front now uses the lower-bound runtime (timeouts at 900 s), the report separates `missing_artifact` outcomes from detector failures, and a cell with only failed runs yields counts without a distribution. The committed counts of completed runs are unchanged.
