# Scientific archive protection, 2026-12-11

Taken before the architecture rebuild, from `main` at `9daa58e3`. Location (outside the repository, read-only):
`Master Thesis Bootcamp/scientific-archive-2026-12-11/`.

| Content | Files | Notes |
|---|---:|---|
| `payload/experiments-results/` | git-ignored results plus two untracked directories | Development-pool outputs and replays that no manifest covered |
| `payload/thesis-remediation-ignored/`, `payload/verification-ignored/` | git-ignored logs and records | Referenced by audit records |
| `payload/private-explorer-src/` | Explorer source without dependencies | Local deliverable, not tracked |
| `MANIFEST.sha256` | 2,190 payload files | SHA-256 of every payload file |
| `pointers/store-manifest-hashes.sha256` | 2 | Hashes of the manifests of the two durable stores (17,296 and 34,202 files) |
| `pointers/data-inventory.sha256` | 2,986 | Hashes of `data/` (9.7 GB) with no bulk copy; datasets are pinned by registry digests |

Recovery check, run 2026-12-11: `restore-check.sh` verified the manifest in place, verified the store pointers, restored every payload file into
bounded scratch, compared its hashes with the manifest and removed the scratch. The procedure is in `RESTORE.md` next to the archive.

Limitation: same-disk copy. It guards against accidental deletion and restructuring errors, not against disk or machine loss. No external volume
was mounted. An independent copy needs a physically separate device and the owner's authorization; it is recorded as an owner action.

The migration is additive (`docs/architecture/MIGRATION_PLAN.md` once merged): scientific outputs keep their paths, so nothing in the archive or the durable stores needs re-mapping.
