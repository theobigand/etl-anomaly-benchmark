# Assessment of `feat/risk-tiered-mutation-policy` (2026-12-11)

Evidence class: Git comparison of file contents, reproducible with the commands below. Model-assisted. The branch is untouched: it is neither merged, rewritten nor deleted.

## Method

`git cherry main feat/risk-tiered-mutation-policy` reports 357 commits as not in `main`. That test compares patch identifiers, which differ when the work reached `main` through squash or merge commits, so it says nothing about content. The comparison below uses the content of every file the branch changed since the merge base (`05526e3c`):

```bash
MB=$(git merge-base main feat/risk-tiered-mutation-policy)
git diff --name-status "$MB" feat/risk-tiered-mutation-policy            # 4,276 paths
git rev-parse feat/risk-tiered-mutation-policy:PATH main:PATH            # equal blob: same content
```

## Result

| Class | Files | Meaning |
|---|---:|---|
| Same content in `main` | 4,217 | integrated through other commits |
| Deleted on the branch | 1 | not an addition |
| Different in `main` | 38 | `main` evolved after the branch tip (2026-11-18); in each case `main` holds the later state |
| Absent from `main` | 20 | see below |

In all 38 differing files the branch side is older: `git diff main <branch>` shows mostly deletions (the branch lacks what `main` gained, for example 436 lines of `verification/mutation_risk_policy.json`, the whole manuscript reconstruction in `paper/main.tex`, the later workflow and Makefile changes). No difference is a feature `main` lacks.

The 20 absent files are:

- 18 files of an alternative defence deck (`slides/deck_*.py`, `deck.css`, `deck_motion.*`, `layout_probe.js`, `check_layout.py`, `build_deck.py`, three plate images, `art/PROVENANCE.md`, `thesis_progress.html` and `.pdf`). The owner chose the cobalt deck (`slides/slides_*.py`, in `main`) on 2026-12-04, so this design is superseded.
- `paper/compact_view.py`, a generator of a per-type best-detector view for the replaced manuscript, which the reconstruction no longer uses.
- `slides/art/assets/...` images of the superseded deck.

Mutation and risk-tier work is entirely in `main`: `verification/mutation_risk_policy.json` (version 2, thresholds L1 80, L2 90, L3 95, L4 98, 209 governed units, roots `src/etl_benchmark`, `experiments`, `research`, `verification`), `mutation_scope.json`, `mutation_equivalence.json` and the campaign, cache and shard modules are present with identical or later content.

## Disposition

- Missing functionality: none found.
- Missing scientific or verification evidence: none found (evidence files identical).
- Superseded: the alternative deck and `compact_view.py`.
- Historical record: 357 commits carry the working history of the campaign. The branch should stay as a reference until the owner authorises deletion; this assessment does not delete it.
- Selective integration: none required.

## Reassessment of the mutation policy

Current distribution of the 209 governed units: L4 95, L3 62, L2 52, L1 0. By domain (`docs/architecture/boundaries.json`): L4 concentrates where a silent error would corrupt scientific meaning (kernel 20, statistics 21, verification 18, datasets 14, faults 7, fingerprint 7, detectors 4, engine 4); the observability, AIOps, industrial and publication modules sit at L2 or L3. That is proportionate: cost and strictness follow scientific blast radius, not file count.
Observations, not changes:

1. The hosted full run took 2 h 05 min and a warm cache run 3 min 31 s (issue #57), so the 98 percent L4 target is affordable only because verdicts are cached and bound to source and tests; keep the binding rule.
2. New code in `tools/` and `contracts/` is outside the governed roots by design (DR-0001); `contracts/` holds type definitions with conformance tests, `tools/` holds repository tooling. A test pins the four roots, so a future scientific module placed in either folder would be a visible violation of DR-0001, not a silent exemption.
3. A further reduction of L4 units would need a per-unit justification and a new run; there is no evidence here that any L4 unit is mis-tiered, and the owner set the thresholds. No change proposed.
4. Open items stay with issue #84 (Linux lock with PyTorch, remaining survivor review).
