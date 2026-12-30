# Research roadmap

Research on ETL anomaly detection and data quality,
experiments, the manuscript and the presentations. Publication, licensing and release work is out of scope
for this phase. The only date is the end of the Master's programme. Work is ordered by scientific priority,
dependencies and feasibility, never by month: a valuable and feasible task starts when its inputs exist, and no
work is added to fill time. New evidence may open a new direction. The open [issues](https://github.com/theobigand/etl-anomaly-benchmark/issues) are the task
list; this page gives the order and the reasons.

## Where the evidence stands

The manuscript's central result is that the comparison between detector families depends on four choices: the
fault mechanism and its generator, the information a method reads, the member that stands for a family, and the
threshold. All results are exploratory, mostly on injected faults and on sources that have already been read; the
natural-fault studies are retrospective case studies.

| Gap | Why it matters | What exists already |
|---|---|---|
| Natural ETL faults | a comparison of detector families needs several documented incidents with both versions; only one pipeline gives that today | six wrong-value and three record-loss incidents (PUDL); eight lost-load incidents (Wikimedia); isolated incidents with recoverable faulty and corrected values at other producers; alerts recorded on v2026.12.0, not yet scorable |
| References in use | checks against a source or a history depend on its quality | staged study with late, corrected, incomplete and outdated copies (injected, independent noise) |
| Realistic imperfection | revision patterns differ by producer and may correlate with faults | replayed for four producers; association with faults not estimable |
| Generator independence | the strength of value rules may be a property of the injectors | four contrasts hold under one externally written library; other libraries and relational faults untried |
| Operating point | thresholds do not hold their false-alert level on short or drifting histories | calibration at about 20 clean loads; matched comparisons for one contrast |
| Confirmation | no comparative claim is confirmed | decision brief; reserve sealed; 0.05 is out of reach |

Not to be repeated without new evidence: tuning, score fusion, method selection, hybrid pipelines, separate
alert channels, family selection away from the test table, temporal representations.

## Questions, by priority

| Priority | Question | State | Depends on | Record |
|---:|---|---|---|---|
| 1 | What finds a natural fault that a row detector misses? (#521) | on the PUDL faults, retrospectively: a reference outside the table (previous release for a new loss; inputs or form for an old one) | a prospective test on releases published after 2026-12-27 | [reconciliation](../../verification/studies/pudl_reconciliation_results_2026-12-27.md), [detectors](../../verification/studies/pudl_detector_results_2026-12-27.md), [lost loads](../../verification/studies/wikimedia_loss_results_2026-12-27.md) |
| 2 | Do the recorded alerts hold against later PUDL fixes? (#521) | recorded, waiting on a producer release; nothing to do until one exists | a release with fixes to the same tables | [record](PUDL_PROSPECTIVE_RECORD_2026-12-27.md) |
| 3 | Is there a second producer with cell-level truth? (#521) | US Census workforce indicators: one documented incident; Delphi: four eligible of five required; Federal Reserve: five by notice count, three with plain attribution (2026-12-29); Office for National Statistics: 37 with plain attribution, rule met, comparison run (2026-12-29) | more documented faults with both versions retrievable | [incident](../../verification/studies/lehd_incident_results_2026-12-28.md) |
| 3 | Which checks and detectors see a producer's own processing faults? (#521, #560) | answered for one producer: generic detectors weak; earlier releases help only for errors they do not hold | declared constraints compared (#563): two of twelve readable incidents broken; relations from the producer's own aggregation tables and unread incidents evaluated (inconclusive); education-statistics producer screened, no-go for now (#565) | [screening](../../verification/studies/ons_incidents_results_2026-12-29.md), [comparison](../../verification/studies/ons_detectors_results_2026-12-29.md) |
| 3 | Does a fault that is visible while partial stay visible once it has reached everything, on an independent natural fault? (#521) | partly: natural cases where history or computed fields carried the fault (Federal Reserve, five incidents, two of weaker attribution); no natural scale fault followed through its propagation | an archived partial-reprocessing fault with intermediate states | [Federal Reserve](../../verification/studies/fed_incidents_results_2026-12-29.md), [injected](../../verification/studies/wdi_propagation_results_2026-12-29.md) |
| 3 | Does an independent reference see natural faults that internal relations accept? (#521) | partly: yes for large errors on one day of exchange rates; no comparable reference for the other incidents | a second incident with a separately measured reference | [outside reference](../../verification/studies/independent_reference_results_2026-12-29.md) |
| done | How does reconciliation behave under revisions that cluster as real ones do? | on PUDL a strict comparison is as good or better than a percentile cutoff, with a trade on boiler fuel; two of five readings not met | one producer's replay | [results](../../verification/studies/clustered_revisions_results_2026-12-27.md) |
| done | Do the replay findings hold for other producers? | concentration and the use of a strict comparison did not generalise; invisibility below tolerance and absorption of persistent faults did | four producers | [results](../../verification/studies/producer_replication_results_2026-12-28.md) |
| done | Does history of the same entity help the conditional model, and was the entity-fold correction right? | no help from earlier records of the same entity; the correction was produced by a defect and is withdrawn | | [results](../../verification/studies/entity_information_results_2026-12-28.md) |
| done | Can a check that reads the size of disagreements find small faults where every load is revised? (#552) | the registered primary, maximum and upper percentile were saturated by absent records and prove nothing; a follow-up on value changes only finds zeroed values but not 10% changes; keys and group totals help for some faults | | [results](../../verification/studies/size_aware_results_2026-12-28.md) |
| done | What does reconciliation lose when its reference is imperfect? | answered for injected, independent noise | | [results](../../verification/studies/staged_reconciliation_results_2026-12-27.md) |
| done | Is a valid but wrong value invisible because of the method or because of the data? | partly the method: a conditional model recovers much of it on predictable columns | | [results](../../verification/studies/value_swap_results_2026-12-27.md) |
| done | How much of the drop in calibration is slow change, on sources ordered by observation time? | answered: the larger part where it can be separated | retained scores | [results](../../verification/studies/chronological_calibration_results_2026-12-27.md) |
| 4 | Is one prospective confirmatory contrast defensible? (#331) | assessed: no-go for now | question 3, which could supply faults that do not decide the answer in advance | `CONFIRMATORY_FEASIBILITY_2026-12-27.md` |
| done | Does the domain-rule advantage come from reading test rows? | no; range constraints carry most | | [results](../../verification/studies/knowledge_source_results_2026-12-26.md) |
| done | Do the main contrasts hold under a generator written by others? | four hold under one library | | [results](../../verification/studies/external_generator_results_2026-12-27.md) |
| done | How many clean loads does a label-free cutoff need? | 40 if loads are exchangeable | | [results](../../verification/studies/history_length_results_2026-12-27.md) |

Each study follows the same steps: protocol committed before any run, unit and table list, authorisation
record, run at the registering commit, raw outputs in the durable store, negative results kept.

### Stopping criteria

They depend on evidence, not on dates.

- **Natural faults:** stop when the public sources worth a reason have each been counted or ruled out and none
  gives two evaluable producers. Then record the no-go and report single-producer episodes only as case studies,
  with no family ranking. Contacting a producer is a last resort and needs the author's approval.
- **Confirmation:** run only if the estimand is fixed beforehand, the faults do not decide the answer by
  construction, origin and licence have been read for enough unopened clusters at an effect of 0.05 (416 for the
  registered contrast), and the author authorises it. Otherwise the thesis stays exploratory and says so.
- **A new study** starts only if its contribution is substantial and not already answered here.
- **Operational AIOps and agents:** not part of this programme (#362 closed, #493 deferred).

## Manuscript (#315)

The current manuscript is the baseline, not a final version. It changes when evidence changes:

| Trigger | Work |
|---|---|
| each completed study | result, limitation and claim-map row in the same pull request |
| whenever new literature bears on a claim | related work on data-quality benchmarking, error generation and the four dependencies |
| the questions above are answered | restructure around them; figures; threats to validity; full critical reading |

Constraints: British English, IMRaD, dataset terms as defined in the manuscript, every claim traceable in the
[claim-to-evidence map](CLAIM_EVIDENCE_MAP_2026-12-26.md), numbers generated from evidence. No fixed length.

## Backlog by need (2026-12-30)

| Class | Investigations |
|---|---|
| Needed for the current thesis | critical reading and consolidation of the manuscript (#315); presentations carrying the same argument (#272). No further experiment is needed for the claims as worded |
| Would improve it, optional | fuller producer metadata for the statistics-office relations on unread incidents; a second producer with cell-level truth (#521); independently annotated ETL faults (#521) |
| Waiting on evidence that does not exist yet | scoring the recorded PUDL alerts (#548); the frozen prospective semantic-mapping method; the SEC source, without compliant access |
| Unlikely to change the conclusions | further tuning, fusion, method selection, hybrid pipelines, temporal representations; more re-analyses of the three telemetry datasets |
| No-go for now | a confirmatory study (#331); the reserve stays sealed |

## Presentations (#272)

One source builds five standalone presentations (`make slides`, in `slides/presentations/`), each as HTML, PDF and notes.

| Format | Files | Slides |
|---|---|---:|
| about 10 minutes | `presentation-10min` | 10 |
| 15 to 20 minutes | `presentation-20min` | 19 |
| about 30 minutes | `presentation-30min` | 30 |
| comprehensive, with backups | `presentation-full` | 62 |
| technical companion | `presentation-technical` | 15 |

Durations are targets: none has been rehearsed. Next: time each path aloud (needs the speaker), check that each reads as a
complete argument (question, method, evidence, limits, conclusion), and update all of them from the same facts
after each study.

## Engineering

The Thesis Explorer and the platform are maintained where they help to understand evidence or to run an
experiment. No new general-purpose operations or agent features.
