# Literature refresh, round 1 (2026-12-11)

Protocol: `docs/roadmap/LITERATURE_REFRESH_PROTOCOL_2026-12-11.md`. Evidence class: desk research, model-assisted.

| File | Content |
|---|---|
| `search_log.csv` | 33 dated queries (11 axes, three each) against OpenAlex, with total matches and returned counts |
| `candidates_raw.csv` | the 825 returned results (780 unique works), unfiltered |
| `screening.csv` | one decision per unique work; reason recorded |
| `extraction.csv` | the 77 included works, with reading depth |

## What this round is and is not

- The 33 queries were fixed in `tools/literature_search.py` before any result was read. The index is OpenAlex only; DBLP, arXiv, ACM, IEEE and venue pages named in the protocol were not searched, and no citation chasing was done. The stop rule (two rounds without a new included work) is not met.
- Screening used title, abstract and venue. Relevance ranking from the index was kept; the top 25 per query limits recall, and the keyword search returned many commercial and low-quality ETL items (journals without peer-review evidence) which were excluded as not evidence.
- No full text was read in this round. All 77 included works are `abstract only`: they point to topics and methods and may not be cited as evidence of a result. The extraction fields of the protocol are therefore not filled.
- No novelty or gap claim is supported by this round. Absence from 780 screened titles is not absence from the literature.
- Existing references of the manuscript were not re-verified here (`verification/references.md` stays authoritative; some of its full texts are unread).

## Next steps (remaining F-01 work)
1. Read the full text of the included works that bear on a claim of the manuscript (Deequ, ADBench, Goldstein and Uchida, Benavoli and Corani Bayesian comparison, MetaOD, the AIOps benchmark and survey set) and fill `extraction.csv`.
2. Search the other registered indexes and chase citations from the included works.
3. Per-axis notes under `docs/research/` and the positioning table, after reading.
