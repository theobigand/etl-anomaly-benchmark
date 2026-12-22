# Focused duplicate-detection study (exploratory, registered 2026-12-23 before any run)

**Question.** The mechanism study found duplicate rows barely detectable at the alert budget. Does a dedicated distance-to-closest-record baseline change that, and how much of any gain comes from reading the whole batch?

**Kinds of repetition.** Exact duplicate rows and near duplicates (one numeric cell moved) are studied here. Duplicate business keys need a declared key and are not covered. Replayed events and duplicate loads are event and batch units, covered elsewhere (the batch study detects loads by their duplicate share). Legitimate repeated records are flagged by any such baseline and count as false alerts.

**Methods** (`research/duplicate_rules.py`): `duplicate_batch`, transductive (reads the whole scored batch); `duplicate_history`, inductive (training rows only). Neither uses a key, a label or domain knowledge.

**Design.** The six tables, owner seeds, injected draws and row budget of the mechanism study; 36 runs per seed (`verification/evidence/duplicates-2026-12-23/`). Evidence class: injected faults.

**Reading.** Recall at the budget, ROC area and average precision, paired by table with the stored runs of the mechanism study. The batch scope is compared with the stored methods only with its extra information stated; the history scope is expected to find nothing here, since the injected copies are copies of test rows, and is reported to show that. Because both members of a pair are flagged, precision of the batch scope is bounded near one half.
