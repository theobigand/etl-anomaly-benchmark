# Duplication audit: the original rule and a grid of defensible rules (2026-12-20)

The matching rule of the content-based duplication audit was corrected twice after its first run (`verification/evidence/duplication_audit_2026-12-19/README.md`), a post-hoc choice. This note reports what the
choice is worth. Tool: `tools/duplication_sensitivity.py` (grid fixed in the tool before the run); record `verification/evidence/duplication_sensitivity_2026-12-20/sensitivity.json`. Scope: the 625 candidate tables
(OpenML and the three Zenodo draws, every table, not only the 260-record list) against 246 reference tables of studies that carry outcomes (earlier UCI views, development pool, second UCI wave, ADBench) and each
other. Sketches (hashed distinct values per column) are computed once and every rule is evaluated on them. No label or score is read.

Rule axes (36 combinations): dense integer ranges counted as content or skipped; raw column pairs counted or distinct columns; at least 2, 3 or 5 matching columns; Jaccard threshold 0.6, 0.8 or 0.9.
The original rule is (dense counted, raw pairs, 3 columns, 0.8); the rule kept since 2026-12-19 is (dense skipped, distinct columns, 3 columns, 0.8).

## Result

| Rule | Related pairs | Candidate tables flagged (of 625) | Cautious clusters left in the 260-record list | Best-case clusters |
|---|---:|---:|---:|---:|
| original | 977 | 165 | 189 | 219 |
| distinct columns only | 125 | 45 | 222 | 254 |
| dense skipped only | 108 | 40 | 219 | 252 |
| kept (both corrections) | 27 | 14 | 224 | 258 |

Over all 36 rules, the cautious cluster count of the list ranges from 109 to 225 (median 216) and the best-case count from 121 to 259 (median 248). The single-contrast requirement is 107 clusters (82
effective at design effect 1.3), which every one of the 36 rules still meets on the cautious reading (minimum 109); the family requirement of 142 was withdrawn (`CONFIRMATORY_FAMILY_SIZING_2026-12-20.md`). Seven candidate tables are flagged under
every rule: `openml_41968`, `openml_45969` (derived copies of tables of the development pool), `openml_46467` with `openml_46511`, and `zenodo_3522106` with `zenodo_7247003` (shared content), and
`zenodo_4777367` (which shares seven columns with `openml_279`).

## Check against the recorded first audit

Restricted to the 424 candidates of the first audit (`replication_original_424.json`), the same sketches give: original rule 716 related pairs and 123 candidates flagged (the figure recorded on
2026-12-19 was 123 of 424), kept rule 25 pairs and 11 candidates (recorded: 25 and 11). The reference set has 246 readable tables today against 250 then, and the figures coincide, so the original-rule
result is reproduced, not only reconstructed.

## Reading

- The first corrections mattered mostly for how many candidates are flagged (165 against 14), much less for the cluster count (189 against 224 cautious): most original flags are sequence columns and repeated
  columns within a table, which merge or remove few clusters.
- A copy of an exposed table or a pair of candidates that share content is flagged by every rule; the findings that decide eligibility do not depend on the post-hoc choice.
- The count of eligible clusters is rule-sensitive between about 190 and 225 on the rules a reviewer might defend (the original and the kept ones) and between 109 and 225 on the extreme ones. The freeze record
  should carry the count under the original rule (189 cautious, 219 best case) as the conservative figure beside the kept one.
- Limits: a column-value match does not prove a shared origin (common standard measures), and a lack of match does not prove independence (other upstream sources, different samples of the same process).
  Impact on clusters merges candidate clusters linked by a match and removes candidates that match an exposed table, which is a rule of this analysis, not a registered one.

## Paper, slides, Explorer

No change: none reports the duplication audit; justified no-change.
