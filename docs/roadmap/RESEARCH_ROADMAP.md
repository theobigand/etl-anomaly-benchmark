# Research roadmap, January to July 2027

The programme for the rest of the Master's year: research on ETL anomaly detection and data quality,
experiments, the manuscript and the presentations. Publication, licensing and release work is out of scope
for this phase. The open [issues](https://github.com/theobigand/etl-anomaly-benchmark/issues) are the task
list; this page gives the order and the reasons.

## Where the evidence stands

The manuscript's central result is that the comparison between detector families depends on four choices: the
fault mechanism and its generator, the information a method reads, the member that stands for a family, and the
threshold. All results are exploratory, on injected faults, mostly on sources that have already been read.

| Gap | Why it matters | What exists already |
|---|---|---|
| Natural ETL faults | nothing is validated on a real data-quality fault | three searches; one conditionally eligible source that could not support a pilot |
| Information access | the largest rule advantage belongs to rules that read the clean table, test rows included | four-condition comparison of 2026-12-21 |
| Generator independence | the strength of value rules may be a property of the injectors | own variants only (generator sensitivity and severity studies) |
| Operating point | thresholds do not hold their false-alert level on short or drifting histories | calibration at about 20 clean loads; matched comparisons for one contrast |
| Confirmation | no comparative claim is confirmed | decision brief; reserve sealed; 0.05 is out of reach |

Not to be repeated without new evidence: tuning, score fusion, method selection, hybrid pipelines, separate
alert channels, family selection away from the test table, temporal representations.

## Questions, in order

| Order | Question | Value | Feasibility | Window | Depends on |
|---:|---|---|---|---|---|
| 1 | How much of the domain-rule advantage comes from reading test rows, and which constraint class carries it? | removes the main internal-validity objection | high: rules only, stored runs reused | done 2026-12-26: not mainly test rows; range constraints | [results](../../verification/studies/knowledge_source_results_2026-12-26.md) |
| 2 | Can natural ETL faults from two independent producers be evaluated? (#521) | the largest gap | uncertain: depends on finding a second source | January to March | public correction logs; contacting a producer is a separate decision |
| 3 | Does the main contrast hold under a fault generator written by others? | external validity of every injected result | medium: needs a published corruption library mapped to the units | done 2026-12-27: four contrasts hold under one external library | [results](../../verification/studies/external_generator_results_2026-12-27.md) |
| 4 | How many clean loads does a label-free threshold need, and what does drift cost? | turns a negative result into usable guidance | high: retained scores | done 2026-12-27: 40 if order does not matter; none tested in recorded order | [results](../../verification/studies/history_length_results_2026-12-27.md) |
| 5 | Is one prospective confirmatory contrast defensible? (#331) | the only route to a confirmatory claim | low to medium | decision in April | results 1 and 3 fix the estimand |

Each study follows the same steps: protocol committed before any run, unit and table list, authorisation
record, run at the registering commit, raw outputs in the durable store, negative results kept.

### Stop rules

- **Natural faults:** if no second producer with published and corrected states is found by 31 March 2027,
  record the no-go, and report at most single-producer episodes as case studies, with no family ranking.
- **Confirmation:** in April, run it only if the estimand is fixed by questions 1 and 3, origin and licence have
  been read for at least 107 unopened clusters, and an effect of 0.10 can be justified on grounds other than
  feasibility. Otherwise the thesis stays exploratory and says so. The reserve is not opened in either case
  before an explicit authorisation.
- **Operational AIOps and agents:** not part of this programme (#362 closed, #493 deferred).

## Manuscript (#315)

The current 38-page manuscript is the baseline, not a final version. It changes when evidence changes:

| When | Work |
|---|---|
| Each completed study | result, limitation and claim-map row in the same pull request |
| January to February | related work on data-quality benchmarking and error generation; positioning of the four dependencies |
| March to April | methods and discussion on information access and generator independence |
| May to June | restructure around the answered questions; figures; threats to validity; full critical reading |

Constraints: British English, IMRaD, dataset terms as defined in the manuscript, every claim traceable in the
[claim-to-evidence map](CLAIM_EVIDENCE_MAP_2026-12-26.md), numbers generated from evidence. No fixed length.

## Presentations (#272)

One deck source, several paths (`slides/build.py`), plus the backup slides for questions.

| Format | Path | Slides |
|---|---|---:|
| about 10 minutes | `deck.html?path=brief` | 11 |
| 15 to 20 minutes | `deck.html?path=core` | 18 |
| about 30 minutes | `deck.html?path=standard` | 31 |
| comprehensive | full deck and `slides/tech/` | 50 |
| questions | backups `B1` onwards | 9 |

Durations are targets: none has been rehearsed. Next work: time each path aloud, check that each reads as a
complete argument (question, method, evidence, limits, conclusion), and update all of them from the same facts
after each study.

## Engineering

The Thesis Explorer and the platform are maintained where they help to understand evidence or to run an
experiment. No new general-purpose operations or agent features.
