# Independent backup: record (2026-12-22)

> Historical record. Dedicated backups were discontinued on 2026-12-26
> (`APPROVED_DECISIONS_2026-12-26_BACKUPS.md`); nothing below is an open obligation.

**Status: the independent backup requirement is satisfied** as of 2026-12-22.

| Item | Value |
|---|---|
| Destination | `<backup drive>` |
| Device | USB removable drive, 63.7 GB, FAT32 |
| Independence | a physically separate USB device (`diskutil`: external, physical); the internal disk is Apple Fabric |
| Format | one `tar.zst` stream per directory, split into parts under 2 GiB; tool `tools/backup_evidence.py` |
| Verification | parts read back from the drive, every member hashed and compared with the source, every `MANIFEST*.sha256` checked against the archived bytes, part digests recorded in `RECORD-*.json` on the drive |

| Directory | Files | Symlinks | Source GB | Parts / GB | Mismatched | Manifests passing | Files in no manifest |
|---|---:|---:|---:|---:|---:|---:|---:|
| `etl-anomaly-benchmark/data` | 5,364 | 0 | 21.71 | 5 / 9.50 | 0 | 0/0 | 5,364 |
| `scientific-archive-2026-12-11` | 2,196 | 2 | 0.75 | 1 / 0.20 | 0 | 1/1 | 6 |
| `scientific-artifacts` | 155,732 | 203 | 4.09 | 1 / 1.54 | 0 | 16/16 | 42,502 |

Files in no manifest are still archived and compared one by one with the source. Nothing was excluded or failed; only `.DS_Store` files are left out of the comparison. No other content of the drive was changed.

## Why not the plain copy of the procedure

The drive is FAT32, which holds neither symlinks (205 in these directories) nor some of the file names. A first attempt through a disk image on the drive wrote at under 1 MB/s and was removed; the compressed streams wrote at about 8 MB/s. `BACKUP_PROCEDURE_2026-12-22.md` is superseded by the commands below.

## Incremental use and restore

```sh
python tools/backup_evidence.py --root "THESIS_DIR" --dest "<backup drive>" --only scientific-artifacts/NEW_STUDY
cat DIRECTORY-STAMP.tar.zst.part* | zstd -dc | tar -xf - -C RESTORE_DIR
```

## Limits

One copy on one consumer USB stick, not encrypted, kept next to the computer: it protects against failure of the internal disk, not against loss of both or decay of the stick. Symlinks keep their absolute targets. A second copy on a different medium remains advisable.
