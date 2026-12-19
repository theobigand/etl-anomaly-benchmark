# Content-based duplication audit of the confirmatory candidate pool (2026-12-19)

Question: does any acquired candidate table copy or derive from another table of the corpus, including tables already
used in outcome studies? Provenance by description cannot answer this. `tools/duplication_audit.py` compares the sets of
distinct values per column (bottom-128 hashed sketch, Jaccard at least 0.8 per column; a table pair is related at 3 or more
distinct matching columns, or when all columns of the smaller table match). No label or score is read. Columns with fewer than
30 distinct values and dense integer ranges (indices, counters) are skipped.

Amendment, recorded because the rule changed after seeing results: the first run counted column pairs and treated dense
integer ranges as content, and flagged 123 of 424 candidates, mostly sequence columns and repeated near-identical columns.
The audit was corrected twice (dense-integer skip; one count per distinct column) before the result below, which is the run kept in
`duplication.json`. The corrections concern how a match is counted, and they were chosen from the first run's list of pairs,
which makes this a post-hoc sensitivity choice, not a registered rule.

Scope: 424 candidates (openml_*, zenodo_* views) against 250 reference tables (earlier uci views, pool, wave-2 UCI, adbench) and
each other. 674 tables, none unreadable. 25 related pairs, 11 candidate tables involved.

## Strong findings (all or nearly all columns match)

- `openml_41968` matches `pool/183` on 100 of 100 columns and `uci_wave2/396` on 50 of 53: it is a derived copy of two tables of
  the development pool, which already carry outcomes. It cannot be an unexposed confirmatory cluster.
- `openml_45969` matches `pool/544` on 8 of 8 columns: the same.
- `openml_46467` with `openml_46511` (5 of 5) and `zenodo_3522106` with `zenodo_7247003` (5 of 5): two candidates each that
  share content, so they are one cluster for counting, not two.

## Weak findings (3 to 7 matching columns)

The other pairs share three to seven columns of a wider table (e.g. `openml_279` with `zenodo_4777367`, seven of 56 and 40). This
is consistent with common derived or standard measures and is not evidence of a copy. They are listed for the freeze review and
not acted on.

## Effect on the counts and what is not done

Registry changes are not made here: the candidate list is unfrozen and the freeze procedure decides. Recommended before the freeze:
treat the four tables above as exposed or merged into their cluster. Remaining effect on the cautious and best-case cluster counts is
at most four of 424 candidate tables. The audit finds exact value-set overlap only: a rescaled, shuffled-column or re-encoded
copy is not detected, nor a table that is a subset sampled below the 128-value sketch resolution. Only the first 500,000 rows of each
file were read.
