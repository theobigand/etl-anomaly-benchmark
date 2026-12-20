# Third Zenodo draw (2026-12-20): rules fixed before any file was fetched

Same rules and same seeded shuffle (seed 20261219) as the first two draws (`docs/roadmap/ACQUISITION_ZENODO_2026-12-19.md`, `ACQUISITION_ZENODO_DRAW2_2026-12-19.md`), read further: 900 records instead of 520.
`selection.json` was composed from the first draw's discovery log (5,896 admitted records, 3,517 clusters) by `python -m tools.zenodo_acquire select --seed 20261219 --count 900`; its first 520 entries are
identical to the second selection (checked), so 380 records are new. Reason for the draw: with the family of three at an effect of 0.10 the cautious reading leaves a margin of only 4 clusters over the 142
required (146 against 142), so a margin is acquired; the rule is outcome-blind (no table, label or score was read to decide the draw size). No amendment of the admission rules, the clusters or the fetch
rules. The fetch step reads structure only (rows, columns). Results are added to this directory as they are produced.
