# Evidence-class audit of claims, 2026-12-21

Remaining manuscript criterion of the evidence-class issue (#311). Classes: natural, documented incident, proxy-labelled outlier, controlled injected, incident-inspired injected. Method: term search (real-world, real ETL, real faults, detection of real or natural anomalies, dataset, production) over the paper sections, the deck data module and facts, and the Explorer source, followed by reading of the abstract, the corpus statement, the limitation passages and the site overview. This is a bounded audit, not a line-by-line review of every slide and page.

| Artifact | Finding | Action |
|---|---|---|
| Paper abstract | States that groups are evaluated exploratorily on injected faults and none confirmatorily; uses "provenance groups" for the corpus unit. | None. |
| Paper corpus section | States that anomalies are injected into real data and never described as natural; natural defects are measured as a baseline first. | None. |
| Paper related work | The word "dataset" appears for third-party benchmarks and for pinned files only; the statistical unit is the source cluster. | None. |
| Paper results | Injected-on-real-table studies say so ("injected faults in real tables"; event logs "supply natural variation only"). No sentence found that calls an injected result real-world ETL fault detection. | None. |
| Explorer overview | Limit text states the operational corpus is synthetic and not real-world incident logs; each study card prints its evidence class. | None. |
| Deck | No unqualified real-world claim found by term search; facts come from the shared facts module. | None. |
| New mechanism-sensitivity study | Evidence class is controlled injected faults on real tables. Its protocol forbids reading it as evidence about natural anomalies or incidents and forbids pooling with other classes. | Add one sentence to the paper limitation passage and the deck once results exist (done with the results update). |
| Historical operator `misaligned_fields` | Found in this milestone: on two of the six comparison tables the operator labels rows whose exchange changes nothing (both values missing or equal): 2 of 20 labelled rows on one table and 5 of 75 on another. Those labelled rows cannot be detected and cap recall. The operator, defaults and fingerprints are unchanged. | Disclosed as a limitation; the engine now reports such failures in the run result (`injection_validation_failed`) without refusing the run. |

Not done: no documented-incident or incident-inspired evidence exists in the repository, so those classes are empty; nothing was relabelled. A full read of every slide and Explorer page was not performed.

## Claim-by-claim review of 2026-12-22

A model-assisted review read `paper/main.tex`, all six paper sections, the deck notes, the Explorer results and studies pages and the study limitation strings, and reported 14 findings, which replace the bounded term search above.

| Finding | Correction |
|---|---|
| Paper and slides said no neural or Great Expectations cell ran at unit level, contradicting the later studies | reworded in the corpus, results, limitations and slide sources |
| "Every comparison rests on injected faults" although the pool and contamination sweeps use rare-class proxy labels | exception stated |
| Per-fault-type competences and rules-versus-models averages stated generally | conditioned on the generator; convenience panel named |
| Tables treated as independent units without saying so | stated before the later studies |
| Slides gave the source group as the unit of inference and linked clusters by creator | source cluster; declared lineage; shared curators remain |
| Operational complementarity partly built into the synthetic generator | stated |
| "Order of magnitude" for precision and recall from two proxy-labelled tables and one seed | scoped |
| Explorer results page showed archived synthetic evidence as verified guidance | evidence class added, "verified" removed, an unsupported table reference removed |
| Indicative timings unlabelled | labelled |

Two citation errors found by the literature reading were also corrected (a sentence attributed to an evaluation study that does not support it; a 2009 survey said to survey a 2019 library).

Not reviewed: the other Explorer pages, generated tables not quoted in the text, and the slide sources except through the generated notes.
