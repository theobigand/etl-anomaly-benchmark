# Representative reproduction from a clean checkout (2026-12-24)

The owner approved this reproduction with the finalisation milestone of 2026-12-24. It checks that
one registered result can be produced again. It is a local reproduction on the machine that made the
original; it is not an independent attestation.

## Record written before execution

| Item | Value |
|---|---|
| Original study | focused duplicate detection, primary seed (`docs/roadmap/DUPLICATE_DETECTION_PROTOCOL_2026-12-23.md`, study `exploratory-e14-duplicates-20261229`) |
| Commit | `b517942b2d5543436aabfd07e5c894fd6a008a36` (registering commit), fresh `git clone`, `uv sync --frozen --all-groups` |
| Scientific fingerprint | `00bc79c11881ea6d3ed811e632e39b1adeda2aed2be6d9ba1a464b1a9bf15d61` |
| Datasets | six OpenML tables already exposed by the mechanism study, none in the protected reserve (`tests/test_exploratory_specs_clear_of_reserve.py`); registered views read in place and digest-checked by the executor |
| Configuration | `verification/evidence/duplicates-2026-12-23/study_spec_primary.json`: six arms on six tables, 36 runs, 5,000-row fit cap, owner seed 20261229 |
| Authorization | the executor writes one record per run, bound to the configuration digest; exploratory purpose only |
| Comparison | same 36 configuration digests as the stored runs; `ground_truth.json` and `scores.csv` compared byte for byte; every metric, `k` and unit count compared |
| Tolerance | none: the arms are deterministic rules. A difference is reported and investigated, the stored run is not edited |
| Expected runtime | a few minutes |
| Platform | macOS arm64, Python 3.11.17 |

The regeneration of manuscript facts and tables is checked separately from the same clone at the
milestone commit.
