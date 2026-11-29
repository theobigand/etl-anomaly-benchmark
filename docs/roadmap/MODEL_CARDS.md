# AIOps tracking, replay and model cards (#184)

`research/aiops_replay.py` replays an archived synthetic catalog (`INCIDENT_CATALOG.md`) through the grouping and the
diagnosis with no live service: `aiops_replay.replay(catalog, out, client, table)` writes
`replay.json` (telemetry digest, configuration, a timeline of incident records as failures arrive, the records and the
diagnoses; never the manifest) and, separately, `evaluation.json` (the comparison with the manifest, produced after the
replay). The run is tracked with `mlflow_link.track` as a `synthetic` run; artifacts are referenced by digest. When MLflow
cannot be reached the replay completes and the link row is stored as `UNTRACKED`. Replaying the same archive gives identical
files. A catalog whose manifest does not match its telemetry is refused before anything is read.

Nothing here claims production effectiveness. The cards below say what each component is and is not.

## Cards

| Component | What it does | Trained on | Evaluated on | Does not do |
|---|---|---|---|---|
| `FailureCount` | scores a run by its failed attempts so far | nothing (a rule) | synthetic scenarios, incident level | detect a slow run that never fails |
| `RobustZ` | scores a run by its elapsed time against the training median and MAD | training runs of the same collection | synthetic scenarios, incident level | adapt to a drift; handle a feature that is undefined (scores 0) |
| `Logistic` | classical **supervised** model on numeric features | rows labelled by incident membership | synthetic scenarios | claim to be unsupervised; generalise beyond the fault kinds it was trained on |
| incident grouping | retry, dependency and same-class same-stage proximity rules | nothing (rules) | the same synthetic catalog | merge failures by closeness alone; measure the cost of a wrong merge |
| root-cause candidates | ranked rule scores with evidence and abstention | nothing (rules written from the generator's fault semantics) | the same synthetic catalog | confirm a cause; diagnose a fault it does not model; give evidence of skill (the rules and the generator share an author) |

All were evaluated on a seeded collection of 14 injected incidents (every fault kind twice), one fault at a time, on one
machine. The numbers are in `KPI_CATALOG.md` and are exploratory under `AIOPS_PROTOCOL.md`; they say nothing about real
operations and no scientific run has been authorized.

## Corpus v2 operational NLP and multimodal fusion cards (#172, #180)

| Component | What it does | Trained on | Evaluated on | Does not do |
|---|---|---|---|---|
| `tfidf_word_logreg` / `tfidf_char_logreg` / `tfidf_word_linsvc` | local classical TF-IDF fault-family classifiers (`operational_nlp.py`, no LLMs) | Corpus v2 chronological `train` split (`n=553`) | Corpus v2 `test` split (`n=202`, seen and unseen templates) | separate silent data-quality faults from nominal INFO logs; hold accuracy under unseen log phrasing templates (`0.1989` macro-F1 on unseen templates) |
| `tfidf_cosine_retriever` | query-excluded nearest-neighbor historical incident retrieval | Corpus v2 `train` library (`n=361` incidents) | Corpus v2 `test` incident queries (`n=114`) | guarantee exact fault-kind match (`P@1=0.4737`, `MRR=0.5418`; domain `MRR=0.7719`) |
| `agglomerative` / `minibatch_kmeans` | unsupervised incident text clustering | Corpus v2 TF-IDF vectors | exploratory structure only (`ARI=0.3306` / `0.3212`) | produce verified incident labels (`clusters_are_not_verified_labels: true`) |
| `multimodal_fusion` (`data_only`, `logs_only`, `metrics_traces`, `all_telemetry`, `hybrid`) | compares five isolated modality configurations with `calibrated_score_mean`, `rule_or`, and `logistic_stacking` (`multimodal_fusion.py`) | Corpus v2 `train` split; threshold calibrated on `val` at 5% FPR | Corpus v2 `test` split (`n=202`), including missing-modality slice (`n=30`) | prevent unseen-template false-alert drift when `logs_text` is active (`56.25/100` false alerts in test vs. `6.25/100` in val); claim production AIOps readiness |
