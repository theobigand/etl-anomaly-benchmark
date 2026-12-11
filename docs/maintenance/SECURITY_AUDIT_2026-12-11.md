# Security audit, first pass (2026-12-11), issue A-07

Evidence class: automated scans and a configuration read, model-assisted. Nothing was upgraded, rewritten or removed.

## Secrets

`gitleaks 8.30.1` over the full history (1,125 commits, about 159 MB, `gitleaks git --redact`): 7 findings, all assessed as false positives.

| Rule | Location | Assessment |
|---|---|---|
| generic-api-key (2) | `verification/evidence/coverage/corpus_disposition_2026-12-06.json` | dataset names used as JSON keys |
| generic-api-key | `verification/evidence/dataset_registry_v2/relational_keys.json` | a `key` field of a registered relation |
| generic-api-key | `verification/evidence/natural_temporal/manifest.json` | a file name used as a key |
| generic-api-key (2) | `tests/test_mutation_campaign.py` (two commits) | the mutant identifier `pkg.a.x_compute__mutmut_2` |
| aws-access-token | `research/tests/test_obs_redaction.py` | a fabricated token in the test that checks redaction |

Not scanned: ignored and untracked files, the durable stores, `private/`.

## Dependencies

`pip-audit 2.10.1` (`--no-deps --disable-pip`, advisories from the public vulnerability index) over the five Linux lock files in `verification/environment/`:

| Lock | Packages | Advisories |
|---|---:|---|
| `linux-x86_64-py311.lock.txt` (scientific) | 71 | 0 |
| `.elt.lock.txt` | 1 | 0 |
| `.dbt.lock.txt` | 60 | 0 |
| `.postgres.lock.txt` | 3 | 0 |
| `.extras.lock.txt` (tooling) | 13 | 30 on `filelock 4.2.11` |

The 30 advisories on one tooling package carry an unusual run of identifiers; they are not triaged and not claimed as real. Triage belongs to A-07: read the advisory
text, decide whether the package is reachable in a scientific run (the lock is tooling), and plan a pin change as its own change. The scientific lock is clean at this date.
The macOS conda lock (`conda-darwin-arm64.explicit.txt`) was not audited (pip-audit reads Python requirement files).

## Service isolation (parsed `platform/compose.yaml`, anchors resolved)

13 services. All 13 set `no-new-privileges:true` (through a shared anchor) and a memory limit; every published port is bound to `127.0.0.1`; none is
`privileged`, uses `network_mode: host`, adds capabilities or mounts the Docker socket. Container-internal binds to `0.0.0.0` (MLflow, Alloy, Streamlit) are reachable only through the loopback publication.
Correction of the first version of this record: it reported 21 service entries from a text search; the parsed file has 13.

## Not checked

Image vulnerability scanning, runtime permissions inside containers, secret handling in the Airflow and MLflow configuration, the Explorer's dependency tree (`site/` and `private/explorer`), and the
`.github` workflow permissions. They remain acceptance criteria of A-07.
