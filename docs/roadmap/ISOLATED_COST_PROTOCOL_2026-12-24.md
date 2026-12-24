# Registered protocol: isolated cost campaign with per-phase memory

Registered 2026-12-24, before any run. It repeats the campaign of
`ISOLATED_COST_PROTOCOL_2026-12-21.md` (same six exposed tables, cells, seeds, order seed,
repetitions, timeouts, thread settings, machine gate and instability flags; limits not lowered)
with these additions.

- **Per-phase memory.** The macOS physical footprint of the process (`proc_pid_rusage`, what the
  system charges to the process, native library allocations included) is read at phase ends, and
  the kernel's interval peak is reset before preprocessing, fit and scoring
  (`proc_reset_footprint_interval`). No sampling: the peak is the kernel's. Reported: after load,
  peak and end of each phase, end-to-end peak, and each peak above the phase start. Limits: freed
  memory that the allocator keeps stays counted, so a later phase can show a small increment;
  library imports made lazily inside a phase count in it; file-backed clean pages do not count.
  The process-wide `ru_maxrss` peak is kept for comparison with earlier records and is not a phase
  peak.
- **Latency and throughput.** Untuned detectors score batches of 1, 10, 100 and 1,000 rows 100
  times after the timed phases (median, 95th percentile, rows per second). Featurization of a row
  is not included.
- **Seeded Deep SVDD** as separate cells beside the historical ones, capped and uncapped.
- **Calibration overhead:** the threshold rules of the calibration study on one seeded score stream
  of 100,000 values (the cost does not depend on the table).
- **Hybrid overhead:** per load, profiling, each stage's score and the combined decision, on
  `seoul_bike` (the pilot cluster with a middle number of columns).
- **Scope.** Detector seconds of the single-row and micro-batch study on natural series
  (2026-12-23) are reused, not repeated. Not measured: more threads, GPU, energy.

A loaded-machine run is never labelled isolated: the gate refuses to start a run above the limit,
and runs flagged unstable stay in the record and are counted.
