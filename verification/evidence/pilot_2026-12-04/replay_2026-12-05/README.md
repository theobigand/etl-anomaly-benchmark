# Pilot replay (2026-12-05): recovery of the lost raw run directories and reproduction check

The raw run directories of the pilot (original rule-v1 campaign, 223 scheduled runs, and the rule-v2 rerun) were lost with a deleted worktree. They were re-created by
replaying the registered campaigns at their registering commits. The replayed directories live in `Master Thesis Bootcamp/scientific-artifacts/` (outside the repository,
covered by `MANIFEST.sha256`); this folder keeps the analysis reports of the replay and the recorded snapshot HEADs. The original committed reports in `../analysis/` are unchanged.

## Method

- Original campaign: `git archive f90c25d7`, throwaway snapshot repository (the runner records `git rev-parse HEAD`; the snapshot HEAD `9717c082...` is therefore NOT the original commit),
  `pilot_runner.py` with the frozen panel, seed 207645263, 900 s timeout. Output `pilot_rule_v1_2026-12-04/`.
- Rule-v2 rerun: `git archive f90dc60d` (the commit that holds both the injection fallback of `c3eb8d18` and the `--only` selection; `c3eb8d18` alone lacks `--only`, and that first
  launch, which executed no run, is kept as `pilot_rule_v2_rerun_2026-12-04.attempt1_wrong_commit_c3eb8d18.log`). Snapshot HEAD `c20237f9...`. The committed selection file lists 5
  participations (44 runs); the two consistency-check participations of the original rerun (`ccin2p3_slurm` P-TAB, `ea_hydrology` P-TS, 18 runs; named in `verification/injection_rule_v2_verification.md`,
  not in the committed file) were run in a second launch into the same directory from `rerun_consistency_participations.json`, giving the original 62 attempts.
- Merged view: symlinks to the 153 completed original runs and the 44 rerun runs (the 18 consistency runs share their directory names with the originals and are not counted twice, as in the committed
  merged report, 197 runs); `attempts.jsonl` is the concatenation of both campaigns (285 attempts).
- Analysis: `research/pilot_analysis.py` unchanged, with the committed mapping, exposure ledger and schedule, plus `--exposure-ledger` (the original reports have no `artifact_integrity` block;
  the replay reports add one: 153 and 197 runs checked, 0 violations).

## Result: exact reproduction at the level of the committed reports

| Quantity | Original rule v1 | Replay | Merged original | Merged replay |
|---|---:|---:|---:|---:|
| Attempt statuses | 153 completed, 68 failed, 2 timeouts | identical | 215 / 68 / 2 | identical |
| Completed runs | 153 | 153 | 197 | 197 |
| Participations (incomplete) | 18 (0) | 18 (0) | 23 (0) | 23 (0) |
| Participation family means (rule, ML) | | all 36 equal (max difference 0) | | all 46 equal (max difference 0) |
| Primary clusters, mean, permutation p | 11, 0.077872, 0.166 | identical | 15, 0.044128, 0.364 | identical |
| Pooled secondary (clusters, mean, p) | 17, 0.285998, 0.0047 | identical | 22, 0.237474, 0.00705 | identical |
| Cluster differences, failed-run count | | identical | | identical |

The two original timeouts (kNN and LOF on `clinicaltrials_gov` P-NEST) recurred; the 44 `injection_effective` failures of the original campaign recurred and were superseded by the rerun as before.
The 18 consistency runs of the replayed rerun are byte-identical (`scores.csv`, `ground_truth.json`) and metric-identical to the corresponding replayed original runs.

## Limits of this claim

- The comparison is against the committed analysis reports, not against the lost original per-run files; byte-level identity with those files cannot be checked. The classification is
  therefore "exact reproduction of every committed analysis quantity", not "byte-identical raw files".
- Runtimes and peak memory differ by construction and are not claimed to match; the original operational numbers come from the committed analysis, the replay's own timings from the replayed `result.json`.
- The snapshot repository HEAD differs from the original commit; the source tree is the exact `git archive` export of the registering commit.
- The original campaign ran at about 14:37 to 15:40 on 2026-12-04; the E3 campaign ran concurrently with part of the rule-v1 replay (about one core each); no timeout differed from the original.
