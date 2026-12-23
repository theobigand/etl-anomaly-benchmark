# Continuous integration

`.github/workflows/ci.yml` runs on every pull request and on every push to `main`. The required checks are `test` and
`faults`.

## Order of the jobs

| Job | Runs | Starts |
|---|---|---|
| `checks` | `make verify-gate` (lint, governance tests), `make verify-types`, `make verify-preprocessing` | immediately |
| `fast-shard-0` to `fast-shard-3` | `make verify-shard SHARD=n SHARDS=4` | after `checks` |
| `test` | `make verify-fast-merge`, `make verify-tools` | after all shards |
| `platform` | `make verify-platform` | after `checks` |
| `faults`, `slides`, `website` | fault injection, deck, thesis explorer | immediately |

`faults` has no prerequisite on purpose: GitHub counts a skipped required check as passing. For the same reason `test`
always runs, and its first step fails unless `checks` and every shard succeeded.

## What a green `test` means

The shards partition the test files below the pytest `testpaths`; each one collects normally and ignores the other
files. `test` then requires, for each shard, a manifest naming this commit, the planned files and exit status 0, plus
its JUnit report and coverage data. It joins the reports, combines line and branch coverage and writes the same FAST
evidence as `make verify-fast`. A missing, failed or foreign shard stops it before any coverage or evidence exists.

Shard artifacts are partial by nature. Only the `verification-fast` artifact of a green `test` job is complete FAST
evidence. Test results are never cached between commits; only downloaded packages are.

## Failures, reruns and cancellation

- Each suite stops at its first failure in CI (`PYTEST_FLAGS=-x`). Local targets run everything unless you pass it.
- Other shards are not cancelled, so their results are kept. Use **Re-run failed jobs** (or
  `gh run rerun <run-id> --failed`): successful shards are not repeated, and they belong to the same commit.
- A newer push to a pull request cancels the run it replaces. Runs on `main` are never cancelled or queued.

## During development

1. `make verify-gate` before pushing: seconds, and it catches most governance slips.
2. `make verify-affected` to run the tests the change can affect.
3. After a failure, run the failing test named in the log (`pytest path::test -x`), or `make test-failed`.
4. `make verify-fast` for the full unsharded run when needed.

`verification/fast_shard_weights.json` holds approximate seconds per slow test file. It only balances the shards; a
missing or stale entry cannot drop a test. Refresh it from the `pytest.xml` of a green run when one shard becomes much
slower than the others.

The label-triggered release verification (`verify-release.yml`) is separate and unchanged.

## Local interpreter

Run tests with the locked interpreter (`.python-version`, 3.11; `make env`). Under Python 3.13 the mutation verifier's
tests fail with "settled native verdicts do not match current source", because the syntax-tree dump differs.
