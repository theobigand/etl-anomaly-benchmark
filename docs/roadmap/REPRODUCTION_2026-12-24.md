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

## Outcome

**Reproduced exactly.** 36 of 36 runs completed. The 36 configuration digests are those of the
stored runs; 72 files (`ground_truth.json`, `scores.csv`) are byte identical and ten compared
fields per run are equal. Wall time 3 min 47 s.

Commands, from the clean checkout (`$VIEWS` is the local `data/experimental` directory):

```bash
git checkout b517942b2d5543436aabfd07e5c894fd6a008a36
uv sync --frozen --all-groups
uv run python research/campaign_runner.py \
  --spec verification/evidence/duplicates-2026-12-23/study_spec_primary.json \
  --evidence verification/evidence/confirmatory_registry_2026-12-19 \
  --views "$VIEWS" --output "$OUT"
```

**Gap found.** The study protocol does not name the registry to pass as `--evidence`. Two
attempts with other directories failed closed (36 refusals each: missing file, then unregistered
group) before the right one, the registry that holds these six tables. The command above now
records it. The registry's name says "confirmatory"; the six tables are exposed exploratory
tables and are not part of the reserve.

The new outputs are kept in the durable store (`reproduction_duplicates_2026-12-24/`, with its own
manifest); the original runs were not touched.

## Regeneration of manuscript facts and tables

From the same clone at the milestone commit `1cb4c053`, `paper/gen/facts.py`, `tables.py` and
`figs.py` produce 28 fact and table files identical to those of the working copy, and seven
figures with identical pixels (the PDF bytes differ).

## Limits

Same machine, same operating system and the same local copy of the datasets. Acquiring the data
again from the publishers, another architecture and an independent person remain untested.
