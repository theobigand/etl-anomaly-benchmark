# Isolated cost campaign: registered protocol (2026-12-21)

Registered before any isolated measurement. It applies section 6 of `EVIDENCE_CLASSES_AND_TEMPORAL_PROTOCOLS_2026-12-20.md` after checking it against the machine, and records two amendments made before execution. The owner approved the protocol on 2026-12-21. Exploratory, injected evidence class, exposed tables only (the six tables below come from groups of earlier exploratory studies and are cleared against both reserved lists by `tests/test_exploratory_specs_clear_of_reserve.py`). No recall claim is made: the recall of each run is recorded only to match a cost to its evaluation.

## Check of the earlier protocol and amendments

- The earlier text admitted a five-minute load average up to 1.5 per core, which on this ten-core machine would allow fifteen busy processes and is not a quiet machine. Amendment: the start limit is a five-minute load average of at most 0.5 per core (5.0 here), at least 2 GB free memory (free plus inactive pages; the machine holds 4 GB of wired memory for other applications and no run of this campaign is expected to exceed 1.5 GB resident) and 20 GB free disk; the campaign waits up to 30 minutes and then stops. The same check precedes every run.
- A load average alone does not show contention in the last seconds. Amendment: a fixed single-thread calibration workload (forty 500 by 500 matrix products) is timed before and after every run. A run whose calibration time changes by more than 15 percent between the two, or whose load average one minute after the run exceeds the limit, is flagged unstable; flagged runs stay in the record and are reported, never silently dropped.
- Neural detectors take three repetitions instead of five (cost per run: minutes), recorded as a deviation. Uncapped neural cells run only on tables with at most 25,000 training rows; larger tables run the capped cell only. Tuned cells (isolation forest, k-nearest neighbours) run on tables with at most 40,000 training rows.

## Design

- Tables (training rows, columns): `openml_47059` (7,847; 6, small narrow numeric), `openml_40536` (5,864; 122, small wide mixed), `openml_45580` (8,327; 179, small very wide numeric), `openml_574` (15,949; 17, medium numeric), `openml_46939` (35,000; 80, medium wide mixed), `openml_46340` (73,617; 16, large narrow numeric).
- Cells: rule baseline, z-score, IQR; isolation forest, k-nearest neighbours, HBOS, PCA at defaults; isolation forest and k-nearest neighbours capped at 5,000 training rows; isolation forest and k-nearest neighbours tuned (eight configurations, label-free selection); autoencoder, VAE, Deep SVDD and LUNAR at defaults, capped at 5,000 rows, and the autoencoder with the lean tuning budget (four configurations).
- Order: all runs of the campaign in one seeded random order (seed 20261222); the first scheduled run of each table and cell is a discarded warm-up; five measured repetitions (three for neural cells).
- Environment: one thread per process (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` equal to 1 and `torch.set_num_threads(1)`), a fresh process per run, no tuning checkpoint directory (so selection is always timed), timeout 1,800 seconds per run, one detector seed (20261221) so repetitions differ in timing only.
- Measured per run: partition, injection, preprocessing (featurization), fit, scoring, end-to-end seconds; scoring milliseconds per 1,000 units; peak resident memory and the increase over the loaded table; for tuned detectors the number of configurations and the summed trial seconds; iterations and the convergence flag where the detector reports them; timeouts and failures.
- Reported per table and cell: number of measured repetitions, median, quartiles, relative interquartile range (flag above 30 percent), unstable-run count; across tables the median and range of the ratios capped to uncapped, tuned to default and family to family. With six tables no interval across tables is claimed; ranges are shown.
- Not measured: training under a stated wall-clock budget, GPU, more than one thread, per-detector profiling inside libraries, cost on other protocols.
- Never merged with earlier timings: every earlier exploratory study ran on a shared machine; its timings stay labelled loaded-machine timings.

## Outputs

`verification/evidence/isolated-cost-2026-12-21/` (specification, analysis) in the repository; the raw run log and the manifest in the durable store `scientific-artifacts/isolated_cost_2026-12-21/`.
