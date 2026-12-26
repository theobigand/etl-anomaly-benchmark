# Sealed backup: assessment and procedure (2026-12-24)

> Historical record. Dedicated backups were discontinued on 2026-12-26
> (`APPROVED_DECISIONS_2026-12-26_BACKUPS.md`); nothing below is an open obligation.

## What is at risk

Two different things are protected.

- **Outcome exposure** would mean that a detector, a label or a score of the protected reserve had
  been read. No such reading is recorded: backups copy and hash bytes, and every study
  specification is checked against the reserve by
  `tests/test_exploratory_specs_clear_of_reserve.py`. The scientific status of the reserve is
  unchanged.
- **Physical access** is a separate risk. `data/`, including the files of reserved groups, is on
  one FAT32 USB drive **without encryption**: whoever holds the drive can read it. The internal disk
  is encrypted (FileVault on). The same-disk copy of the artifact store does not protect against
  disk failure.

## Encrypted replacement: ready, not yet run

`tools/sealed_backup.sh` writes an AES-256 encrypted copy (`gpg --symmetric`) in FAT32-sized parts
and verifies it by decrypting it and comparing the stream digest, without unpacking it. It is
tested on synthetic files. It needs a passphrase that only the owner holds, so it has not been run
on the real data. gpg asks for the passphrase twice to write and once more to read back. From a terminal, with the drive connected (about 10 GB, 51 GB free):

```bash
cd "<thesis directory>/etl-anomaly-benchmark"
export GPG_TTY=$(tty)   # lets gpg ask for the passphrase in this terminal
tools/sealed_backup.sh .. etl-anomaly-benchmark/data "<backup drive>"
```

Keep the passphrase in a password manager or on paper, not on the drive or in this repository.
Without it the encrypted copy cannot be read.

## Rules that stay

- Nothing is removed until the encrypted copy says `VERIFIED` and the owner approves removing the
  unencrypted `data/` parts.
- Deleting a file from flash storage does not guarantee that it is erased. Until the drive is
  retired or physically destroyed, treat it as holding readable data.
- One drive is one failure away from no independent copy. A second physical device, kept elsewhere,
  is the remaining owner action.
