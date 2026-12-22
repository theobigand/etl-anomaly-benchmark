# Roadmap audit update after the fairness, reliability and cost milestone (2026-12-21)

This update reviews `ROADMAP_AUDIT_2026-12-20.md` against the repository after the detector-fairness,
reliability and cost milestone. It changes no protocol, opens no reserve cluster and registers nothing
beyond the studies listed here. Evidence class of every performance statement: injected faults on real
tables, except the isolated cost measurements, which are a separate class (measurement).

## Corrections to the previous audit

| Statement of 2026-12-20 | Status now |
|---|---|
| Performance benchmarking: "no isolated latency, memory and throughput study on real tables (#81, #343)" | An isolated study now exists (560 runs, 108 cells, one process at a time, registered protocol; `verification/studies/isolated_cost_results_2026-12-21.md`). It is indicative only: the desktop machine never reached the registered quiet load (ambient load 3 to 5), so ratios between detectors are reliable and absolute seconds are not. Streaming, chronological and drift measurements are still missing, so #343 stays open. |
| Detector coverage: "the 18-method core ... is not inventoried" | Confirmed and now documented: no committed document enumerates eighteen methods; the inventory (20 registered, 17 comparable) is the definition of the covered set (`DETECTOR_AUDIT_2026-12-21.md`). An enumeration is an owner action. |
| Recommended scope item 3: "detector inventory and the fair factorial comparison (#338, #345) ... adding a tuned neural arm" | The four-condition comparison is done for rules and for learned detectors on two representations (isolation forest, nearest neighbours, autoencoder), with a best-achievable objective on five tables. A tuned neural arm beyond the autoencoder is not done. |
| Deep SVDD "does not reproduce between identical reruns" (paper, deck notes, #80) | The cause is diagnosed: unseeded Python and numpy generators, not thread scheduling. A seeded variant reproduces bit for bit; historical defaults and fingerprints are unchanged. |
| "Rules are train-derived, so no domain-informed rule suite ... is compared" (paper, deck notes) | Superseded for the suite (a domain-oracle rule set built from the complete clean table is compared, as an unequal-information upper bound). Still true for human effort: no human cost is measured. |
| Counts and ticked-box ratios | Not re-verified one by one (as before; #308 exists for that). |

No other factual error was found in the statements that were checked against code or committed evidence
(17 comparable detectors as 3 rule, 8 classical and 6 neural; 235 groups; 95 sealed reserve clusters;
the batch and event-window figures).

## What changed in each area

| Area | Change in this milestone | Remaining |
|---|---|---|
| Detector coverage and fairness (#338, #345, #95) | Applicability and reliability audit; machine-readable inventory regenerated (the declarative rule suite is reached through the executor; one detector, ocsvm, is not constructible there by decision); leakage verified through the integrated engine (26 tests); four conditions registered and run on injected faults (equal resource 324 runs on 6 tables, best achievable 240 runs on 5, replicate fault draw 324 runs); neural reliability probes (168 runs on 3 tables) and the LUNAR ceiling and floor decomposition (317 runs). | Human cost of rules (protocol only, owner-dependent); tuned neural arm; coverage of the 18-method core; convergence flags beyond the autoencoder; panels are convenience panels. |
| Fault taxonomy and injection coverage (#339, #340, #310) | Two text operators (invalid category, malformed format) with applicability refusals; taxonomy leaf for format corruption now has an operator. | Independent second injectors, sensitivity curves, validators for each operator, cross-column and collective faults. |
| Performance benchmarking (#81, #343) | Isolated cost study, labelled indicative. | Quiet-machine rerun, streaming and chronological studies, results into the paper cost tables beyond the new paragraph. |
| Literature (#302) | Round ten recorded with search strings and dates. | 51 abstract-only rows, most round-three candidates unread, forward chasing incomplete, two publisher indexes unsearched. The review is not declared complete. |
| Natural versus injected (#311, #321) | No new search; the comparison and reliability studies are classified as injected or measurement. | Manuscript wording audit by class; incident and natural-anomaly search. |
| Reproducibility | Evidence of the new studies is in the durable store with its manifest; replays are reproduction checks. | Independent attestation, Linux lock (#84). |

## Issue reconciliation

| Issue | Decision | Reason |
|---|---|---|
| #338 | stays open | Inventory and leakage criteria are met; applicability, training constraints and convergence checks are documented but convergence is observable for one detector family only. |
| #345 and #95 | stay open | The two comparisons are reported separately and the arms share data, partitions and injections; human cost of rules is not documented (protocol only). Task items are ticked only where the evidence is a run, a test or an artifact. |
| #80 | stays open | Deep SVDD reproducibility is now explained; best-achievable neural performance and GPU runs remain. |
| #81 | stays open | The isolated study is indicative, not quiet-machine; the paper timing tables are annotated rather than replaced. |
| #343 | stays open | Streaming, chronological and drift parts are not done; only the isolated-cost part has a first result. |
| #302, #310, #311, #321, #337, #339, #340, #308 | stay open | Remaining work listed above; none of their definitions of done is met. |

## Recommended next milestone

1. Owner-dependent unblockers first: enumerate the 18-method core in one line each, and decide whether the
   human-cost study is run (practitioners and ethics) or recorded as a limitation.
2. Quiet-machine rerun of the isolated cost campaign (no desktop applications) and addition of memory and
   throughput measures, then the streaming and chronological protocols (#343, #337).
3. Independent second injectors and validators for the operators (#339, #340), because every injected-fault
   result depends on the injector.
4. Literature completion (#302, #310) and the wording audit by evidence class (#311).
5. Confirmatory freeze preparation, unchanged: no reserve is opened and nothing from this milestone was used for selection.

## Update after the fault-engineering milestone (2026-12-21)

| Issue | Status after this milestone | Why it stays open or what changed |
|---|---|---|
| #339 independent injectors | open, mostly done | Nine second mechanisms with identities and versions, independent validators, a registered two-seed sensitivity study. Prevalence, training-contamination and label-definition axes need engine support and were not run. |
| #340 operator coverage | open, mostly done | Fifteen tabular operators have a validator and negative controls; the inventory lists seven fault types where a second mechanism would be meaningless. Cross-column schema and chronological faults remain candidates. Historical operators are unchanged; one historical defect (ineffective labelled rows in the column exchange) is reported, not fixed. |
| #302, #310 literature and taxonomy | open | Taxonomy 0.3 (34 leaves, 26 with operators), mapping 0.3 with no gap entry; reading log started but only one source was read at search-result depth. No incident support for any leaf. |
| #311 evidence classes | open | Audit written; paper, deck and Explorer carry no unqualified real-world claim by term search; documented-incident and incident-inspired classes are empty. |
| #343 isolated cost, latency, memory, throughput | open | Registered quiet condition not met during the runs; no single-unit latency, batch-size throughput or fit-versus-score memory yet. |
| #321, #337, #308 | open | Unchanged. |
| Statistical validity, performance maps, adaptive selection | unchanged | The new study adds mechanism as a measured source of variation that those items should treat as an axis, not noise. |
| Explorer and publication readiness | open | New study card; no visual inspection of the card was done beyond a successful build. |
| Confirmatory preparation | unchanged | Reserve sealed; nothing from this milestone was used to select or tune anything. |

Next milestone, in order: (1) engine support for prevalence, contamination and label-definition axes with a registered extension of the mechanism study; (2) quiet-machine cost campaign plus latency and throughput infrastructure; (3) source-level literature completion and a first documented-incident search; (4) independent backup to a separate device (owner action).

## Update after the robustness and real-world evidence milestone (2026-12-22)

| Issue | State | What remains |
|---|---|---|
| #339 injectors and sensitivity | open | prevalence, contamination and label factors are in the engine and an extension is registered; it has not been run |
| #340 operator coverage | open | every operator in the inventory now has an independent validator; cross-column schema and chronological faults are not implemented |
| #321 incident and natural-anomaly search | open | search logged, one eligible natural source with a protocol; nothing coded under the incident coding rule, nothing evaluated |
| #302, #310 literature and taxonomy | open | seven works read in part or full; no per-axis synthesis update; three mapping gaps without a leaf |
| #311 evidence classes | open | claim review done for the manuscript; other Explorer pages unreviewed |
| #343 cost, latency, throughput | open | latency, batch throughput and fit and score memory are measurable; no campaign run |

Dependencies for the next work: the independent backup gates the extension campaign and the natural-telemetry run; the natural-telemetry run needs dataset registration and a chronological evaluation path, which the streaming and micro-batch protocols (#337, #343) also need; performance maps (#312) and adaptive selection (#322) should take mechanism, prevalence and contamination as axes and therefore follow the extension; root-cause analysis (#361) and the industrial scenarios (#353, #467) follow the platform direction (PR #469) and are not blocked by this milestone.

Recommended next milestone, in order: (1) independent backup; (2) run the registered robustness extension (1,020 runs); (3) register the IBM telemetry and build the chronological evaluation path for it; (4) code the Wikimedia and audit-clearinghouse incidents under the coding rule.

## Update after the real-world evidence and temporal evaluation milestone (2026-12-22)

| Issue | State | What remains |
|---|---|---|
| #339 injectors and sensitivity | open | the registered extension ran (1,020 runs); two levels per factor, one-factor-at-a-time, tabular only |
| #340 operator coverage | open | relational orphan injector now validated; archived-study injectors stay without validators; cross-column schema operator not implemented |
| #337, #343 batch, micro-batch, streaming, drift, cost | open | ordered engine with three modes and four adaptation arms; synthetic pilot and one annotated telemetry evaluation; no real-data streaming-mode run, no isolated cost or latency campaign, no schema-change or multi-dataset temporal study |
| #321 incidents and natural anomalies | open | 23 incident records coded by two model coders; none has verified evaluation data; one natural dataset evaluated; no naturally labelled ETL data found |
| #302 literature | open | 28 of 35 cited works read in part or full, 7 only at abstract level or inaccessible; syntheses for all axes, several unchanged |
| #303 dataset catalog | open | the telemetry dataset is recorded in a panel and protocol, not yet in a unified catalog |
| #310, #311 | open | taxonomy gaps dispositioned; remaining presentation surfaces audited and corrected |

Recommended next milestone: (1) a second copy of the evidence on a different medium; (2) a unified dataset catalog holding the natural datasets and incident sources (#303); (3) natural temporal evaluation on more than one dataset with history features registered in advance, and an ETL-related annotated source if one can be verified; (4) the isolated cost and latency campaign in a quiet window.
