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
