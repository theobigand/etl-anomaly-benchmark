# Erratum: how exploratory study E4 was actually executed (2026-12-06)

Status: disclosure, written after execution. The registration `exploratory_e4_small_sources_2026-12-06.md` is unchanged and remains the
protocol of record. This note adds no hypothesis, arm, detector, seed, split or analysis.

## What the registration fixes and what it leaves open

Fixed by the registration: the panel, the 3,363 runs, the arms, the detectors, the owner seed 207645263 with one derived seed per
participation shared by arms and detectors, the `small_source` profile, one subprocess per run, a 900 s timeout, resumable execution,
and the analysis plan. Left open: how many runs execute at the same time and in what order. The registration therefore does not
forbid concurrency, but it also never planned the particular worker layout below.

## What happened

1. First launch from the registering commit `7d73ee77`: refused for all 52 attempted runs (missing `profile` on the subprocess command
   line). Already disclosed in the registration's own erratum; no data scored.
2. Main execution from a snapshot of the fixing commit (`replay-src-e4`): three workers by protocol set (P-NEST; P-SEQ with P-REL;
   P-TAB with P-TS), each with its own append-only attempt log. An earlier two-worker variant (P-NEST; all other protocols) was
   replaced at about 16:20 because slow P-SEQ runs held back the 2,475 fast P-TAB and P-TS runs.
3. Resume phase from a second snapshot at commit `bacb6470` (`replay-src-e4b`), which only adds a `--shard i/n` option: the remaining
   P-TAB and P-TS runs ran as four disjoint shards, and the remaining P-NEST runs as four disjoint shards. Completed digests were
   skipped.
4. Final state, taken as the latest attempt per run digest with a completed result winning: 3,363 runs, 3,243 completed, 112
   failed, 8 timed out. The run directories match the attempt logs exactly (3,243 results, 112 failure records, the 8 timeouts only in
   the logs). The raw attempt files hold 3,508 rows because of resumed duplicates.

## Effect on scientific outcomes

- Dataset eligibility, detector configuration, seeds, train and evaluation splits: not affected. The seed of a run is derived from its
  participation, not from the worker or the execution order, and the protocol sets and shards are disjoint, so no run is duplicated or
  skipped.
- Run completeness: not affected; verified by the digest comparison above and by the E4 manifest (`MANIFEST-e4.sha256`).
- Outcome calculations: not affected; the analysis reads only scores and ground truth.
- Timeouts (8): all are kNN or LOF on P-NEST for two large nested sources (4 each). Those detectors are the slow ones in the serial
  studies too, but several concurrent subprocesses on a 10-core machine with 16 GB of memory may have shortened the effective compute
  per run. A timeout caused partly by contention cannot be separated from a genuine one with the data kept. The 8 are disclosed as
  timeouts, not imputed, and no conclusion depends on them.
- Execution time and peak memory: not comparable with the serial studies. The overlap of the worker groups was not recorded, so E4
  makes no runtime or memory claim, and none should be taken from it.
- Comparability with E1 to E3: unchanged, because the comparison is by the sign of cluster-level contrasts, not by cost.

## Not done

E4 was not rerun serially: no scientific or reproducibility defect justifies it, and the cost would be high. A serial rerun of only the
8 timed-out runs remains possible if the owner wants those arms free of the contention doubt.

## Question for the owner

Accept this note as the record of the E4 execution layout, and decide whether the 8 timed-out kNN and LOF runs on the two nested
sources should be rerun serially (default: no)?
