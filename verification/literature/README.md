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
- Round 1 itself read no full text; a follow-up (below) opened three. All 77 included works are `abstract only`: they point to topics and methods and may not be cited as evidence of a result. The extraction fields of the protocol are therefore not filled.
- No novelty or gap claim is supported by this round. Absence from 780 screened titles is not absence from the literature.
- Existing references of the manuscript were not re-verified here (`verification/references.md` stays authoritative; some of its full texts are unread).

## Next steps (remaining F-01 work)
1. Read the full text of the included works that bear on a claim of the manuscript (Deequ, ADBench, Goldstein and Uchida, Benavoli and Corani Bayesian comparison, MetaOD, the AIOps benchmark and survey set) and fill `extraction.csv`.
2. Search the other registered indexes and chase citations from the included works.
3. Per-axis notes under `docs/research/` and the positioning table, after reading.

## Follow-up 2026-12-11: partial full-text reading
Full texts of three claim-bearing works were opened (ADBench W4283314094, Wu and Keogh W3091751937, Benavoli et al. W2443241466) and their abstract, introduction and stated findings read; method sections and appendices were not read. `extraction.csv` records the depth per work. 74 of the 77 inclusions remain abstract-only, only the OpenAlex index has been searched, and no citation chasing has been done. Issue #302 stays open.

## Follow-up 2026-12-11 (second): nine more works opened
The full texts of A Catalog of Data Errors, the property-graph error taxonomy, BART, REIN, Automatic Data Repair, Towards Observability for Production ML Pipelines, the ML-pipeline change taxonomy, Deequ and the synthetic-outlier benchmark were downloaded and read in part (abstract, introduction and, for the Catalog, the definitions); `extraction.csv` states the depth per work. 65 of the 77 inclusions remain abstract-only. Only the Catalog supports a mapping (F-02, #310). Still not done: other indexes, citation chasing, per-axis notes.

## Round 2 (2026-12-11): arXiv; DBLP unavailable
`tools/literature_search_round2.py` ran 22 fixed queries against arXiv (all-fields, relevance order, top 15, from 2015) and the same 22 against DBLP. arXiv returned 297 results (`candidates_round2.csv`; 21 already in round 1); 276 rows were not in round 1 and, after de-duplication by title, 168 distinct works were screened by title (`screening_round2.csv`): 15 included at abstract level, the rest excluded as off-topic (the arXiv all-fields search matches unrelated fields, so precision is low and these results add little). DBLP answered every request with a bot-check page instead of JSON, so no DBLP result exists; the failures are logged in `search_log.csv` and the check was not circumvented. ACM, IEEE and venue pages remain unsearched; no citation chasing has been done. None of the 15 new inclusions was read beyond title and abstract.

## Round 3: backward and forward citation chasing (2026-12-11)

`tools/literature_citation_chasing.py` takes the 77 included works as seeds and lists the works they cite (backward) or that cite them (forward) from OpenAlex, keeping those linked from at least three seeds (threshold fixed in the script before any result was read). Output: `candidates_round3.csv` (244 works: 193 backward, 51 forward) and `screening_round3.csv`.

- Backward chasing is complete for all 77 seeds. Forward chasing is incomplete: a number of requests were refused by the index (HTTP 401) and were not retried or worked around, so forward counts are lower bounds.
- Screening is by title and venue only. Of the works linked from at least four seeds and not seen in round 1, 80 are `include_candidate` and 12 `exclude` (generic machine-learning or language-model texts). Works linked from exactly three seeds (131) are listed but not screened.
- `include_candidate` means on the project topic and heavily connected to the included works. None was read. They point to the foundations the 77 works build on (outlier-detection evaluation, local-density and isolation methods, data-error detection and cleaning systems, production ML data validation, drift, statistical comparison, time-series and log anomaly detection, benchmarking critiques). The stop rule is not met: this round added candidates, not yet screened full texts.
- A forward link from 2025 ("We Need to Rethink Benchmarking in Anomaly Detection") and the 2022 ADBench benchmark are directly relevant to the benchmark-methodology axis and are the first to read.

## Round 4: partial full-text reading (2026-12-12)

Eight works were read through their arXiv HTML versions by a delegated model-assisted reader (fetch tool). The fetch returned only about the first 40,000 characters verbatim; the rest of each paper reached the reader as a model-written summary. `extraction.csv` therefore records them as `partial full text` with the verbatim sections, and only findings from the verbatim sections are citable. Numbers the reader marked summary-only (for example the MetaOD result tables and the Emmott et al. regression results) must be re-read in the paper before use. No human read these papers in this round, and the PDFs could not be parsed by the fetch tool.

Works: We Need to Rethink Benchmarking in Anomaly Detection (2025), Benchmarking Anomaly Detection Algorithms: Deep Learning and Beyond (2024), A Revealing Large-Scale Evaluation of Unsupervised Anomaly Detection Algorithms (2022), Automating Outlier Detection via Meta-Learning (MetaOD, 2020), A Bayesian Bradley-Terry model (2022), When Data Quality Issues Collide (2025), Constructing Large-Scale Real-World Benchmark Datasets for AIOps (2022), A Meta-Analysis of the Anomaly Detection Problem (2015).

Open work for #302 (unchanged in kind): 59 inclusions remain abstract-only; 80 round-3 candidates are unread; forward chasing is incomplete; ACM and IEEE were not searched (no authorized access path recorded); the per-axis synthesis is partial (see `synthesis_axes.md`).

## Round 5: four further partial readings (2026-12-18)

Four works on axes that had no reading beyond abstracts were read through a delegated model-assisted reader (fetch tool; web pages only, PDFs were unreadable): PrismaDV (A2), AIOps Solutions for Incident Management (A10), Machine Learning Operations: A Survey on MLOps Tool Support (A9) and AgentOps (A11). `extraction.csv` records for each which sections arrived verbatim and which only as a model summary; only the MLOps survey was delivered in full. A fifth work (Revisiting streaming anomaly detection, A8) could not be read: the publisher page redirects to a login. 55 inclusions remain abstract-only; the 80 round-3 candidates, the forward chasing and the ACM and IEEE access path are unchanged from Round 4.

## Round 6: two A3 works through the same reader (2026-12-18)

PyOD (W2907773779) and Tabular Data: Is Deep Learning all you need? (W4391673504) were read through the delegated model-assisted reader from their arXiv HTML pages; the reader reports the body text of both as verbatim, with the figures of the second not seen. Neither reading was repeated by the project, so both stay qualified as model-assisted full-text readings, not as independent reviews. Neither is evidence about detector quality: PyOD is a software paper with one synthetic demonstration, and the second is a supervised OpenML-CC18 benchmark whose only transferable content is protocol practice (nested tuning, refit after tuning, a fixed trial budget, coverage disclosure). 53 inclusions remain abstract-only; the 80 round-3 candidates, the forward chasing and the ACM and IEEE access path are unchanged.

## Round 7: two more A3 works through the same reader (2026-12-18)

Anomaly Detection of Tabular Data Using LLMs (W4400023714; arXiv 2406.16308) was read through the delegated model-assisted reader in full, as reported by the reader. AD-LLM (arXiv 2412.11142) was read verbatim only up to about character 79,900 of 125,367; its appendices B to D arrived as a tool summary that was not used, so it is recorded as a partial full text. Neither reading was repeated by the project. Both studies compare LLMs with classical detectors under unequal information or an unstated baseline setup, and neither tests pretraining contamination; they are pointers to a method family, not evidence for or against any detector on pipeline data. 51 inclusions remain abstract-only; the 80 round-3 candidates, the forward chasing and the ACM and IEEE access path are unchanged.

## Round 8: one round-3 candidate read in part (2026-12-18)

A Unifying Review of Deep and Shallow Anomaly Detection (W3089028909), the candidate linked from eight included works, was read through the delegated model-assisted reader from its arXiv HTML page: about 40 percent verbatim (sections I to IV and V-C to VII-C), the remainder only as summaries that were not used. It is recorded as a partial full text, not as a review of the whole paper, and not repeated by the project. Its evaluation guidance (report AUC together with AUPRC under imbalance; k-classes-out benchmarks are weak simulacra of real anomalies; contamination of training data is a stated modelling issue) supports choices the protocols already make. 79 round-3 candidates remain unread, with the forward chasing and the ACM and IEEE access path unchanged.

## Round 9: four round-3 candidates read in part (2026-12-19)

Four `include_candidate` works from `screening_round3.csv` were read through the delegated model-assisted reader (fetch tool). They were chosen by number of links from the seeds, favouring axes with the weakest coverage (A3, A4 and A7); the A8 candidates were not attempted in this round. Each work is recorded in `extraction.csv` as `partial full text` with its verbatim passages listed; only the quoted passages and the section structure may be cited, and every other statement is a model summary that the project did not check. No human read these works, and nothing in this round is an independent review.

- Few Anomaly Labels Are Better Spent on Training Than on Detector Selection (arXiv 2612.01629, 2026 preprint; A7): abstract sentences, the section structure and one heading quoted verbatim. About the first 100,000 of 133,456 characters were covered, and the rest of the text was not read. Its 328-task benchmark and scores are summary-only.
- The Precision-Recall Plot Is More Informative than the ROC Plot (PLoS ONE 2015; A3): four quoted sentences and the section structure. The simulations and literature analysis are summary-only.
- TSB-UAD (VLDB 2022; A4): the full abstract verbatim and the contributions of the introduction. The counts are as printed in the abstract and were not checked; the twelve-method results were not read.
- Deep Anomaly Detection with Deviation Networks (arXiv 1911.08623, KDD 2019; A7): the complete section structure, one abstract fragment and the first contribution verbatim. Method and experiment content is summary-only.

Attempted and not readable: the Springer article on the 2016 unsupervised outlier evaluation study redirects to a login page, and the ACM page for systematic construction of anomaly benchmarks returns HTTP 403. The Deep SVDD PMLR page gave only its abstract and no full text; it was not recorded as a reading. No login or access restriction was bypassed.

Counts from `extraction.csv` after this round: 84 rows, of which 51 remain `abstract only` (unchanged, since all four new rows are partial). The round-3 candidates still unread are 75 of 80. The forward chasing and the ACM and IEEE access path are unchanged. `synthesis_axes.md` gains one bullet each under A3, A4 and A7, stating only what the quoted or structural passages support.

## Round 10: nine works for the detector fairness, reliability and cost milestone (2026-12-21)

Axes served: detector applicability and training constraints, fair benchmarking under equal budgets, hyperparameter selection, convergence and reproducibility, leakage, categorical representation. Nine works were read through the delegated model-assisted reader (fetch tool, arXiv HTML pages; one page fetch per work; the reader returns about the first 40,000 characters verbatim and a model-written summary of the rest). They were chosen by hand for the design decisions of the milestone, not by the screening score; two works (the model-selection study and the collapse paper) were chosen by a search of the arXiv programming interface, recorded in `search_log.csv`.

- Verbatim coverage ranges from 25 to 78 percent (`extraction.csv` states it per work); the remainder is summary-only and none of it is cited. Every row stays `partial full text`; no work in this round was read in full, and none is cited as a source of results on anomaly detection: eight are about supervised learning or images, and the ninth (LUNAR) is a detector paper.
- Counts after this round: 93 rows in `extraction.csv`, of which 51 remain `abstract only` (the nine new rows are partial). The round-3 candidates unread are unchanged (75 of 80), forward chasing is incomplete and ACM and IEEE remain unsearched, so issue 302 stays open on all three criteria.
- What the readings support (each verbatim in the reading, and general rather than specific to detectors): the leakage taxonomy lists pre-processing on the entire dataset, duplicates across the split and dependent data in the split; a one-weight change within machine precision can give run-to-run variability comparable to all other sources together, and some GPU nondeterminism can only be switched on or off; a fair tabular comparison evaluates every model on identical folds, starts every search from the defaults and reports performance against the search budget; tunability is the gain of tuning over a stated default; data resampling and hyperparameter-search variance should be randomised and not ignored; one-hot encoding cannot encode categories first seen at test time; stand-alone unsupervised model-selection strategies were not significantly different from random selection in a 39-dataset study (abstract-level); Deep SVDD can collapse to a single point and the usual remedy of omitting bias terms may cost representation quality (images).
- What no reading in this round supports: any statement about how these detectors behave on ETL-style tabular faults, about LUNAR ceiling and floor behaviour, or about the AE1SVM training degradation observed in the synthetic convergence check. The AE1SVM paper itself was not found by the searches and is not read.
