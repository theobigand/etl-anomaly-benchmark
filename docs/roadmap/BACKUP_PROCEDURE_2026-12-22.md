# Independent backup: status and procedure (2026-12-22)

> Historical record. Dedicated backups were discontinued on 2026-12-26
> (`APPROVED_DECISIONS_2026-12-26_BACKUPS.md`); nothing below is an open obligation.

**Status: no independent backup exists.** No external drive is mounted, `tmutil destinationinfo` reports no destination, and the scratch volume `etlcs` is on the same internal disk. Approved decision of 2026-12-22: no further substantial experimental campaign starts before an independent, verified copy exists.

## What must be copied

| Directory (next to the repository) | Size | Content |
|---|---:|---|
| `scientific-artifacts/` | 4.2 GB | raw runs, logs, fifteen per-study manifests and the main manifest |
| `scientific-archive-2026-12-11/` | 0.7 GB | read-only archive with its own manifest |

Not covered by any manifest and still copied by the command: `aborted_cmp_checkpoints_attempt1`, `pilot_merged_replay_2026-12-04`, `replay-src-*`. Datasets (`data/`, 9.7 GB) are pinned by digests and can be re-acquired; copy them too if the drive allows.

## Owner action

Connect a separate drive (at least 16 GB free), then run, replacing `DRIVE`:

```sh
cd "$HOME/Developer/school/esilv/Master Thesis Bootcamp"
D="/Volumes/DRIVE/etl-thesis-backup-2026-12-22" && mkdir -p "$D" &&
rsync -a scientific-artifacts scientific-archive-2026-12-11 "$D/" &&
( cd "$D/scientific-artifacts" && for m in MANIFEST*.sha256; do shasum -a 256 -c "$m" --quiet || echo "FAILED $m"; done ) &&
( cd "$D/scientific-archive-2026-12-11" && shasum -a 256 -c MANIFEST.sha256 --quiet && echo archive verified )
```

Success is no `FAILED` line and `archive verified`. A copy on the same physical disk does not count.
