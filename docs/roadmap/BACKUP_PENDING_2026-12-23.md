# Backup: artifacts waiting for synchronization (2026-12-23)

> Historical record. Dedicated backups were discontinued on 2026-12-26
> (`APPROVED_DECISIONS_2026-12-26_BACKUPS.md`); nothing below is an open obligation.

The verified backup of 2026-12-22 on the USB drive keeps that status and date. The drive is not connected, so the artifacts created since then exist on the internal disk only. A single unencrypted consumer USB drive is not a complete long-term backup strategy.

Waiting, under `Master Thesis Bootcamp/scientific-artifacts/`: `natural_temporal_2026-12-23`, `duplicates_2026-12-23_primary`, `duplicates_2026-12-23_replicate`, `evidence_ledger_2026-12-23`, `isolated_latency_2026-12-23`, with their manifests, run scripts, logs and registering-commit files; and the source files `data/temporal/metropt3` and `data/temporal/predist` (public, pinned by digest).

With the drive connected, from the repository root:

```bash
python tools/backup_evidence.py --root ".." --dest "<backup drive>" --only \
  scientific-artifacts/natural_temporal_2026-12-23 \
  scientific-artifacts/duplicates_2026-12-23_primary scientific-artifacts/duplicates_2026-12-23_replicate \
  scientific-artifacts/evidence_ledger_2026-12-23 scientific-artifacts/isolated_latency_2026-12-23 \
  etl-anomaly-benchmark/data/temporal/metropt3 etl-anomaly-benchmark/data/temporal/predist
```

The command only adds and verifies files; it overwrites and deletes no earlier evidence.

## Check of 2026-12-23 (seventh milestone)

The drive was not connected. The artifact store manifest verifies (17,438 files). The milestone added
no raw run (its two analyses reread stored scores), so the pending list is unchanged. Free disk: 97 GB.
The earlier fall to 43 GB was mostly unused container volumes of the parallel engine work, since
removed by that work; nothing of this project was deleted.

## Synchronized (2026-12-23, eighth milestone)

The drive was connected and `tools/backup_evidence.py` archived the seven pending directories listed
above to `etl-thesis-backup-2026-12-22/`, reading every part back: 2,737 files, 0 mismatched,
`VERIFIED`. Earlier archives were neither overwritten nor deleted. Nothing is waiting from that list.
These directories carry no `MANIFEST*.sha256` of their own, so verification compared every archived
byte with the source rather than with a manifest.

## Synchronized 2026-12-24

`temporal_quality_2026-12-23`, `hybrid_batch_2026-12-23` and `isolated_latency_2026-12-23b` with their
manifests, logs and registering commits were copied to the same USB drive and verified against the
source. Nothing is pending from this milestone.

## Coverage completed (2026-12-24, synthesis milestone)

- `data/` (5,472 files, 23.9 GB, including the registered sources) was archived to the same USB drive
  in 5 parts and read back: 0 mismatched, `VERIFIED`. Files were compared byte for byte; no label,
  score or outcome was opened. `data/` has no manifest of its own.
- The artifact store had 42,491 files in no manifest. 42,474 are source exports under `replay-src-*`,
  reproducible from git, and are left so. Six are manifests or their records. The other 11 (logs,
  results and registering commits of two relational and event-window checks, one replay attempt log)
  are now listed in `MANIFEST-unlisted-2026-12-24.sha256`; no existing manifest was changed.
- Six files of the 2026-12-11 archive are outside its manifest (pointers, provenance and restore
  notes); they are inside the verified archive.

This is one unencrypted consumer drive: not disaster recovery.
