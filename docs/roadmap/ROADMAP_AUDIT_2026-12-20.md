# Roadmap audit after the tuning integration and the neural and tuning studies (2026-12-20)

Scope: what remains between the repository today and a thesis whose claims are valid, complete and useful. Sources: the open issues and their checkboxes (88 open issues; the counts below are
ticked boxes over boxes in the issue bodies on 2026-12-20), the registered studies, the verification records and the code. A ticked box is not read as finished work: several are
ticked on a software capability or a synthetic run, and the issue text says so. Nothing here changes a protocol, opens a reserve cluster or registers a study.

## Reading the board

Of the 88 open issues, the thesis-correction issues (R01 to R14, R16) are mostly ticked (for example R01 36 of 41, R02 38 of 39, R12 29 of 37) and the platform issues of milestones M04 to M18 are
mostly untouched (0 of 3 on most). The experimental core (M05 to M09) holds the scientific risk. The work that most limits what the thesis can claim is not in the platform tail.

## Area by area

| Area | State (evidence) | Gap | Depends on | Weight |
|---|---|---|---|---|
| Fault taxonomy and injection coverage | Taxonomy v0.2: 8 families, 32 leaves, mapped to external taxonomies (#310, 2 of 3); operator coverage gaps listed; synthetic operational catalogue maps 7 of 7 kinds but only to two operational leaves | Mapping to all taxonomies found in the review is incomplete; no independent second injector per type (#339, 0 of 3); no multivariate, cross-column, format, duplicate, collective or schema operators with validators (#340, 0 of 3) | literature (#302) | high: the claims about "fault types" rest on one injector per type |
| Natural versus injected anomalies | Studies run a registered arm (the table's own positive rule) next to injected arms; only 18 of 235 acquired groups carry natural labels (C3 3, C4 7, C5 1, C6 7) | The three evidence classes (natural, documented incident, injected) have no separate eligibility, claim limits or classified studies (#311, 0 of 3); no study compares rankings at matched prevalence | acquisition (#321) | high |
| Dataset diversity and representativeness | 235 groups, 231 clusters; 185 of 235 evaluated across the exploratory studies, 25 more tables from other sources; 95 strict reserve clusters sealed | Panels are convenience panels (mostly small OpenML and UCI tables); no outcome-blind coverage targets met by domain, size or structure (#320 plan done, #303 catalog 0 of 3); 94 tables are structurally ineligible (#329) | #303, #320 | high |
| Batch, micro-batch and streaming | Batch pilot (SD 0.129; 54 clusters at the estimate; confirmatory batch contrast not supported in the stratum); relational load unit passes the dry run (#337, 2 of 3) | Micro-batch and streaming protocols are not registered; no chronological, latency, throughput or drift experiments (#343, 0 of 3); isolated timings on real tables not done (#81) | #330 | medium-high |
| Event-window, document-batch, relational | Event-window unit on real logs with six window definitions and a random-order control (PR 457, merged); document-batch pilot; real-source relational calibration with its control | Event-window and document-batch have pilots, not evaluated panels with variance estimates for sizing; relational natural orphans exist for a handful of sources | #337 | medium |
| Detector coverage and fairness | 17 detectors (3 rule, 8 classical, 6 neural); neural study at library defaults (this cycle); engine tuning integrated and studied on four classical detectors | The "18-method core expanded by literature" is not inventoried with applicability, training constraints and convergence checks (#338, 0 of 3); the factorial rule-versus-model and equal-resource comparisons and the human cost of rules are not done (#345, 0 of 3); neural detectors are not tuned | #338 | high: fairness is the main threat to the central rules-versus-models claim |
| Statistical analysis and robustness | Pilot, family sizing under coherent scenarios, design effect estimated empirically (median 1.17, small-source 1.42), duplication and linkage sensitivity | Estimands and sizing justification for the confirmatory program not closed (#331, 2 of 3); formal tests, label-rule sensitivity, twin sources and more seeds (#83); paired inference with source clustering (R06, 25 of 38) | this cycle's design assessment | high |
| Literature and real-world incidents | Eight partial full-text readings and a partial per-axis synthesis; incident catalogue is synthetic by construction; public-report candidates are second-hand | The deep refresh per axis and novelty assessment are not done (#302, 0 of 3); no incident from a read, citable postmortem is mapped to a leaf (#321, 1 of 3) | none | high for novelty claims |
| Performance benchmarking | Seconds and peak memory recorded per run and per tuned configuration | Timings were taken on a loaded machine; no isolated latency, memory and throughput study on real tables (#81, #343) | #337 | medium |
| Adaptive selection and combination | Fusion study of telemetry modalities; no detector selector | No performance maps, no selector, no regret evaluation, no hybrid pipelines (#312, #322, #346, 0 of 3 each, no code) | detector coverage, performance maps | medium: a thesis-level extension, not a validity risk |
| Root-cause analysis and correlation | Grouping, diagnosis and propagation on a seeded synthetic collection | No real incident data; approaches (statistical, causal, topological, rule-based) not compared (#361, 0 of 3) | incidents (#321) | medium-low |
| Data governance, contracts, provenance | Dataset digests, manifests, exposure ledger, contract records, authorization binding, sealed archives | Contracts, schema evolution, catalog, lineage and business rules as an industrial capability (#333, 0 of 3); unified catalog (#303) | none | medium |
| Reproducible infrastructure | Mutation certification with records bound to source hashes, durable store with manifest, hosted checks, owner's uv migration in the working tree (uncommitted) | Linux lock with PyTorch and independent attestation (#84); replay of the large pool archives (#82); packaged scientific bundle (#364); the uv migration needs a decision on the lock and environment files | none | medium |
| Explorer and deliverables | Explorer, paper and deck regenerate from shared facts; layout checks exist | Design system, case study and honest-denominator exploration environment (#306, #313, #314, 0 of 3); the manuscript now covers the neural study and the event-window calibration (2026-12-20); the tuning study is added when its analysis is complete | results of this cycle | medium |

## Dependencies between workstreams

1. Detector inventory (#338) and the fair comparison (#345) gate the performance maps (#312) and any selector (#322, #346). Doing selection before fairness would learn the unfairness.
2. Literature (#302) gates the taxonomy mapping (#310) and the novelty claim of the paper (#325).
3. Natural versus injected protocols (#311) gate the Explorer's honest-denominator views and the wording of every study already run.
4. Streaming and latency (#337, #343) need the batch and event-window variance estimates before their sizing is meaningful.
5. The confirmatory program (#331) needs a decision between the candidate designs; it does not need new data.

## Recommended scope of the next milestone (in order)

1. Literature refresh and taxonomy mapping closure (#302, #310): without it the novelty and coverage claims are unsupported, and it needs no compute.
2. Independent second injectors and sensitivity curves for the injected arms (#339), then the missing operator classes with validators (#340): the largest remaining threat to the injected-fault results.
3. Detector inventory and the fair factorial comparison (#338, #345), reusing the engine tuning for the classical family and adding a tuned neural arm with its own budget.
4. Natural versus injected protocols and classification of the existing studies (#311), with the matched-prevalence comparison on the 18 groups with natural labels.
5. Confirmatory freeze preparation: register the chosen design in the freeze record (the assessment of this cycle supports a decision) and read origin and licence terms of the candidate list; no reserve is opened before the freeze.
6. Isolated timing on real tables (#81, #343) on a quiet machine, after the batch of studies above.

Not recommended now: adaptive selection, multi-stage hybrids, agents, BI tools and the industrial-engineering tail (M10 to M15). They are separable, depend on items 1 to 4, and add no validity to the central claims.

## Limits

The ticked-box counts come from the issue bodies and were not re-verified one by one (#308 exists to do that for 167 ticked tasks). The state column quotes recorded evidence; it does not re-run it.
