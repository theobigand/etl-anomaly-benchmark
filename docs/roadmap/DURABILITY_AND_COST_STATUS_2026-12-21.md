# Evidence durability and computational-cost status, 2026-12-21

## Artifact store

- `scientific-artifacts/` (4.1 GB): the main manifest verifies 17,305 files and all fourteen per-study manifests verify (batch pilot, E4 to E10, neural reliability, isolated cost, rules versus models and the logs).
- Not in any manifest: `aborted_cmp_checkpoints_attempt1` (aborted attempt kept), `pilot_merged_replay_2026-12-04`, six `replay-src-*` exports (reproducible from Git at their recorded commits, excluded by design) and the running mechanism-sensitivity study (manifest written when it ends). Nothing was deleted or moved.
- The same-disk copy named `scientific-artifacts-backup-2026-12-05` no longer exists at its old path; the later `scientific-archive-2026-12-11` (720 MB, read-only, with restore check) is the same-disk copy that remains. It predates every study from E5 on.
- No independent device was mounted (`/Volumes` lists the system volume and the scratch volume `etlcs`, which is on the same physical disk family and is scratch, not a backup). Same-disk copies do not protect against disk failure. Required owner action: connect a physically separate, authorized device, then run `rsync -a` of `scientific-artifacts/` and `scientific-archive-2026-12-11/` to it and verify with each manifest.

## Computational cost

Existing infrastructure (isolated cost protocol, 2026-12-21): one process at a time, single thread, calibration workload before and after every run, load and memory start limits, per-run partition, injection, featurization, fit and scoring seconds, scoring milliseconds per 1,000 units, peak resident memory and its increase over the loaded table, timeouts.

Gaps for a full latency and throughput study: single-unit scoring latency (median and tail over one-unit calls), throughput as a function of batch size, and memory separately for fit and scoring. None is built in this milestone.

The campaign was not repeated: the registered quiet condition (five-minute load average at most 5.0, at least 2 GB free memory, 20 GB free disk) is not met while the mechanism-sensitivity runs and the test suite are active, and the owner's applications were not closed. The threshold was not lowered. The ready-to-run command is the existing isolated campaign; earlier relative timings stay labelled loaded-machine timings and are not described as reliable.
