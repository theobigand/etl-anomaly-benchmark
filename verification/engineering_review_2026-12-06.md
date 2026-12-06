# Model-assisted engineering review (2026-12-06)

Evidence class: one read-only review by a model reviewer of the 2026-12-06 changes (operational censoring, fail-closed exposure
classification, Holm families, supporting notes). It is model-assisted methodological review, not independent human review. The reviewer had
no shell and read the working tree against the committed evidence files.

| # | Finding | Severity | Outcome |
|---|---|---|---|
| 1 | The pooled Holm family contains the five P-TS arms; the registration defines the pooled analysis as P-TAB only | Medium | Confirmed. Disclosed as a deviation in `studies/exploratory_e3_results_2026-12-05.md`, with the registered P-TAB-only five-arm adjusted p values; the P-TS pooled result is labelled an unregistered exploratory inference |
| 2 | The Spearman correlation with timeouts set to the limit is not a lower bound (counterexample sizes 1,2,3 with true seconds 10, 2000, 1000) | Medium | Confirmed. Code, report population label and README now call it a censored correlation; medians, means and quantiles remain lower bounds. Reports regenerated (labels only, values unchanged) |
| 3 | README said some timeouts could not be sized and that every cost summary includes timeouts | Low | Partly confirmed: all 8 timeouts are sized, and the `seconds` summaries cover completed runs only; the README sentence on correlations was corrected, the remaining wording is covered by the lower-bound labels in the report |
| 4 | D-15 review said "two thirds of the corpus"; 394 clusters is about 1.7 times the 231-cluster corpus | Low | Fixed |
| 5 | D-15 review called 1.755 a variance ratio; it is an SD ratio | Low | Fixed |
| 6 | Corpus audit breakdown 20 + 50 + 14 does not sum to 82 | Low | Fixed: the bands include the two groups of the next row (84) |
| 7 | A reserved cluster whose sibling is in the table but not in the ledger is not flagged unknown | Low, latent | Not changed: the group coverage matrix already fails on a table and ledger mismatch, and all 23 holdout groups are `unexposed` in the audit |
| 8 | A detector whose runs in a protocol all time out is left off that protocol's front without a record; unsized timeouts are not counted in the correlation | Low, latent | Not changed: no current data is affected; recorded here as a known limitation |

Not reviewed: the private paper, deck and Explorer (checked separately by rendering and automated probes).
