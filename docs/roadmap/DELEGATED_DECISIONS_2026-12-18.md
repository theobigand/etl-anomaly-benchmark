# Owner-delegated decisions of 2026-12-18

## Provenance

On 2026-12-18 the project owner gave a standing instruction: every owner-level decision (the numbered decisions D-01 onward,
and any future one) is delegated to the implementing agent's judgement, and the agent proceeds without asking for approval. The
choices below were made by the agent under that delegation. They are not personal owner signatures. No human review took place;
methodological review stays model-assisted (`REVIEW_POLICY.md`). Earlier delegated choices (`DELEGATED_DECISIONS_2026-12-04.md`) stand
unless this record says otherwise. Nothing here changes a result, a threshold already used by a finished study, or a sealed partition.

## What is decided

1. **Corpus targets.** The per-category targets of the coverage table (`D01_COVERAGE_TABLE_2026-12-18.md`: minimum 15, recommended 28 to 40,
   ambitious 40 to 55 groups per category) stand as the exploratory targets. Two categories are the acquisition priorities: flat tables from
   curators other than UCI (all 52 flat groups come from one curator and 45 were the subject of outcome studies), and relational sources
   (11 source families short of the recommended 36).
2. **Confirmatory acquisition is authorized**, under these rules: selection uses catalogue metadata only (title, licence, size, structure,
   curator, time order) and never a detector result or a label-dependent statistic; every candidate and every decision is logged with its
   reason; licences must allow local research use and redistribution of derived metadata; a new group enters the protected reserve only
   after it is registered with its curator and exposure ledger entry; no detector, fault or score is computed on a reserve group before the
   confirmatory run is registered. Acquisition does not authorize the confirmatory run itself, which still needs the sizing rule below, the
   registered protocol and its bound authorization record.
3. **Primary family.** Follow the rule already recorded: carry the family of three contrasts if the contrast-specific eligible clusters
   fit its required size, otherwise the single contrast between rule-based and classical machine-learning detectors, otherwise make no
   confirmatory claim. The ranking-quality (AUROC) comparison at a small effect is dropped from the confirmatory family and stays
   exploratory, because it does not fit any reserve the corpus can reach.
4. **Registry fields.** Add rows, features, anomaly-rate class and time-order fields to the dataset record and fill them from metadata
   first; they are needed to check the per-category minimums for size and origin.
5. **Sizing.** Unchanged: the number is set after the pilot variance and the dependence are known, with the planning ratio and the design
   effect of the 2026-12-04 record; the pilot's own deficit (416 clusters needed against 56 available for the narrow contrast) is why
   acquisition is the next scientific bottleneck, not a later nicety.
6. **Model review.** Where a consequential choice benefits from a second view, one model-assisted adversarial review is run and recorded
   under `docs/roadmap/council/`; it is described as model-assisted and not as human review.

## Limits that stay

No result is fabricated or restamped. Sealed archives, fingerprints and the protected reserve are not opened. The paper, slides and
Explorer stay local and are not deployed. The executor still requires a freeze lift for the purpose, an approved unit and a bound
authorization record for every real run; those records are produced by the agent under this delegation.

## Not checked

Source-level licence terms of candidate sources are checked when each is registered, not here. No candidate has been acquired yet.
